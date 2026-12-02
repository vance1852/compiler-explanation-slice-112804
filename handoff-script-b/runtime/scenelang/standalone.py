"""生成可在另一办公室独立运行的缩减重放程序。

``KERNEL_SOURCE`` 是一个仅依赖标准库的迷你重放内核源码，与
:mod:`scenelang.runtime` / :mod:`scenelang.conclusions` 保持同一套语义
（测试中有双实现一致性校验）。:func:`scenelang.handoff.build_handoff`
会把证据与编译计划作为 ``EVIDENCE`` 字面量嵌入，写出单文件
``reduced_program.py``：复核方不需要 scenelang 包、不需要原始目录、
不读取编制者机器上的任何场地数据。
"""

from __future__ import annotations

KERNEL_SOURCE = r'''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""缩减场景重放程序（scenelang 自动生成，请勿手工修改）。

用法:
    python3 reduced_program.py            # 人类可读复核报告
    python3 reduced_program.py --json     # 机器可读结果
    python3 reduced_program.py --check   # 与编译时核定的期望结论比对，不一致则退出码 1

本文件自包含：证据与编译计划已嵌入 EVIDENCE，只使用 Python 标准库，
不会读取本文件之外的任何场地数据。重放边界见 EVIDENCE["boundary"]。
"""
import argparse
import itertools
import json
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

EVIDENCE = __EMBEDDED_EVIDENCE__


# ---------------- 表达式求值（与 scenelang.runtime 同语义） ----------------

def eval_expr(expr, inputs):
    kind = expr.get("kind")
    if kind == "literal":
        return expr.get("value")
    if kind == "ref":
        actor, field = expr["ref"].split(".", 1)
        return inputs[actor][field]
    if kind == "unary":
        return not bool(eval_expr(expr.get("operand"), inputs))
    if kind == "binary":
        op = expr.get("op")
        if op == "and":
            return bool(eval_expr(expr["left"], inputs)) and bool(eval_expr(expr["right"], inputs))
        if op == "or":
            return bool(eval_expr(expr["left"], inputs)) or bool(eval_expr(expr["right"], inputs))
        left = eval_expr(expr["left"], inputs)
        right = eval_expr(expr["right"], inputs)
        return {
            "eq": lambda a, b: a == b, "ne": lambda a, b: a != b,
            "lt": lambda a, b: a < b, "le": lambda a, b: a <= b,
            "gt": lambda a, b: a > b, "ge": lambda a, b: a >= b,
        }[op](left, right)
    raise RuntimeError("未知表达式节点: %r" % (kind,))


# ---------------- 时间线与顺序世界 ----------------

def timeline_events(run):
    out = []
    for seq, entry in enumerate(run.get("times", [])):
        out.append({"seq": seq, "op": str(entry[0]), "t": int(entry[1])})
    return out


def tie_worlds(events):
    groups = []
    for e in sorted(events, key=lambda x: (x["t"], x["seq"])):
        if groups and groups[-1][0]["t"] == e["t"]:
            groups[-1].append(e)
        else:
            groups.append([e])
    perms = []

    def rec(gi, acc):
        if gi == len(groups):
            perms.append(list(acc))
            return
        g = groups[gi]
        if len(g) == 1:
            rec(gi + 1, acc + g)
        else:
            for p in itertools.permutations(g):
                rec(gi + 1, acc + list(p))

    rec(0, [])
    worlds = []
    seen = set()
    for order in perms:
        ops = tuple(e["op"] for e in order)
        if ops in seen:
            continue
        seen.add(ops)
        pre = []
        for a, b in zip(order, order[1:]):
            if a["t"] == b["t"]:
                pre.append({"kind": "ordering_tie_break",
                            "relation": "%s_before_%s" % (a["op"], b["op"]),
                            "at_timestamp": a["t"]})
        worlds.append({"world_id": "w_" + "_".join(ops), "events": order,
                       "preconditions": pre})
    return worlds


def resolve_order(run, plan_ops):
    evs = timeline_events(run)
    rel = [e for e in evs if e["op"] in plan_ops]
    if run.get("time_order") == "unknown":
        return "unknown", tie_worlds(rel)
    ordered = sorted(rel, key=lambda e: (e["t"], e["seq"]))
    tie = any(i + 1 < len(ordered) and ordered[i + 1]["t"] == ordered[i]["t"]
              for i in range(len(ordered) - 1))
    if tie:
        return "unknown", tie_worlds(rel)
    return "confirmed", [{"world_id": "confirmed", "events": ordered, "preconditions": []}]


# ---------------- 计划节点索引 ----------------

def iter_statements(stmts):
    for s in stmts:
        yield s
        if s.get("kind") == "if":
            if s.get("then"):
                yield from iter_statements([s["then"]])
            if s.get("else"):
                yield from iter_statements([s["else"]])


def index_actions(plan):
    idx = {}
    for s in iter_statements(plan.get("statements", [])):
        k = s.get("kind")
        op = {"wait": "wait", "move": "move", "switch": "switch", "play": "play"}.get(k)
        if op:
            idx.setdefault(op, []).append(s)
    return idx


def find_enclosing_if(plan, target_id):
    for s in iter_statements(plan.get("statements", [])):
        if s.get("kind") == "if":
            then_ids = [n.get("id") for n in iter_statements([s["then"]])] if s.get("then") else []
            else_ids = [n.get("id") for n in iter_statements([s["else"]])] if s.get("else") else []
            if target_id in then_ids or target_id in else_ids:
                return s
    return None


# ---------------- 模型约束 ----------------

def check_constraints(model, run):
    findings = []
    if not model:
        return findings
    valid = set(model.get("valid_vars", []))
    checks = {c.get("var"): c.get("type") for c in model.get("checks", [])}
    for actor, fields in (run.get("inputs") or {}).items():
        for field, value in fields.items():
            dotted = actor + "." + field
            if dotted not in checks and field not in valid:
                findings.append({"constraint": "valid_vars", "var": dotted, "status": "violation"})
            t = checks.get(dotted) or checks.get(field)
            if t == "bool" and not isinstance(value, bool):
                findings.append({"constraint": "type", "var": dotted, "status": "violation", "expected": t})
            if t == "int" and (not isinstance(value, int) or isinstance(value, bool)):
                findings.append({"constraint": "type", "var": dotted, "status": "violation", "expected": t})
            if model.get("max_delay") is not None and field.endswith("delay") and isinstance(value, (int, float)):
                if value > model["max_delay"]:
                    findings.append({"constraint": "max_delay", "var": dotted,
                                      "value": value, "bound": model["max_delay"], "status": "violation"})
    return findings


# ---------------- 单世界重放 ----------------

def replay_world(plan, run, world):
    actions = index_actions(plan)
    events = []
    tokens = {}
    actors = {}
    base_place = None
    seq = 0

    def add(kind, node, **detail):
        nonlocal seq
        seq += 1
        events.append({"seq": seq, "kind": kind, "node_id": (node or {}).get("id"),
                       "node_kind": (node or {}).get("kind"), "detail": detail})

    for s in plan.get("statements", []):
        k = s.get("kind")
        if k == "assign":
            for t in s.get("targets", []):
                actors[t] = {"place": s.get("value")}
            base_place = s.get("value")
            add("setup_assign", s, value=s.get("value"), targets=s.get("targets"))
        elif k == "share_token":
            init = s.get("initial")
            if init is None:
                init = base_place
            tokens[s["name"]] = {"current": init, "versions": [
                {"version": 0, "value": init, "writer_actor": "setup", "node_id": s.get("id")}]}
            add("share_token", s, token=s["name"], initial=init)

    used = {}
    for ev in world["events"]:
        op = ev["op"]
        nodes = actions.get(op, [])
        if not nodes:
            add("unmatched_observation", None, op=op, t=ev["t"])
            continue
        i = used.get(op, 0)
        node = nodes[i] if i < len(nodes) else nodes[-1]
        used[op] = i + 1
        if op == "wait":
            cell = tokens.get(node["token"]) or {"current": None, "versions": []}
            tokens[node["token"]] = cell
            ver = cell["versions"][-1] if cell["versions"] else {"writer_actor": None, "node_id": None}
            add("wait_bind", node, actor=node.get("actor"), token=node["token"],
                at_time=ev["t"], bound_place=cell["current"],
                read_version=len(cell["versions"]) - 1,
                read_version_writer=ver.get("writer_actor"))
        elif op == "move":
            parent = find_enclosing_if(plan, node.get("id"))
            taken = True
            cond_value = None
            writer = "scene"
            if parent is not None:
                cond_value = eval_expr(parent["condition"], run.get("inputs") or {})
                taken = bool(cond_value)
                cref = parent["condition"].get("ref") if parent.get("condition") else None
                if cref and "." in cref:
                    writer = cref.split(".", 1)[0]
                add("condition_eval", parent.get("condition"), value=cond_value, taken=taken)
                add("branch", parent, taken=taken, at_time=ev["t"])
                if not taken:
                    add("branch_skipped", node, at_time=ev["t"])
                    continue
            cell = tokens.get(node["token"]) or {"current": None, "versions": []}
            tokens[node["token"]] = cell
            before = cell["current"]
            version_no = len(cell["versions"])
            cell["versions"].append({"version": version_no, "value": node.get("value"),
                                     "writer_actor": writer, "node_id": node.get("id"),
                                     "at_time": ev["t"]})
            cell["current"] = node.get("value")
            add("action_move", node, token=node["token"], actor=writer, at_time=ev["t"],
                before=before, after=node.get("value"), version=version_no)
        else:
            add("device_action", node, object=node.get("object"), value=node.get("value"), at_time=ev["t"])

    timeline = timeline_events(run)
    probe_values = {}
    wait_ts = [e["t"] for e in timeline if e["op"] == "wait"]
    action_ts = [e["t"] for e in timeline if e["op"] in ("move", "wait", "switch", "play")]
    if "wait_time" in plan.get("probes", []):
        probe_values["wait_time"] = wait_ts[-1] if wait_ts else None
    if "transfer" in plan.get("probes", []):
        probe_values["transfer"] = max(action_ts) if action_ts else None

    checks = []
    for s in plan.get("statements", []):
        if s.get("kind") == "check":
            value = probe_values.get(s["metric"])
            bound = s.get("bound")
            passed = value is not None and value <= bound
            checks.append({"node_id": s.get("id"), "metric": s["metric"], "value": value,
                           "bound": bound, "passed": passed})
            add("check", s, metric=s["metric"], value=value, bound=bound, passed=passed)

    return {"world_id": world["world_id"], "events": events, "tokens": tokens,
            "probes": probe_values, "checks": checks,
            "preconditions": world.get("preconditions", [])}


# ---------------- 结论判定（与 conclusions.py 同口径） ----------------

def rendezvous(trace, run):
    waits = [e for e in trace["events"] if e["kind"] == "wait_bind"]
    if not waits:
        return {"status": "indeterminate", "value": None, "summary": "无 wait_bind"}
    w = waits[0]
    d = w["detail"]
    token = d["token"]
    bound = d["bound_place"]
    cell = trace["tokens"].get(token, {})
    versions = cell.get("versions", [])
    agreed = versions[0]["value"] if versions else None
    prior = [e for e in trace["events"] if e["kind"] == "action_move"
             and e["detail"].get("token") == token and e["seq"] < w["seq"]]
    rewrite = prior[-1] if prior else None
    causal = bound != agreed and rewrite is not None and rewrite["detail"].get("after") == bound
    receipt = run.get(token)
    receipt_match = (receipt == bound) if receipt is not None else None
    if causal:
        return {"status": "confirmed", "value": True,
                "summary": "wait 绑定 %r 不同于约定 %r，且由前置跨演员改写造成" % (bound, agreed),
                "agreed": agreed, "waited": bound, "rewrite_before_wait": True,
                "receipt_match": receipt_match, "world_id": trace["world_id"],
                "order_preconditions": trace.get("preconditions", [])}
    return {"status": "refuted", "value": False,
            "summary": "wait 绑定时共享对象仍为约定地点 %r（或改写在其后）" % agreed,
            "agreed": agreed, "waited": bound,
            "rewrite_before_wait": bool(rewrite), "receipt_match": receipt_match,
            "world_id": trace["world_id"],
            "order_preconditions": trace.get("preconditions", [])}


def replay_all():
    plan = EVIDENCE["plan"]
    model = EVIDENCE.get("model")
    plan_ops = set(index_actions(plan).keys())
    runs_out = {}
    for run in EVIDENCE["runs"]:
        constraints = check_constraints(model, run)
        status, worlds = resolve_order(run, plan_ops)
        traces = [replay_world(plan, run, w) for w in worlds]
        world_verdicts = [rendezvous(t, run) for t in traces]
        if status == "unknown" or len(traces) > 1:
            vals = {v["value"] for v in world_verdicts}
            agg = {"status": "indeterminate", "value": None} if len(vals) > 1 else (
                {"status": "confirmed", "value": True} if vals == {True}
                else {"status": "refuted", "value": False})
        else:
            v = world_verdicts[0]
            agg = {"status": v["status"], "value": v["value"]}
        runs_out[run["id"]] = {"ordering_status": status, "constraints": constraints,
                               "worlds": world_verdicts, "aggregate": agg,
                               "probes": traces[0]["probes"], "checks": traces[0]["checks"]}
    return runs_out


def build_summary(runs_out):
    comp = EVIDENCE.get("comparison") or {}
    old_id, cand_id = comp.get("old"), comp.get("candidate")
    assessments = []
    blocking_items = []
    separate = []
    decision = "old_counterexample_cannot_block_with_boundary"

    if old_id in runs_out and cand_id in runs_out:
        old_m = runs_out[old_id]["aggregate"]
        cand_m = runs_out[cand_id]["aggregate"]
        old_w = runs_out[old_id]["worlds"][0]
        cand_w = runs_out[cand_id]["worlds"][0]
        # missed_meetup 分类
        changes = []
        if cand_m["status"] == "indeterminate":
            miss_cls = "indeterminate_order"
        elif old_w.get("rewrite_before_wait") is not cand_w.get("rewrite_before_wait"):
            miss_cls = "premise_changed"
            changes.append({"premise": "shared_rewrite_order",
                            "old_rewrite_before_wait": old_w.get("rewrite_before_wait"),
                            "candidate_rewrite_before_wait": cand_w.get("rewrite_before_wait"),
                            "old_waited": old_w.get("waited"),
                            "candidate_waited": cand_w.get("waited")})
            if old_w.get("waited") != cand_w.get("waited"):
                changes.append({"premise": "wait_bound_place",
                               "old": old_w.get("waited"),
                               "candidate": cand_w.get("waited")})
        elif old_m["value"] is True and cand_m["value"] is True:
            miss_cls = "reproduced"
        else:
            miss_cls = "mixed"
        assessments.append({"question": "missed_meetup", "classification": miss_cls,
                           "old": {"status": old_m["status"], "value": old_m["value"]},
                           "candidate": {"status": cand_m["status"], "value": cand_m["value"]},
                           "premise_changes": changes})
        if miss_cls == "reproduced" and cand_m["value"] is True:
            separate.append({"target": "missed_meetup", "decision": "do_not_approve"})
        # shorter_wait 实际差异
        ot = runs_out[old_id]["probes"].get("transfer")
        nt = runs_out[cand_id]["probes"].get("transfer")
        delta = (ot - nt) if isinstance(ot, (int, float)) and isinstance(nt, (int, float)) else None
        shorter_ok = bool(delta is not None and delta > 0)
        assessments.append({"question": "shorter_wait",
                            "classification": "reproduced" if shorter_ok else "not_reproduced",
                            "delta_minutes": delta,
                            "transfer_old": ot, "transfer_candidate": nt})
        if shorter_ok:
            separate.append({"target": "shorter_wait", "decision": "approve_separately",
                             "delta_minutes": delta})
        # prior 与阻断核定
        can_block = False
        uncertain = False
        for prior in EVIDENCE.get("prior", []):
            for q in prior.get("scope", []):
                if q != "missed_meetup":
                    continue
                on_cand = runs_out[cand_id]["aggregate"]
                if on_cand["status"] == "confirmed" and on_cand["value"] is True:
                    replayable = True
                    can_block = True
                elif on_cand["status"] == "indeterminate":
                    replayable = "uncertain"
                    uncertain = True
                else:
                    replayable = False
                blocking_items.append({"prior_ref": prior.get("ref"), "target": q,
                                       "chain_on_candidate": replayable})
        if can_block:
            decision = "block_formal_trial"
        elif uncertain:
            decision = "indeterminate_needs_ordering_evidence"
        else:
            decision = "old_counterexample_cannot_block_with_boundary"

    return {"runs": runs_out, "assessments": assessments,
            "blocking_decision": decision, "blocking_items": blocking_items,
            "separate_approvals": separate,
            "boundary": EVIDENCE.get("boundary", {})}


def check_against_expected(summary):
    expected = EVIDENCE.get("expected") or {}
    problems = []

    def walk(actual, exp, path=""):
        if isinstance(exp, dict):
            for k, v in exp.items():
                if k not in actual:
                    problems.append("缺少字段 %s" % (path + "/" + k))
                else:
                    walk(actual[k], v, path + "/" + k)
        elif isinstance(exp, list):
            if not isinstance(actual, list) or len(actual) != len(exp):
                problems.append("列表长度不符 %s: 期望 %r 实际 %r" % (path, exp, actual))
            else:
                for i, (a, e) in enumerate(zip(actual, exp)):
                    walk(a, e, "%s[%d]" % (path, i))
        else:
            if actual != exp:
                problems.append("值不符 %s: 期望 %r 实际 %r" % (path, exp, actual))

    walk(summary, expected)
    return problems


def render_human(summary):
    out = []
    out.append("缩减场景重放结果（自包含程序，重放边界：%s）"
               % EVIDENCE.get("boundary", {}).get("source_sha256", "")[:12])
    for rid, r in summary["runs"].items():
        out.append("")
        out.append("● 运行 %s（顺序：%s，约束问题 %d 项）"
                    % (rid, r["ordering_status"], len(r["constraints"])))
        for w in r["worlds"]:
            tag = w.get("world_id") or "confirmed"
            out.append("  - 世界 %s：missed_meetup=%s (%s)"
                       % (tag, w["value"], w["status"]))
            out.append("    %s" % w["summary"])
            if w.get("receipt_match") is not None:
                out.append("    设备回执交叉核对：%s" % ("一致" if w["receipt_match"] else "不一致"))
        out.append("  探针: %s；约束检查: %s"
                   % (json.dumps(r["probes"], ensure_ascii=False),
                      ", ".join("%s=%s/%s %s" % (c["metric"], c["value"], c["bound"],
                                                "PASS" if c["passed"] else "FAIL")
                                for c in r["checks"])))
    out.append("")
    out.append("修订对照分类：")
    for a in summary["assessments"]:
        out.append("  - %s: %s" % (a["question"], a["classification"]))
        if "delta_minutes" in a and a["delta_minutes"] is not None:
            out.append("    transfer %s → %s，差异 %s 分钟"
                       % (a["transfer_old"], a["transfer_candidate"], a["delta_minutes"]))
        for ch in a.get("premise_changes", []):
            if ch.get("premise") == "shared_rewrite_order":
                out.append("    前提变化 shared_rewrite_order：旧 rewrite_before_wait=%s（等待绑定 %r）"
                           " → 候选 %s（等待绑定 %r）"
                           % (ch.get("old_rewrite_before_wait"), ch.get("old_waited"),
                              ch.get("candidate_rewrite_before_wait"), ch.get("candidate_waited")))
            else:
                out.append("    前提变化 %s：%r → %r"
                           % (ch.get("premise"), ch.get("old"), ch.get("candidate")))
    out.append("")
    out.append("阻断核定：%s" % summary["blocking_decision"])
    for it in summary["blocking_items"]:
        out.append("  - 旧反例 %s / %s 在候选运行上的因果链：%s"
                   % (it["prior_ref"], it["target"], it["chain_on_candidate"]))
    for s in summary["separate_approvals"]:
        out.append("  - 单独核准：%s → %s (%s)" % (s["target"], s["decision"],
                                                    s.get("delta_minutes", "")))
    return "\n".join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description="scenelang 生成的缩减场景重放程序")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    parser.add_argument("--check", action="store_true", help="与编译时期望结论比对")
    args = parser.parse_args(argv)
    summary = build_summary(replay_all())
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=False))
    else:
        print(render_human(summary))
    if args.check:
        problems = check_against_expected(summary)
        if problems:
            print("\n[CHECK] 与编译时期望不一致：", file=sys.stderr)
            for p in problems:
                print("  - " + p, file=sys.stderr)
            return 1
        print("\n[CHECK] 缩减程序重放结论与编译核定一致。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''
