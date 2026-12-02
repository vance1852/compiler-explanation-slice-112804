"""端到端分析：重放全部相关运行 → 判定目标 → 修订对照 → prior 核定。

输出一个完全可 JSON 序列化的 ``analysis`` 字典，供 evidence.json、
报告与生成的独立重放程序共用同一套结论口径。
"""

from __future__ import annotations

from typing import Any

from .conclusions import (
    evaluate_run_target, shorter_wait_verdict, rendezvous_verdict,
)
from .package import Package
from .runtime import ReplayResult, replay_package

TOOL_NAME = "scenelang"
TOOL_VERSION = "1.0.0"


def _signature_missed(verdict: dict[str, Any]) -> dict[str, Any]:
    m = verdict.get("metrics", {})
    return {
        "status": verdict.get("status"),
        "value": verdict.get("value"),
        "agreed_place": m.get("agreed_place"),
        "waited_place": m.get("waited_place"),
        "rewrite_before_wait": m.get("rewrite_before_wait"),
        "order": m.get("order"),
        "receipt_match": (m.get("receipt") or {}).get("match") if m.get("receipt") else None,
    }


def _classify_missed(old_v: dict[str, Any], cand_v: dict[str, Any]) -> dict[str, Any]:
    old_sig = _signature_missed(old_v)
    if cand_v.get("status") == "indeterminate":
        worlds = []
        for w in cand_v.get("worlds", []):
            worlds.append({
                "world_id": w.get("world_id"),
                "status": w.get("status"),
                "value": w.get("value"),
                "signature": _signature_missed(w),
                "order": w.get("order"),
                "preconditions": w.get("order_preconditions", []),
            })
        return {
            "classification": "indeterminate_order",
            "label": "修订运行顺序无法确认，两种合法解释并存",
            "old_signature": old_sig,
            "candidate_signatures": worlds,
            "premise_changes": [],
        }
    cand_sig = _signature_missed(cand_v)
    changes: list[dict[str, Any]] = []
    if old_sig.get("rewrite_before_wait") is not cand_sig.get("rewrite_before_wait"):
        changes.append({
            "premise": "shared_rewrite_order",
            "old": {"rewrite_before_wait": old_sig.get("rewrite_before_wait"),
                    "order": old_sig.get("order"),
                    "waited_place": old_sig.get("waited_place")},
            "candidate": {"rewrite_before_wait": cand_sig.get("rewrite_before_wait"),
                          "order": cand_sig.get("order"),
                          "waited_place": cand_sig.get("waited_place")},
            "meaning": "修订记录中 wait 先于 move：共享集合点的改写发生在 group 绑定之后，"
                       "旧反例的因果链在修订前提上不可达",
        })
    if old_sig.get("waited_place") != cand_sig.get("waited_place"):
        changes.append({
            "premise": "wait_bound_place",
            "old": old_sig.get("waited_place"),
            "candidate": cand_sig.get("waited_place"),
            "meaning": "wait 实际绑定的集合点值改变（并有设备回执交叉印证）",
        })
    if changes:
        return {
            "classification": "premise_changed",
            "label": "修订已改变实际前提：旧结论不能在修订场景原样复现",
            "old_signature": old_sig,
            "candidate_signature": cand_sig,
            "premise_changes": changes,
        }
    if old_v.get("status") == "confirmed" and cand_v.get("status") == "confirmed":
        return {
            "classification": "reproduced",
            "label": "结论在缩减场景复现，且关键因果前提未变",
            "old_signature": old_sig,
            "candidate_signature": cand_sig,
            "premise_changes": [],
        }
    return {
        "classification": "mixed",
        "label": "结论状态发生变化但未定位到明确前提差异",
        "old_signature": old_sig,
        "candidate_signature": cand_sig,
        "premise_changes": changes,
    }


def _generic_assessment(q: str, pkg: Package, results: dict[str, ReplayResult]) -> dict[str, Any]:
    """未知问题名的兜底：汇总双方运行的探针/约束/路径事实，保证换脚本也有可用材料。"""
    comp = pkg.comparison or {}
    old_id, cand_id = comp.get("old"), comp.get("candidate")
    facts = {}
    for rid in (old_id, cand_id):
        if rid in results:
            t = results[rid].primary_trace().to_dict()
            facts[rid] = {
                "probes": t.get("probes"),
                "checks": t.get("checks"),
                "path_node_ids": t.get("path_node_ids"),
                "events": [e["kind"] for e in t.get("events", [])],
                "ordering_status": results[rid].ordering.status,
            }
    return {
        "question": q,
        "classification": "generic_material",
        "label": "未登记专用判定器，已提供可追溯的实际差异材料供复核",
        "facts": facts,
    }


def analyze_package(pkg: Package, targets: list[str] | None = None) -> dict[str, Any]:
    comp = pkg.comparison or {}
    questions = list(comp.get("questions") or targets or ["missed_meetup", "shorter_wait"])
    if targets:
        for t in targets:
            if t not in questions:
                questions.append(t)

    run_ids = [r.id for r in pkg.evidence_runs()]
    results = replay_package(pkg, run_ids)
    # 对照双方若不在 evidence_runs（理论上不会），补跑
    for rid in (comp.get("old"), comp.get("candidate")):
        if rid and rid not in results:
            results[rid] = replay_package(pkg, [rid])[rid]

    run_verdicts: dict[str, dict[str, Any]] = {}
    for rid, rr in results.items():
        run_verdicts[rid] = {
            q: evaluate_run_target(q, rr) for q in questions
        }

    assessments: list[dict[str, Any]] = []
    for q in questions:
        if q == "missed_meetup" and comp.get("old") in results and comp.get("candidate") in results:
            old_v = run_verdicts[comp["old"]][q]
            cand_v = run_verdicts[comp["candidate"]][q]
            assessment = _classify_missed(old_v, cand_v)
            assessment.update({"question": q,
                               "old_verdict": old_v,
                               "candidate_verdict": cand_v})
            assessments.append(assessment)
        elif q == "shorter_wait" and comp.get("old") in results and comp.get("candidate") in results:
            verdict = shorter_wait_verdict(results[comp["old"]], results[comp["candidate"]])
            assessment = {
                "question": q,
                "classification": "reproduced" if verdict["value"] else "not_reproduced",
                "label": ("时序收益在对照运行的实际差异中复现，且不依赖集合点顺序前提"
                          if verdict["value"] else "对照未观察到缩短"),
                "verdict": verdict,
            }
            assessments.append(assessment)
        else:
            assessments.append(_generic_assessment(q, pkg, results))

    prior_review = _review_prior(pkg, results, questions)
    blocking = _blocking_decision(pkg, assessments, prior_review, results)

    # 未知顺序运行的残留风险（包内任一 run 顺序 unknown）
    residual = []
    for rid, rr in results.items():
        if rr.ordering.status == "unknown":
            for w in rr.ordering.worlds:
                v = rendezvous_verdict(
                    next(t.to_dict() for t in rr.traces if t.world_id == w.world_id))
                residual.append({
                    "run_id": rid, "world_id": w.world_id,
                    "order": w.ordered_ops(),
                    "missed_meetup_value": v.get("value"),
                    "preconditions": w.preconditions,
                })

    return {
        "tool": {"name": TOOL_NAME, "version": TOOL_VERSION},
        "fingerprints": {
            "source.txt": pkg.source_sha256,
            "scenario.json": pkg.scenario_sha256,
        },
        "targets": questions,
        "run_ids": list(results.keys()),
        "replays": {rid: rr.to_dict() for rid, rr in results.items()},
        "run_verdicts": run_verdicts,
        "assessments": assessments,
        "prior_review": prior_review,
        "blocking_decision": blocking,
        "residual_uncertainty": residual,
    }


def _review_prior(pkg: Package, results: dict[str, ReplayResult],
                  questions: list[str]) -> list[dict[str, Any]]:
    reviewed = []
    for item in pkg.prior or []:
        ref = item.get("ref", "<unnamed>")
        run_id = item.get("run")
        scope = list(item.get("scope", []))
        entry: dict[str, Any] = {"ref": ref, "run": run_id, "scope": scope,
                                 "linked_contract": item.get("contract"),
                                 "checks": [], "verified": False}
        if run_id not in results:
            entry["error"] = f"prior 引用的 run {run_id} 不在包内"
            reviewed.append(entry)
            continue
        ok_all = True
        for q in scope:
            if q == "missed_meetup":
                v = evaluate_run_target(q, results[run_id])
                ok = v.get("status") == "confirmed" and v.get("value") is True
                entry["checks"].append({
                    "target": q, "status": v.get("status"), "value": v.get("value"),
                    "title": v.get("title"), "summary": v.get("summary"),
                    "chain_length": len(v.get("chain", [])),
                })
            else:
                v = evaluate_run_target(q, results[run_id])
                ok = v.get("status") in ("confirmed", "recorded")
                entry["checks"].append({"target": q, "status": v.get("status"),
                                        "title": v.get("title")})
            ok_all = ok_all and ok
        entry["verified"] = ok_all
        reviewed.append(entry)
    return reviewed


def _chain_replayable(q: str, rr: ReplayResult) -> dict[str, Any]:
    """旧反例的因果链能否在候选运行的实际前提上重放。"""
    if q == "missed_meetup":
        v = evaluate_run_target(q, rr)
        if v.get("status") == "confirmed" and v.get("value") is True:
            sig = _signature_missed(v)
            return {"replayable": True, "basis": "候选运行仍满足 move 先于 wait 的改写链",
                    "signature": sig}
        if v.get("status") == "indeterminate":
            return {"replayable": "uncertain",
                    "basis": "候选运行顺序未知，move-first 世界仍使旧链可达",
                    "worlds": [{"world_id": w.get("world_id"), "value": w.get("value")}
                               for w in v.get("worlds", [])]}
        sig = _signature_missed(v)
        return {"replayable": False,
                "basis": v.get("summary", ""), "signature": sig}
    return {"replayable": None, "basis": "该目标无专用反例链判定"}


def _blocking_decision(pkg: Package, assessments: list[dict[str, Any]],
                      prior_review: list[dict[str, Any]],
                      results: dict[str, ReplayResult]) -> dict[str, Any]:
    comp = pkg.comparison or {}
    cand_id = comp.get("candidate")
    boundaries = {
        "package_folder": str(pkg.folder),
        "source_sha256": pkg.source_sha256,
        "scenario_sha256": pkg.scenario_sha256,
        "comparison_old": comp.get("old"),
        "comparison_candidate": cand_id,
        "replay_runs": list(results.keys()),
        "tool": f"{TOOL_NAME} {TOOL_VERSION}",
        "rule": ("结论仅在上述字节指纹与运行记录构成的重放边界内有效；"
                 "换脚本/换对照运行必须重新编译与核定。"),
    }

    blocking_items = []
    can_block_overall = False
    uncertain_overall = False
    for prior in prior_review:
        for q in prior.get("scope", []):
            replay = _chain_replayable(q, results[cand_id]) if cand_id in results else \
                {"replayable": None, "basis": "缺少候选运行"}
            item = {
                "prior_ref": prior["ref"],
                "prior_run": prior["run"],
                "target": q,
                "prior_verified_on_its_run": prior.get("verified"),
                "chain_on_candidate": replay,
            }
            blocking_items.append(item)
            if replay.get("replayable") is True:
                can_block_overall = True
            elif replay.get("replayable") == "uncertain":
                uncertain_overall = True

    # 可单独核准的未受影响建议：对照中正面复现且前提未被修订破坏的目标
    separate_approvals = []
    for a in assessments:
        q = a.get("question")
        if q == "shorter_wait" and a.get("classification") == "reproduced":
            m = a.get("verdict", {}).get("metrics", {})
            separate_approvals.append({
                "target": q,
                "decision": "approve_separately",
                "basis": a.get("label"),
                "actual_delta_minutes": m.get("delta_minutes"),
                "boundary": "仅核准计时收益部分；不覆盖集合点安全前提",
            })
        if q == "missed_meetup" and a.get("classification") == "reproduced" \
                and a.get("candidate_verdict", {}).get("value") is True:
            separate_approvals.append({
                "target": q,
                "decision": "do_not_approve",
                "basis": "旧反例链在修订版仍复现，该建议不能进入正式试行",
            })

    if can_block_overall:
        decision = "block_formal_trial"
        conclusion = "旧反例的因果前提在修订候选运行中仍然成立，旧反例可以阻止该建议进入正式试行。"
    elif uncertain_overall:
        decision = "indeterminate_needs_ordering_evidence"
        conclusion = "候选运行存在无法确认的顺序，旧反例在一个合法世界中仍可达；" \
                     "不得直接放行，需补充先后记录或加顺序约束后再核定。"
    else:
        decision = "old_counterexample_cannot_block_with_boundary"
        conclusion = ("旧反例（prior）在其原始运行上经缩减重放核实成立，"
                      "但其因果前提在修订候选运行的实际记录中已改变、链条不可重放；"
                      "因此不能用该旧反例阻止修订版建议进入正式试行。"
                      "该结论受字节指纹与运行边界约束；包内未知顺序的合法解释仍需保留并在试行中设防。")

    return {
        "decision": decision,
        "conclusion": conclusion,
        "items": blocking_items,
        "separate_approvals": separate_approvals,
        "replay_boundary": boundaries,
        "note": "本核定只处理‘旧反例能否阻止当前修订建议’；不替代正式试行的安全审查。",
    }
