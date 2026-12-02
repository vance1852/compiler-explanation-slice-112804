"""指定结论的判定器。

结论不是直接读某个赋值，而是从完整 trace 中重建因果链：

* ``missed_meetup``（错过约定集合点）：共享集结对象的**初始/约定值**与
  group 的 wait 实际绑定值不一致，且差异由另一演员在 wait 之前对同一
  共享对象的改写造成（条件分支在本运行被选择、顺序由设备时间线确认）。
* ``shorter_wait``（转场少等）：对照运行之间 ``transfer`` 探针观测值的
  实际差值；不依赖集合点顺序前提。

未知顺序的运行返回 ``indeterminate``，并逐世界保留判定与前置条件。
"""

from __future__ import annotations

from typing import Any

from .runtime import ReplayResult


def _events(trace: dict[str, Any], kind: str) -> list[dict[str, Any]]:
    return [e for e in trace.get("events", []) if e.get("kind") == kind]


def _chain_step(seq: int, node_id: str | None, kind: str, summary: str,
                refs: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {"seq": seq, "node_id": node_id, "kind": kind,
            "summary": summary, "refs": refs or []}


def rendezvous_verdict(trace: dict[str, Any]) -> dict[str, Any]:
    """对单个世界的 trace 判定 missed_meetup。"""
    waits = _events(trace, "wait_bind")
    if not waits:
        return {
            "target": "missed_meetup", "status": "indeterminate", "value": None,
            "title": "未观察到 wait 绑定",
            "summary": "该世界路径上没有 wait_bind 事件，无法判定集合点结论。",
            "chain": [], "preconditions": [], "metrics": {},
        }
    wait = waits[0]
    wd = wait["detail"]
    token = wd["token"]
    bound = wd.get("bound_place")
    wait_seq = wait["seq"]

    obj = next((o for o in trace.get("token_objects", []) if o["name"] == token), None)
    agreed = obj["initial_value"] if obj else None

    prior_writes = [
        e for e in _events(trace, "action_move")
        if e["detail"].get("token") == token and e["seq"] < wait_seq
    ]
    rewrite = prior_writes[-1] if prior_writes else None

    mismatched = bound != agreed
    causal = bool(mismatched and rewrite is not None
                  and rewrite["detail"].get("after") == bound
                  and rewrite["detail"].get("actor") != "setup")

    chain: list[dict[str, Any]] = []
    share = next((e for e in _events(trace, "share_token")
                  if e["detail"].get("token") == token), None)
    if share:
        chain.append(_chain_step(share["seq"], share["node_id"], "share",
                                 f"声明共享集结对象 {token}，约定初始地点 {agreed!r}",
                                 share.get("refs")))
    # 取 wait 之前最近的被采用分支，还原使 move 路径可达的选择
    taken_branches = [e for e in _events(trace, "branch")
                      if e["detail"].get("taken") and e["seq"] < wait_seq]
    branch_event = taken_branches[-1] if taken_branches else None
    cond_decision = None
    if branch_event:
        cond_decision = next((b for b in trace.get("branch_decisions", [])
                              if b.get("if_node_id") == branch_event["node_id"]), None)
    if cond_decision:
        refs = cond_decision.get("refs", [])
        chain.append(_chain_step(
            branch_event["seq"] if branch_event else cond_decision.get("if_node_id"),
            cond_decision.get("if_node_id"), "condition_choice",
            f"选择条件 {cond_decision.get('condition_text')} 求值为 "
            f"{cond_decision.get('value')!r}，then 分支{'被采用' if cond_decision.get('taken') else '未采用'}",
            refs))
    if rewrite:
        rd = rewrite["detail"]
        chain.append(_chain_step(
            rewrite["seq"], rewrite["node_id"], "shared_rewrite",
            f"演员 {rd.get('actor')} 在 t={rd.get('at_time')} 把共享对象 {token} "
            f"从 {rd.get('before')!r} 改写为 {rd.get('after')!r}"
            f"（版本 v{rd.get('version')}，来源 {rd.get('timeline_seq')} 号时间线记录）",
            rewrite.get("refs")))
    chain.append(_chain_step(
        wait["seq"], wait["node_id"], "wait_bind",
        f"演员 {wd.get('actor')} 在 t={wd.get('at_time')} 执行 wait at {token}，"
        f"动态读到当前值 {bound!r}（读取版本 v{wd.get('read_version')}，"
        f"写入者 {wd.get('read_version_writer')}）",
        wait.get("refs")))

    preconditions: list[dict[str, Any]] = []
    if cond_decision:
        ref0 = (cond_decision.get("refs") or [{}])[0]
        preconditions.append({
            "kind": "input_choice",
            "condition": cond_decision.get("condition_text"),
            "required_value": True,
            "observed_value": cond_decision.get("value"),
            "ref": ref0.get("ref"),
            "origin": ref0.get("origin"),
            "reason": "只有条件为真，lead 的 move 改写才在本路径可达",
        })
    if rewrite and wait:
        preconditions.append({
            "kind": "ordering_relation",
            "relation": "rewrite_before_wait",
            "rewrite_at": rewrite["detail"].get("at_time"),
            "wait_at": wd.get("at_time"),
            "rewrite_node": rewrite["node_id"],
            "wait_node": wait["node_id"],
            "origin": "scenario.json#/runs/" + trace["run_id"] + "/times",
            "reason": "共享对象的改写必须先于 group 的 wait 动态绑定，才会改变等待地点",
        })
    preconditions.append({
        "kind": "shared_object_identity",
        "token": token,
        "agreed_value": agreed,
        "reason": "assign 建立的约定地点与 share 的是同一个引用对象",
    })

    receipt = next((r for r in trace.get("receipt_corroboration", [])
                    if r.get("token") == token), None)

    if causal:
        status, value, title = "confirmed", True, "确认错过约定集合点"
        summary = (f"group 的 wait 实际绑定 {bound!r}，不同于约定集合点 {agreed!r}；"
                   f"差异由 {rewrite['detail'].get('actor')} 在此前改写同一共享对象造成。")
    elif mismatched and rewrite is None:
        status, value, title = "indeterminate", None, "地点不一致但缺少改写链"
        summary = f"wait 绑定 {bound!r} 与约定 {agreed!r} 不一致，但 trace 中没有前置改写。"
    else:
        status, value, title = "refuted", False, "未发生错过集合点"
        if bound == agreed:
            summary = f"wait 绑定时 {token} 仍为约定地点 {agreed!r}（改写发生在 wait 之后或未发生）。"
        else:
            summary = f"wait 绑定 {bound!r}，因果链不完整。"

    metrics = {
        "agreed_place": agreed,
        "waited_place": bound,
        "rewrite_before_wait": bool(rewrite),
        "order": [e["detail"].get("op") or e["kind"] for e in trace["events"]
                  if e["kind"] in ("action_move", "wait_bind")],
        "path_order": _path_order(trace),
        "receipt": receipt,
    }
    return {
        "target": "missed_meetup", "status": status, "value": value,
        "title": title, "summary": summary, "chain": chain,
        "preconditions": preconditions, "metrics": metrics,
        "world_id": trace.get("world_id"), "run_id": trace.get("run_id"),
    }


def evaluate_run_target(target: str, result: ReplayResult) -> dict[str, Any]:
    """对一条运行（可能含多个顺序世界）评估单个目标。"""
    if target == "missed_meetup":
        if result.ordering.status == "unknown" or len(result.traces) > 1:
            worlds = []
            for trace in result.traces:
                verdict = rendezvous_verdict(trace.to_dict())
                world_meta = next((w for w in result.ordering.worlds
                                   if w.world_id == trace.world_id), None)
                if world_meta:
                    verdict["order_preconditions"] = world_meta.preconditions
                    verdict["order"] = world_meta.ordered_ops()
                worlds.append(verdict)
            values = {w["value"] for w in worlds}
            if values == {True}:
                status, value = "confirmed", True
            elif values == {False}:
                status, value = "refuted", False
            else:
                status, value = "indeterminate", None
            return {
                "target": target, "run_id": result.run_id,
                "status": status, "value": value,
                "title": "顺序未确认：保留全部合法解释",
                "summary": ("当前记录无法确认 move/wait 先后；已枚举 "
                            f"{len(worlds)} 个合法世界，差异前置条件分别保留，"
                            "不得只取其中一个解释。"),
                "worlds": worlds,
                "ordering": result.ordering.to_dict(),
            }
        verdict = rendezvous_verdict(result.primary_trace().to_dict())
        verdict["run_id"] = result.run_id
        verdict["ordering"] = result.ordering.to_dict()
        return verdict
    # 其它目标在单运行层面只给事实，对照结论由 comparative_verdict 处理
    return {
        "target": target, "run_id": result.run_id, "status": "recorded",
        "title": f"目标 {target} 的单运行观测事实",
        "summary": "该目标为对照型结论，需在 comparison 中跨运行核定。",
        "metrics": timing_facts(result.primary_trace().to_dict()),
        "ordering": result.ordering.to_dict(),
    }


def _path_order(trace: dict[str, Any]) -> list[str]:
    """把实际执行的 move/wait 事件整理成人读顺序串（含时间与绑定值）。"""
    steps: list[str] = []
    for e in trace.get("events", []):
        d = e.get("detail", {})
        if e["kind"] == "action_move":
            steps.append(
                f"move@t={d.get('at_time')} {d.get('actor')} 改写 "
                f"{d.get('token')}: {d.get('before')!r}→{d.get('after')!r}")
        elif e["kind"] == "wait_bind":
            steps.append(
                f"wait@t={d.get('at_time')} {d.get('actor')} at {d.get('token')} "
                f"绑定 {d.get('bound_place')!r}")
    return steps


def timing_facts(trace: dict[str, Any]) -> dict[str, Any]:
    return {
        "probes": trace.get("probes", {}),
        "checks": trace.get("checks", []),
        "events": [
            {"kind": e["kind"], "node_id": e.get("node_id"),
             "at_time": e["detail"].get("at_time"),
             "op": e["detail"].get("op")}
            for e in trace.get("events", [])
            if e.get("kind") in ("action_move", "wait_bind", "check")
        ],
    }


def shorter_wait_verdict(old: ReplayResult, candidate: ReplayResult) -> dict[str, Any]:
    """对照 old→candidate 计算转场等待的实际差异（分钟）。"""
    old_t = old.primary_trace().to_dict()
    new_t = candidate.primary_trace().to_dict()
    old_transfer = old_t.get("probes", {}).get("transfer")
    new_transfer = new_t.get("probes", {}).get("transfer")
    old_wait = old_t.get("probes", {}).get("wait_time")
    new_wait = new_t.get("probes", {}).get("wait_time")
    delta = (old_transfer - new_transfer) if (
        isinstance(old_transfer, (int, float)) and isinstance(new_transfer, (int, float))) else None
    wait_delta = (old_wait - new_wait) if (
        isinstance(old_wait, (int, float)) and isinstance(new_wait, (int, float))) else None
    holds = bool(delta is not None and delta > 0)

    def timing_chain(trace: dict[str, Any], run_id: str) -> list[dict[str, Any]]:
        steps = []
        for e in trace.get("events", []):
            if e.get("kind") in ("action_move", "wait_bind", "check"):
                steps.append(_chain_step(
                    e["seq"], e.get("node_id"), e["kind"],
                    f"{run_id} / {e['kind']}："
                    + ", ".join(f"{k}={v!r}" for k, v in e["detail"].items()
                                if k in ("op", "at_time", "token", "bound_place",
                                         "before", "after", "metric", "value", "bound", "passed")),
                    e.get("refs")))
        return steps

    chain = timing_chain(old_t, old.run_id) + timing_chain(new_t, candidate.run_id)
    if holds:
        summary = (f"转场完成时刻 transfer：{old.run_id}={old_transfer} 分钟 → "
                   f"{candidate.run_id}={new_transfer} 分钟，实际缩短 {delta:g} 分钟；"
                   f"wait_time 观测点 {old_wait} → {new_wait}（差 {wait_delta:g}）。")
        status, value, title = "confirmed", True, "转场等待确实缩短"
    elif delta == 0:
        summary = f"transfer 对照无差异（{old_transfer} vs {new_transfer}）。"
        status, value, title = "refuted", False, "未观察到缩短"
    else:
        summary = f"候选转场反而更长：{old_transfer} → {new_transfer}。"
        status, value, title = "refuted", False, "转场等待未缩短"
    return {
        "target": "shorter_wait", "status": status, "value": value,
        "title": title, "summary": summary, "chain": chain,
        "preconditions": [{
            "kind": "timeline_observations",
            "reason": "差异完全由 times 时间戳观测决定，不依赖集合点先后前提",
            "old_run": old.run_id, "candidate_run": candidate.run_id,
        }],
        "metrics": {
            "transfer_old": old_transfer, "transfer_candidate": new_transfer,
            "delta_minutes": delta,
            "wait_time_old": old_wait, "wait_time_candidate": new_wait,
            "wait_time_delta": wait_delta,
            "checks_old": old_t.get("checks"), "checks_candidate": new_t.get("checks"),
        },
    }
