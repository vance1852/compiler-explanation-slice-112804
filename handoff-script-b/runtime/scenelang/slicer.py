"""程序切片（依赖锥）与缩减场景生成。

从指定结论（目标）出发，沿三类依赖向后求锥：

* 控制依赖：``if`` 的条件与被采用动作；
* 数据/引用依赖：条件读取的演员输入字段（→ 登记模型约束）、
  ``wait`` / ``move`` 引用的共享 token（→ share 声明与全部读写点）；
* 观测依赖：``check`` 指标与 ``probe`` 声明、时间线动作节点。

锥外的语法语句与交换包字段（如原始 ``ops`` 流里的
``irrelevant-light``）记录为已删除项；已登记模型约束整包保留；
与结论相关的现场观测段（times 的 move/wait 段、meetup 回执）保留。

缩减场景按原节点区间**逐字拼接**保留语句，因此它既是合法的同语言程序，
又能逐句对回 source.txt 坐标。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .ast_nodes import (
    AssignStmt, CheckStmt, IfStmt, MoveStmt, Node, ProbeDecl, Scene,
    ShareTokenStmt, WaitStmt, SwitchStmt, PlayStmt, node_to_dict,
)
from .package import Package
from .semantics import assign_value_by_actor, wait_actor_by_token


# 目标 → 需要的探针
TARGET_PROBES = {
    "missed_meetup": set(),
    "shorter_wait": {"transfer", "wait_time"},
}

TIMING_ACTION_KINDS = (WaitStmt, MoveStmt)
RENDEZVOUS_WAIT_KINDS = (WaitStmt,)


@dataclass
class Slice:
    targets: list[str]
    retained_body_ids: list[str]
    retained_probe_names: list[str]
    reasons: dict[str, list[str]] = field(default_factory=dict)
    cone_edges: list[dict[str, str]] = field(default_factory=list)
    pruned_nodes: list[dict[str, Any]] = field(default_factory=list)
    pruned_fields: list[dict[str, Any]] = field(default_factory=list)
    reduced_scene_text: str = ""
    plan: dict[str, Any] = field(default_factory=dict)
    retained_node_ids_all: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "targets": self.targets,
            "retained_body_ids": self.retained_body_ids,
            "retained_probe_names": self.retained_probe_names,
            "reasons": self.reasons,
            "cone_edges": self.cone_edges,
            "pruned_nodes": self.pruned_nodes,
            "pruned_fields": self.pruned_fields,
            "retained_node_ids_all": self.retained_node_ids_all,
            "reduced_scene_sha256": _sha(self.reduced_scene_text),
        }


def _sha(text: str) -> str:
    import hashlib
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class Slicer:
    def __init__(self, pkg: Package, targets: list[str]):
        self.pkg = pkg
        self.scene: Scene = pkg.scene
        self.targets = targets
        self.body = list(self.scene.body)
        self.by_id: dict[str, Node] = {n.id: n for n in self.scene.all_nodes()}
        self.reasons: dict[str, list[str]] = {}
        self.edges: list[dict[str, str]] = []
        self.retained: set[str] = set()
        self.required_probes: set[str] = set()

    def _keep(self, node: Node, reason: str) -> None:
        if node.id not in self.reasons:
            self.reasons[node.id] = []
        if reason not in self.reasons[node.id]:
            self.reasons[node.id].append(reason)
        self.retained.add(node.id)

    def _edge(self, src: str, dst: str, relation: str) -> None:
        edge = {"from": src, "to": dst, "relation": relation}
        if edge not in self.edges:
            self.edges.append(edge)

    # ---- 主流程 -------------------------------------------------------

    def slice(self) -> Slice:
        for target in self.targets:
            self.required_probes |= TARGET_PROBES.get(target, set())
        self.required_probes |= self._check_metric_probes()

        # 1) 目标锚点
        for target in self.targets:
            if target == "missed_meetup":
                self._anchor_rendezvous()
            elif target == "shorter_wait":
                self._anchor_timing()
            else:
                # 通用目标：保留全部 check/probe 与动作/共享结构，保证材料可用
                self._anchor_generic()

        # 2) 闭包展开（条件子树、共享对象依赖、布置初值）
        self._close_dependencies()

        # 3) 汇总保留的顶层语句（保持源码顺序）
        retained_body = [s for s in self.body if s.id in self.retained]
        retained_body_ids = [s.id for s in retained_body]

        # 4) 探针裁剪
        probe_names = self._select_probes()

        # 5) 被删除的语法节点
        pruned_nodes = []
        for stmt in self.body:
            if stmt.id not in self.retained:
                pruned_nodes.append({
                    "id": stmt.id, "kind": stmt.kind(),
                    "span": stmt.span.to_dict(),
                    "text": getattr(stmt, "_verbatim", ""),
                    "reason": "不在所选结论的依赖锥内，删除不改变目标结论",
                })

        # 6) 被删除的交换包字段（原始 ops 流等）
        pruned_fields = self._pruned_fields(retained_body)

        reduced_text = self._emit_reduced(retained_body, probe_names)
        plan = self._build_plan(retained_body, probe_names)

        all_ids: list[str] = []
        for stmt in retained_body:
            for n in self.scene.all_nodes():
                if n.id == stmt.id or _is_descendant(n, stmt, self.scene):
                    if n.id not in all_ids:
                        all_ids.append(n.id)
        for decl in self.scene.probes:
            if any(n == decl for n in self.scene.all_nodes()):
                pass
        # 探针是顶层节点，单独登记
        probe_id = next((p.id for p in self.scene.probes), None)

        sl = Slice(
            targets=list(self.targets),
            retained_body_ids=retained_body_ids,
            retained_probe_names=probe_names,
            reasons=self.reasons,
            cone_edges=self.edges,
            pruned_nodes=pruned_nodes,
            pruned_fields=pruned_fields,
            reduced_scene_text=reduced_text,
            plan=plan,
            retained_node_ids_all=all_ids + ([probe_id] if probe_id and probe_names else []),
        )
        return sl

    # ---- 锚点 ---------------------------------------------------------

    def _check_metric_probes(self) -> set[str]:
        return {c.metric for c in self.body if isinstance(c, CheckStmt)}

    def _anchor_rendezvous(self) -> None:
        waits = [s for s in self.scene.all_nodes() if isinstance(s, WaitStmt)]
        if not waits:
            return
        for wait in waits:
            self._keep(wait, "anchor:missed_meetup 结论的 wait 绑定观测")
            self._edge(wait.id, wait.id, "target_anchor")
            self._keep_token_chain(wait.token, wait)

    def _anchor_timing(self) -> None:
        for stmt in self.body:
            if isinstance(stmt, CheckStmt):
                self._keep(stmt, f"anchor:shorter_wait 的计时约束 check {stmt.metric} within {stmt.bound:g}")
                self._edge(stmt.id, stmt.id, "target_anchor")
        # 动作节点可能嵌套在 if 的 then 中，需遍历整棵 AST
        for node in self.scene.all_nodes():
            if isinstance(node, WaitStmt):
                self._keep(node, "anchor:shorter_wait 的时间线 wait 动作")
                self._keep_token_chain(node.token, node)
            elif isinstance(node, MoveStmt):
                self._keep(node, "anchor:shorter_wait 的转场 move 动作")
                self._keep_token_chain(node.token, node)
        for decl in self.scene.probes:
            if any(name in self.required_probes for name in decl.names):
                self._keep(decl, "anchor:shorter_wait 需要的 probe 声明")

    def _anchor_generic(self) -> None:
        for stmt in self.body:
            self._keep(stmt, f"generic-target:{self.targets} 保守保留")
        for decl in self.scene.probes:
            self._keep(decl, "generic-target 保留全部探针声明")

    def _keep_token_chain(self, token_name: str, referrer: Node) -> None:
        shares = [s for s in self.body if isinstance(s, ShareTokenStmt) and s.name == token_name]
        for share in shares:
            self._keep(share, f"共享对象 {token_name} 的声明（跨演员引用同一对象）")
            self._edge(referrer.id, share.id, "shared_token_ref")
            # 初值来自 wait 该 token 的演员被 assign 的地点；找不到再取最近布置
            waiter = wait_actor_by_token(self.scene).get(token_name)
            target_value = assign_value_by_actor(self.scene).get(waiter) if waiter else None
            chosen = None
            if waiter is not None:
                for stmt in self.body:
                    if isinstance(stmt, AssignStmt) and waiter in stmt.targets:
                        chosen = stmt
            if chosen is None:
                idx = self.body.index(share)
                for prior in reversed(self.body[:idx]):
                    if isinstance(prior, AssignStmt):
                        chosen = prior
                        break
            if chosen is not None:
                self._keep(chosen,
                           f"为共享对象 {token_name} 的等待演员 {waiter or '?'} "
                           f"提供约定初始地点 {chosen.value!r} 的布置")
                self._edge(share.id, chosen.id, "initial_base_place")
        for stmt in self.scene.all_nodes():
            if isinstance(stmt, MoveStmt) and stmt.token == token_name:
                self._keep(stmt, f"另一演员对共享对象 {token_name} 的改写点（跨演员影响）")
                self._edge(referrer.id, stmt.id, "shared_token_write")
                parent_if = self._enclosing_if(stmt)
                if parent_if is not None:
                    self._keep(parent_if, f"改写 {token_name} 的条件选择（路径可达性）")
                    self._edge(stmt.id, parent_if.id, "control_dependency")
                    if parent_if.condition is not None:
                        self._keep_subtree(parent_if.condition, "条件表达式：使改写路径可达的选择")
            if isinstance(stmt, WaitStmt) and stmt.token == token_name and stmt is not referrer:
                self._keep(stmt, f"共享对象 {token_name} 的另一个 wait 读取点")

    def _enclosing_if(self, node: Node) -> IfStmt | None:
        from .ast_nodes import _children
        parent_map: dict[str, Node] = {}

        def walk(n: Node) -> None:
            for c in _children(n):
                parent_map[c.id] = n
                walk(c)

        walk(self.scene)
        parent = parent_map.get(node.id)
        return parent if isinstance(parent, IfStmt) else None

    def _keep_subtree(self, node: Node, reason: str) -> None:
        from .ast_nodes import _children
        self._keep(node, reason)
        for child in _children(node):
            self._keep_subtree(child, reason)

    # ---- 闭包 ---------------------------------------------------------

    def _close_dependencies(self) -> None:
        # 对所有已保留的 If / 语句补全子树与条件输入字段说明
        for node_id in list(self.retained):
            node = self.by_id.get(node_id)
            if node is None:
                continue
            if isinstance(node, IfStmt):
                if node.condition is not None:
                    self._keep_subtree(node.condition, "if 条件（实际求值的选择）")
                if node.then_stmt is not None:
                    self._keep(node.then_stmt, "if then 动作")
            if isinstance(node, ProbeDecl):
                pass
        # 保留节点引用到的输入字段对应的模型约束由 evidence.model 整包保留
        # （模型前置约束不允许切片删除）。

    def _select_probes(self) -> list[str]:
        names: list[str] = []
        for decl in self.scene.probes:
            for name in decl.names:
                if name in self.required_probes and name not in names:
                    names.append(name)
        # 若没有任何目标探针需求（例如仅 missed 且无 timing 目标），
        # 仍保留被 check 引用的指标。
        for stmt in self.body:
            if isinstance(stmt, CheckStmt) and stmt.id in self.retained:
                if stmt.metric not in names:
                    names.append(stmt.metric)
        return names

    # ---- 裁剪字段 -----------------------------------------------------

    def _pruned_fields(self, retained_body: list[Node]) -> list[dict[str, Any]]:
        pruned: list[dict[str, Any]] = []
        kept_ops_semantics = {"move", "wait", "check"}
        for run in self.pkg.runs.values():
            if run.ops is not None:
                unrelated = [op for op in run.ops if op not in kept_ops_semantics]
                pruned.append({
                    "run_id": run.id,
                    "field": "ops",
                    "removed_value": run.ops,
                    "reason": ("原始设备操作流不属于源码 probe 列明的观测面；"
                               f"其中与所选结论无关的操作 {unrelated} 不进入缩减重放，"
                               "完整原始流仍保存在 original/scenario.json 字节副本中"),
                    "unrelated_ops": unrelated,
                })
            # 仅保留重放需要的字段：id/演员输入/times/meetup/time_order
            extra = {k: v for k, v in run.raw.items()
                     if k not in ("id", "lead", "group", "staff", "visitor",
                                  "times", "meetup", "time_order", "ops")}
            if extra:
                pruned.append({
                    "run_id": run.id,
                    "field": "<extra>",
                    "removed_keys": sorted(extra),
                    "reason": "运行记录中与两个目标结论无数据依赖的附加字段",
                })
        return pruned

    # ---- 缩减源码与编译计划 -------------------------------------------

    def _emit_reduced(self, retained_body: list[Node], probe_names: list[str]) -> str:
        src_sha = self.pkg.source_sha256
        lines: list[str] = []
        lines.append("# ============================================================")
        lines.append("# 缩减场景程序（由 scenelang 按指定结论的依赖锥编译生成）")
        lines.append("# 来源: source.txt")
        lines.append(f"# 原始源码 sha256: {src_sha}")
        lines.append(f"# 目标结论: {', '.join(self.targets)}")
        lines.append("# 下列语句均为 source.txt 对应区间的逐字保留；坐标见 evidence.json")
        model_id = self.pkg.model.id if self.pkg.model else "（包内未登记模型）"
        lines.append(f"# 已保留登记模型前置约束 {model_id}（见 evidence.json:model，重放时强制校验）")
        lines.append("# =============================================================")
        lines.append(f"scene {self.scene.name} {{")
        for stmt in retained_body:
            verbatim = getattr(stmt, "_verbatim", None) or ""
            loc = stmt.span.location()
            lines.append(f"  # @src {stmt.id} source.txt:{loc}")
            lines.append(f"  {verbatim};")
        lines.append("}")
        if probe_names:
            # 若原 probe 声明的名字集合与保留集合一致，逐字保留原行
            original_names = [n for d in self.scene.probes for n in d.names]
            if original_names == probe_names and self.scene.probes:
                lines.append(getattr(self.scene.probes[0], "_verbatim",
                                    f"probe {', '.join(probe_names)}"))
            else:
                lines.append(f"probe {', '.join(probe_names)}")
        return "\n".join(lines) + "\n"

    def _build_plan(self, retained_body: list[Node], probe_names: list[str]) -> dict[str, Any]:
        return {
            "scene_name": self.scene.name,
            "targets": list(self.targets),
            "probes": probe_names,
            "statements": [node_to_dict(s) for s in retained_body],
            "source_sha256": self.pkg.source_sha256,
        }


def _is_descendant(node: Node, ancestor: Node, scene: Scene) -> bool:
    from .ast_nodes import _children
    stack = list(_children(ancestor))
    while stack:
        cur = stack.pop()
        if cur.id == node.id:
            return True
        stack.extend(_children(cur))
    return False


def build_slice(pkg: Package, targets: list[str]) -> Slice:
    return Slicer(pkg, targets).slice()


def reduced_run_records(pkg: Package) -> list[dict[str, Any]]:
    """提取缩减证据所需的运行字段（现场观测段 + 输入 + 回执 + 顺序声明）。"""
    records = []
    for run in pkg.evidence_runs():
        rec: dict[str, Any] = {"id": run.id}
        if run.inputs:
            rec["inputs"] = run.inputs
        rec["times"] = run.times
        if run.meetup is not None:
            rec["meetup"] = run.meetup
        if run.time_order is not None:
            rec["time_order"] = run.time_order
        records.append(rec)
    return records
