"""场馆模拟器观测网关。

场景语言本身不直接读 JSON、不连任何场地服务；所有来自模拟器的信息都必须
经过 :class:`ObservationGateway` 的白名单通道。网关会把每一次观测记入
``observations``，使“访问了哪些观测操作”本身可追溯。

允许的观测面：

* ``timeline``   —— 交换包 ``times`` 中设备回执的动作时间线（现场观测段）；
* ``token_receipt`` —— 运行记录顶层的共享对象回执（如 ``meetup``）；
* ``input``      —— 经模型约束校验的演员输入字段；
* ``probe:<name>`` —— 源码 ``probe`` 声明的探针（transfer / wait_time 等）。

原始 ``ops`` 设备流不在重放观测面内（其中可能混入 ``irrelevant-light``
这类与结论无关的操作），切片阶段据此裁剪。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .package import Package, RunRecord, json_pointer


@dataclass
class TimelineEvent:
    seq: int          # 在 times 数组中的下标
    op: str
    t: int
    raw: list[Any]

    def to_dict(self) -> dict[str, Any]:
        return {"seq": self.seq, "op": self.op, "t": self.t, "raw": self.raw}


@dataclass
class WorldOrder:
    world_id: str
    events: list[TimelineEvent]
    preconditions: list[dict[str, Any]] = field(default_factory=list)
    basis: str = ""

    def ordered_ops(self) -> list[str]:
        return [e.op for e in self.events]


@dataclass
class Ordering:
    status: str               # 'confirmed' | 'unknown'
    events: list[TimelineEvent]
    worlds: list[WorldOrder]
    basis: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "basis": self.basis,
            "events": [e.to_dict() for e in self.events],
            "worlds": [
                {
                    "world_id": w.world_id,
                    "basis": w.basis,
                    "preconditions": w.preconditions,
                    "events": [e.to_dict() for e in w.events],
                    "order": w.ordered_ops(),
                }
                for w in self.worlds
            ],
        }


def build_timeline(run: RunRecord) -> list[TimelineEvent]:
    events: list[TimelineEvent] = []
    for idx, entry in enumerate(run.times):
        if isinstance(entry, (list, tuple)) and len(entry) >= 2:
            try:
                t = int(entry[1])
            except (TypeError, ValueError):
                t = 0
            events.append(TimelineEvent(seq=idx, op=str(entry[0]), t=t, raw=list(entry)))
    return events


def resolve_ordering(run: RunRecord, relevant_ops: set[str]) -> Ordering:
    """根据设备时间戳确定动作先后；时间戳平局且记录声明未知时枚举合法世界。"""
    timeline = build_timeline(run)
    relevant = [e for e in timeline if e.op in relevant_ops]
    irrelevant = [e for e in timeline if e.op not in relevant_ops]

    if run.time_order == "unknown":
        worlds = _tie_worlds(run, relevant, reason="记录显式声明 time_order=unknown")
        return Ordering(status="unknown", events=relevant, worlds=worlds,
                        basis="scenario.runs[].time_order=unknown；相等时间戳无法确认先后")

    # 按时间戳排序；出现平局即无法仅凭当前记录确认
    sorted_events = sorted(relevant, key=lambda e: (e.t, e.seq))
    tied: list[TimelineEvent] = []
    for i, e in enumerate(sorted_events):
        if i + 1 < len(sorted_events) and sorted_events[i + 1].t == e.t:
            tied.extend([e, sorted_events[i + 1]])
    tied = list({e.seq: e for e in tied}.values())
    if len(tied) >= 2:
        worlds = _tie_worlds(run, relevant, reason="相关动作时间戳相等，当前记录无法区分先后")
        return Ordering(status="unknown", events=relevant, worlds=worlds,
                        basis=f"相等时间戳 {sorted(t.t for t in tied)} 导致先后不可确认")

    basis = "按 times 时间戳升序确认动作先后"
    if irrelevant:
        basis += f"；另有非场景动作观测 {[e.op for e in irrelevant]} 不参与路径"
    return Ordering(status="confirmed", events=sorted_events, worlds=[], basis=basis)


def _tie_worlds(run: RunRecord, events: list[TimelineEvent], *, reason: str) -> list[WorldOrder]:
    """对平局事件枚举所有保持非平局顺序的排列；本语言场景中平局通常是 move/wait 两个。"""
    # 按时间戳分组
    groups: list[list[TimelineEvent]] = []
    for e in sorted(events, key=lambda x: (x.t, x.seq)):
        if groups and groups[-1][0].t == e.t:
            groups[-1].append(e)
        else:
            groups.append([e])

    # 递归生成组内排列，组间顺序固定（时间戳不同）
    permutations: list[list[TimelineEvent]] = []

    def recurse(gi: int, acc: list[TimelineEvent]) -> None:
        if gi == len(groups):
            permutations.append(list(acc))
            return
        group = groups[gi]
        if len(group) == 1:
            recurse(gi + 1, acc + group)
            return
        import itertools
        for perm in itertools.permutations(group):
            recurse(gi + 1, acc + list(perm))

    recurse(0, [])

    worlds: list[WorldOrder] = []
    seen_orders: set[tuple[str, ...]] = set()
    for order in permutations:
        ops = tuple(e.op for e in order)
        if ops in seen_orders:
            continue
        seen_orders.add(ops)
        # 为每个相邻逆序关系留下足以造成差异的前置条件
        preconditions: list[dict[str, Any]] = []
        for a, b in zip(order, order[1:]):
            if a.t == b.t:
                preconditions.append({
                    "kind": "ordering_tie_break",
                    "relation": f"{a.op}_before_{b.op}",
                    "a": a.op,
                    "b": b.op,
                    "at_timestamp": a.t,
                    "record": f"runs/{run.id}/times",
                    "note": f"{reason}；需以 {a.op} 先于 {b.op} 的平局裁决作为前置条件",
                })
        wid = "w_" + "_".join(ops)
        worlds.append(WorldOrder(
            world_id=wid,
            events=order,
            preconditions=preconditions,
            basis=reason,
        ))
    return worlds


class ObservationGateway:
    """重放期间唯一的模拟器访问入口。"""

    def __init__(self, pkg: Package, run: RunRecord, declared_probes: list[str]):
        self.pkg = pkg
        self.run = run
        self.declared_probes = list(declared_probes)
        self.observations: list[dict[str, Any]] = []
        self._run_index = self._find_run_index()

    def _find_run_index(self) -> int:
        for i, raw in enumerate(self.pkg.scenario.get("runs", [])):
            if raw.get("id") == self.run.id:
                return i
        return -1

    def _log(self, channel: str, target: str, ok: bool, detail: dict[str, Any] | None = None) -> None:
        self.observations.append({
            "seq": len(self.observations) + 1,
            "channel": channel,
            "target": target,
            "allowed": ok,
            "detail": detail or {},
        })

    # ---- 白名单通道 ---------------------------------------------------

    def timeline(self) -> list[TimelineEvent]:
        events = build_timeline(self.run)
        self._log("timeline", f"runs[{self._run_index}].times", True,
                  {"events": [e.to_dict() for e in events]})
        return events

    def token_receipt(self, token: str) -> Any:
        if token in self.run.raw:
            value = self.run.raw[token]
            origin = json_pointer(f"runs/{self._run_index}/{token}")
            self._log("token_receipt", token, True, {"value": value, "origin": origin})
            return value
        self._log("token_receipt", token, False, {"reason": "运行记录未提供该共享对象回执"})
        return None

    def input_field(self, dotted: str) -> Any:
        actor, field = dotted.split(".", 1)
        value = self.run.inputs.get(actor, {}).get(field, _MISSING)
        origin = json_pointer(f"runs/{self._run_index}/{actor}/{field}")
        if value is _MISSING:
            self._log("input", dotted, False, {"origin": origin, "reason": "字段缺失"})
            raise KeyError(f"运行 {self.run.id} 缺少输入 {dotted}")
        self._log("input", dotted, True, {"value": value, "origin": origin})
        return value

    def probe(self, name: str, *, timeline: list[TimelineEvent]) -> float | int | bool | None:
        if name not in self.declared_probes:
            self._log(f"probe:{name}", name, False,
                      {"reason": "探针未在源码 probe 声明中列明，网关拒绝访问"})
            raise PermissionError(f"未列明的观测操作 {name!r}；允许：{self.declared_probes}")
        value = compute_probe(name, timeline)
        self._log(f"probe:{name}", name, True, {"value": value})
        return value

    def raw_ops(self) -> list[str] | None:
        """读取原始设备操作流仅用于裁剪分析；重放语义不依赖它。"""
        self._log("ops_raw", f"runs[{self._run_index}].ops", True,
                  {"ops": self.run.ops, "note": "原始流，不进入重放路径"})
        return self.run.ops


_MISSING = object()


# ---- 内置探针语义 -------------------------------------------------------

def compute_probe(name: str, timeline: list[TimelineEvent]) -> float | int | None:
    """计算源码声明探针的观测值。

    * ``wait_time``：group 的 wait 动作在设备时间线上的观测时间戳；
    * ``transfer``：转场序列（move/wait 等场景动作）最后一个观测动作的
      时间戳，即转场完成时刻；``check transfer within N`` 以此为约束对象。
    """
    if name == "wait_time":
        waits = [e.t for e in timeline if e.op == "wait"]
        return waits[-1] if waits else None
    if name == "transfer":
        action_times = [e.t for e in timeline if e.op in ("move", "wait", "switch", "play")]
        return max(action_times) if action_times else None
    # 未知探针：返回 None，由审计层标记为需人工复核的通用观测
    return None
