"""场景重放引擎。

重放不是按源码文本顺序空跑，而是：

1. 先执行布置类语句（assign / share）建立演员与共享对象初始状态；
2. 再按设备回执 ``times`` 记录的**实际动作先后**驱动动作节点
   （源码中 ``if`` 内的 move 与顶层 wait 分属不同演员，调度顺序以记录为准）；
3. 条件在路径到达时用该运行的登记输入求值，保留分支选择；
4. 共享 token 是引用单元格：另一演员的改写会留下版本，后续 wait 动态读到
   最新值，跨演员数据流由此进入追溯链；
5. 时间线平局且记录无法确认时，枚举全部合法世界，每个世界一条完整 trace。

所有模拟器访问都经过 :class:`~scenelang.gateway.ObservationGateway`。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .ast_nodes import (
    AssignStmt, BinaryExpr, CheckStmt, IfStmt, LiteralExpr, MoveStmt,
    PlayStmt, ProbeDecl, RefExpr, Scene, ShareTokenStmt, SwitchStmt,
    UnaryExpr, WaitStmt, Node, node_to_dict,
)
from .gateway import (
    ObservationGateway, Ordering, TimelineEvent, WorldOrder, resolve_ordering,
)
from .package import Package, RunRecord, validate_run_constraints
from .semantics import resolve_share_initial
from .trace import TraceEvent, data_ref, node_ref


_ACTION_OP = {
    WaitStmt: "wait",
    MoveStmt: "move",
    SwitchStmt: "switch",
    PlayStmt: "play",
}


@dataclass
class ReplayTrace:
    pkg_fingerprints: dict[str, str]
    run_id: str
    world_id: str
    ordering_status: str
    ordering_basis: str
    events: list[TraceEvent] = field(default_factory=list)
    branch_decisions: list[dict[str, Any]] = field(default_factory=list)
    token_objects: list[dict[str, Any]] = field(default_factory=list)
    constraint_findings: list[dict[str, Any]] = field(default_factory=list)
    observations: list[dict[str, Any]] = field(default_factory=list)
    probes: dict[str, Any] = field(default_factory=dict)
    checks: list[dict[str, Any]] = field(default_factory=list)
    nodes: list[dict[str, Any]] = field(default_factory=list)
    path_node_ids: list[str] = field(default_factory=list)
    receipt_corroboration: list[dict[str, Any]] = field(default_factory=list)
    _seq: int = 0

    def add(self, kind: str, node: Node | None = None, **detail: Any) -> TraceEvent:
        self._seq += 1
        event = TraceEvent(
            seq=self._seq, kind=kind,
            node_id=node.id if node else None,
            node_kind=node.kind() if node else None,
            span=node.span.to_dict() if node else None,
            text=getattr(node, "_verbatim", None) if node else None,
            detail=detail,
        )
        self.events.append(event)
        if node is not None and node.id not in self.path_node_ids:
            self.path_node_ids.append(node.id)
        return event

    def to_dict(self) -> dict[str, Any]:
        return {
            "pkg_fingerprints": self.pkg_fingerprints,
            "run_id": self.run_id,
            "world_id": self.world_id,
            "ordering_status": self.ordering_status,
            "ordering_basis": self.ordering_basis,
            "path_node_ids": self.path_node_ids,
            "events": [e.to_dict() for e in self.events],
            "branch_decisions": self.branch_decisions,
            "token_objects": self.token_objects,
            "constraint_findings": self.constraint_findings,
            "observations": self.observations,
            "probes": self.probes,
            "checks": self.checks,
            "nodes": self.nodes,
            "receipt_corroboration": self.receipt_corroboration,
        }


@dataclass
class ReplayResult:
    run_id: str
    ordering: Ordering
    traces: list[ReplayTrace]

    def primary_trace(self) -> ReplayTrace:
        """确认顺序时唯一 trace；未知顺序时返回第一个世界（另见 worlds）。"""
        return self.traces[0]

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "ordering": self.ordering.to_dict(),
            "traces": [t.to_dict() for t in self.traces],
        }


def _parent_map(scene: Scene) -> dict[str, Node]:
    from .ast_nodes import _children
    parents: dict[str, Node] = {}

    def walk(node: Node) -> None:
        for child in _children(node):
            parents[child.id] = node
            walk(child)

    walk(scene)
    return parents


def _action_nodes(scene: Scene) -> dict[str, list[Node]]:
    index: dict[str, list[Node]] = {}
    for node in scene.all_nodes():
        for cls, op in _ACTION_OP.items():
            if isinstance(node, cls):
                index.setdefault(op, []).append(node)
    return index


def _actor_from_condition(cond: Node | None) -> str | None:
    if isinstance(cond, RefExpr) and cond.parts:
        return cond.parts[0]
    if isinstance(cond, BinaryExpr):
        return _actor_from_condition(cond.left) or _actor_from_condition(cond.right)
    if isinstance(cond, UnaryExpr):
        return _actor_from_condition(cond.operand)
    return None


class Engine:
    def __init__(self, pkg: Package):
        self.pkg = pkg
        self.scene = pkg.scene
        self.parents = _parent_map(self.scene)
        self.action_index = _action_nodes(self.scene)
        self.probe_names = [name for decl in self.scene.probes for name in decl.names]
        self.nodes_serialized = [node_to_dict(n) for n in self.scene.all_nodes()]

    # ---- 表达式求值 ---------------------------------------------------

    def _eval(self, expr: Node | None, gateway: ObservationGateway,
              trace: ReplayTrace, refs: list[dict[str, Any]] | None = None) -> Any:
        if expr is None:
            return None
        if isinstance(expr, LiteralExpr):
            return expr.value
        if isinstance(expr, RefExpr):
            value = gateway.input_field(expr.dotted)
            if refs is not None:
                obs = gateway.observations[-1]
                refs.append(data_ref(
                    expr.dotted, "input_field", obs["detail"].get("origin", ""), value,
                    extra={"span": expr.span.to_dict(),
                           "model_validated": not trace.constraint_findings}))
            return value
        if isinstance(expr, UnaryExpr):
            inner = self._eval(expr.operand, gateway, trace, refs)
            return not bool(inner)
        if isinstance(expr, BinaryExpr):
            if expr.op == "and":
                return bool(self._eval(expr.left, gateway, trace, refs)) and bool(
                    self._eval(expr.right, gateway, trace, refs))
            if expr.op == "or":
                return bool(self._eval(expr.left, gateway, trace, refs)) or bool(
                    self._eval(expr.right, gateway, trace, refs))
            left = self._eval(expr.left, gateway, trace, refs)
            right = self._eval(expr.right, gateway, trace, refs)
            return _compare(expr.op, left, right)
        raise RuntimeError(f"不支持的表达式节点 {expr.kind()}")

    # ---- 单世界执行 ---------------------------------------------------

    def replay_world(self, run: RunRecord, ordering: Ordering,
                     world: WorldOrder | None) -> ReplayTrace:
        pkg = self.pkg
        trace = ReplayTrace(
            pkg_fingerprints={"source.txt": pkg.source_sha256,
                              "scenario.json": pkg.scenario_sha256},
            run_id=run.id,
            world_id=world.world_id if world else "confirmed",
            ordering_status=ordering.status,
            ordering_basis=ordering.basis,
            nodes=self.nodes_serialized,
        )
        trace.constraint_findings = validate_run_constraints(pkg, run)

        gateway = ObservationGateway(pkg, run, self.probe_names)
        timeline = gateway.timeline()  # 整条设备时间线（含未映射动作）

        actors: dict[str, dict[str, Any]] = {}
        tokens: dict[str, dict[str, Any]] = {}
        devices: dict[str, Any] = {}

        # 1) 布置类语句（源码顺序，初始化先于模拟动作）
        for stmt in self.scene.body:
            if isinstance(stmt, AssignStmt):
                for target in stmt.targets:
                    actors.setdefault(target, {"place": None})["place"] = stmt.value
                trace.add("setup_assign", stmt,
                          targets=stmt.targets, value=stmt.value,
                          refs=[data_ref(f"{t}.place", "actor_state",
                                         f"source.txt#{stmt.span.location()}", stmt.value)
                                for t in stmt.targets])
            elif isinstance(stmt, ShareTokenStmt):
                initial, initial_source = resolve_share_initial(self.scene, stmt)
                tokens[stmt.name] = {
                    "current": initial,
                    "versions": [{
                        "version": 0, "value": initial, "kind": "initial",
                        "node_id": stmt.id, "at_time": None,
                        "writer_actor": "setup", "condition_node_id": None,
                        "source_span": stmt.span.to_dict(),
                    }],
                }
                trace.token_objects.append({
                    "name": stmt.name, "declared_node_id": stmt.id,
                    "initial_value": initial,
                    "initial_source": initial_source,
                    "versions": tokens[stmt.name]["versions"],
                    "read_events": [],
                })
                trace.add("share_token", stmt, token=stmt.name, initial=initial,
                          initial_source=initial_source)
            elif isinstance(stmt, ProbeDecl):
                pass

        # 2) 按记录的实际顺序驱动动作
        ordered_events = world.events if world is not None else ordering.events
        consumption: dict[str, int] = {op: 0 for op in self.action_index}
        for ev in ordered_events:
            nodes = self.action_index.get(ev.op, [])
            if not nodes:
                trace.add("unmatched_observation", None, op=ev.op, t=ev.t,
                          timeline_seq=ev.seq,
                          note="时间线动作在源码中没有对应语句")
                continue
            idx = consumption.get(ev.op, 0)
            if idx >= len(nodes):
                node = nodes[-1]
            else:
                node = nodes[idx]
                consumption[ev.op] = idx + 1
            self._execute_action(ev, node, run, gateway, trace, actors, tokens, devices)

        # 3) 未在时间线上出现的动作节点：记录“本次实际路径未经过”
        observed_ids = {e.node_id for e in trace.events if e.node_id}
        for op, nodes in self.action_index.items():
            for node in nodes:
                if node.id not in observed_ids and not self._is_inside_executed_if(node, trace):
                    trace.add("node_not_observed", node, op=op,
                              note="该动作未出现在本运行的设备时间线中，不在实际路径上")

        # 4) 计时约束与探针（只走网关白名单）
        for stmt in self.scene.body:
            if isinstance(stmt, CheckStmt):
                value = gateway.probe(stmt.metric, timeline=timeline)
                passed = _compare(stmt.op, value, stmt.bound) if value is not None else False
                result = {"node_id": stmt.id, "metric": stmt.metric,
                          "value": value, "op": stmt.op, "bound": stmt.bound,
                          "passed": bool(passed),
                          "span": stmt.span.to_dict()}
                trace.checks.append(result)
                trace.add("check", stmt, **result)
        for name in self.probe_names:
            trace.probes[name] = gateway.probe(name, timeline=timeline)

        # 5) 共享对象回执与重放结果交叉核对
        for token_name in tokens:
            receipt = gateway.token_receipt(token_name)
            if receipt is not None:
                last_value = tokens[token_name]["current"]
                wait_bound = next(
                    (e.detail.get("bound_place") for e in trace.events
                     if e.kind == "wait_bind" and e.detail.get("token") == token_name),
                    None,
                )
                expected = wait_bound if wait_bound is not None else last_value
                trace.receipt_corroboration.append({
                    "token": token_name,
                    "receipt_value": receipt,
                    "replay_value": expected,
                    "match": receipt == expected,
                    "origin": f"scenario.json#/runs/{gateway._run_index}/{token_name}",
                })

        trace.observations = gateway.observations
        return trace

    def _is_inside_executed_if(self, node: Node, trace: ReplayTrace) -> bool:
        parent = self.parents.get(node.id)
        if isinstance(parent, IfStmt):
            return any(e.node_id == parent.id and e.kind == "branch" for e in trace.events)
        return False

    # ---- 单个动作执行 -------------------------------------------------

    def _execute_action(self, ev: TimelineEvent, node: Node, run: RunRecord,
                        gateway: ObservationGateway, trace: ReplayTrace,
                        actors: dict[str, dict[str, Any]],
                        tokens: dict[str, dict[str, Any]],
                        devices: dict[str, Any]) -> None:
        if isinstance(node, WaitStmt):
            cell = tokens.get(node.token)
            if cell is None:
                # 语言允许引用尚未 share 的对象时按空引用处理并留痕
                cell = {"current": None, "versions": [
                    {"version": 0, "value": None, "kind": "initial",
                     "node_id": None, "at_time": None, "writer_actor": "unknown",
                     "condition_node_id": None, "source_span": None}]}
                tokens[node.token] = cell
            read_version = len(cell["versions"]) - 1
            version = cell["versions"][read_version]
            trace.add("wait_bind", node, actor=node.actor, token=node.token,
                      at_time=ev.t, timeline_seq=ev.seq,
                      bound_place=cell["current"], read_version=read_version,
                      read_version_writer=version.get("writer_actor"),
                      read_version_node=version.get("node_id"),
                      refs=[data_ref(node.token, "shared_token_read",
                                     f"source.txt#{node.span.location()}",
                                     cell["current"],
                                     extra={"version": read_version})])
            for obj in trace.token_objects:
                if obj["name"] == node.token:
                    obj["read_events"].append({
                        "event_seq": trace._seq + 1, "node_id": node.id,
                        "at_time": ev.t, "version": read_version,
                        "bound_place": cell["current"],
                    })
            return

        if isinstance(node, MoveStmt):
            parent = self.parents.get(node.id)
            if isinstance(parent, IfStmt):
                cond_refs: list[dict[str, Any]] = []
                cond_value = self._eval(parent.condition, gateway, trace, cond_refs)
                taken = bool(cond_value)
                decision = {
                    "if_node_id": parent.id,
                    "condition_node_id": parent.condition.id if parent.condition else None,
                    "condition_text": getattr(parent.condition, "_verbatim", None),
                    "value": cond_value,
                    "taken": taken,
                    "span": parent.span.to_dict(),
                    "refs": cond_refs,
                    "run_id": run.id,
                    "world_id": trace.world_id,
                }
                trace.branch_decisions.append(decision)
                trace.add("condition_eval", parent.condition or parent,
                          condition=getattr(parent.condition, "_verbatim", None),
                          value=cond_value, taken=taken, refs=cond_refs)
                trace.add("branch", parent, taken=taken,
                          condition_value=cond_value,
                          then_node_id=node.id,
                          at_time=ev.t)
                if not taken:
                    trace.add("branch_skipped", node, reason="条件为假，move 未执行",
                              at_time=ev.t)
                    return
                writer_actor = _actor_from_condition(parent.condition) or "lead"
            else:
                writer_actor = "scene"
                trace.add("branch", node, taken=True, condition_value=None,
                          then_node_id=node.id, at_time=ev.t,
                          note="顶层无条件 move")

            cell = tokens.get(node.token)
            if cell is None:
                cell = {"current": None, "versions": []}
                tokens[node.token] = cell
            old = cell["current"]
            new = node.value
            version_no = len(cell["versions"])
            version = {
                "version": version_no, "value": new, "kind": "rewrite",
                "node_id": node.id, "at_time": ev.t,
                "writer_actor": writer_actor,
                "condition_node_id": (self.parents.get(node.id).id
                                       if isinstance(self.parents.get(node.id), IfStmt) else None),
                "timeline_seq": ev.seq,
                "source_span": node.span.to_dict(),
            }
            cell["versions"].append(version)
            cell["current"] = new
            for obj in trace.token_objects:
                if obj["name"] == node.token:
                    obj["versions"] = cell["versions"]
            trace.add("action_move", node, token=node.token, actor=writer_actor,
                      at_time=ev.t, timeline_seq=ev.seq,
                      before=old, after=new, version=version_no,
                      caused_by_condition=(version["condition_node_id"] is not None),
                      refs=[
                          data_ref(node.token, "shared_token_write",
                                   f"source.txt#{node.span.location()}", new,
                                   extra={"version": version_no, "writer_actor": writer_actor}),
                          data_ref(f"times[{ev.seq}]", "simulator_timeline",
                                   f"scenario.json#/runs/{gateway._run_index}/times/{ev.seq}",
                                   ev.raw),
                      ])
            return

        if isinstance(node, (SwitchStmt, PlayStmt)):
            devices[node.object_name] = node.value
            trace.add("device_action", node, object=node.object_name,
                      value=node.value, at_time=ev.t, timeline_seq=ev.seq,
                      note="普通设备/媒体动作，不改写集结共享对象")
            return

        trace.add("unmapped_action", node, op=ev.op)

    # ---- 对外入口 -----------------------------------------------------

    def replay_run(self, run_id: str) -> ReplayResult:
        run = self.pkg.run(run_id)
        relevant_ops = set(self.action_index.keys())
        ordering = resolve_ordering(run, relevant_ops)
        if ordering.status == "confirmed":
            traces = [self.replay_world(run, ordering, None)]
        else:
            traces = [self.replay_world(run, ordering, world) for world in ordering.worlds]
        return ReplayResult(run_id=run_id, ordering=ordering, traces=traces)


def _compare(op: str, left: Any, right: Any) -> bool:
    if left is None or right is None:
        return False
    if op == "eq":
        return left == right
    if op == "ne":
        return left != right
    if op == "lt":
        return left < right
    if op == "le":
        return left <= right
    if op == "gt":
        return left > right
    if op == "ge":
        return left >= right
    raise ValueError(f"未知比较运算符 {op}")


def replay_package(pkg: Package, run_ids: list[str] | None = None) -> dict[str, ReplayResult]:
    engine = Engine(pkg)
    ids = run_ids or [r.id for r in pkg.evidence_runs()]
    return {rid: engine.replay_run(rid) for rid in ids}
