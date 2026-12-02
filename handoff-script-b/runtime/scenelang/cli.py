"""scenelang 命令行：inspect / replay / compare / slice / handoff / review。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import __version__
from .analysis import analyze_package
from .handoff import build_handoff, review_handoff
from .package import load_package
from .parser import ParseError
from .slicer import build_slice


def _dump(obj: Any) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2, default=str))


def _targets_from_args(args: argparse.Namespace, pkg) -> list[str]:
    if args.targets:
        return [t.strip() for t in args.targets.split(",") if t.strip()]
    questions = (pkg.comparison or {}).get("questions")
    if questions:
        return list(questions)
    return ["missed_meetup", "shorter_wait"]


def cmd_inspect(args: argparse.Namespace) -> int:
    pkg = load_package(Path(args.package).resolve())
    scene = pkg.scene
    info = {
        "package": str(pkg.folder),
        "tool_version": __version__,
        "fingerprints": {"source.txt": pkg.source_sha256,
                         "scenario.json": pkg.scenario_sha256},
        "scene": {"name": scene.name, "source": scene.source_name,
                 "span": scene.span.to_dict()},
        "statements": [
            {"id": n.id, "kind": n.kind(), "span": n.span.to_dict(),
             "text": getattr(n, "_verbatim", None)}
            for n in scene.body
        ],
        "probes": [{"id": p.id, "names": p.names, "span": p.span.to_dict()}
                   for p in scene.probes],
        "model": pkg.model.raw if pkg.model else None,
        "runs": [{"id": r.id, "times": r.times, "meetup": r.meetup,
                  "time_order": r.time_order, "inputs": r.inputs}
                 for r in pkg.runs.values()],
        "comparison": pkg.comparison,
        "prior": pkg.prior,
    }
    _dump(info)
    return 0


def cmd_replay(args: argparse.Namespace) -> int:
    pkg = load_package(Path(args.package).resolve())
    run_ids = [args.run] if args.run else [r.id for r in pkg.evidence_runs()]
    from .runtime import replay_package
    results = replay_package(pkg, run_ids)
    if args.json:
        _dump({rid: rr.to_dict() for rid, rr in results.items()})
        return 0
    for rid, rr in results.items():
        print(f"== 运行 {rid}（顺序状态：{rr.ordering.status}）")
        print(f"   依据：{rr.ordering.basis}")
        for t in rr.traces:
            d = t.to_dict()
            print(f"  -- 世界 {d['world_id']}，实际路径节点：{', '.join(d['path_node_ids'])}")
            for e in d["events"]:
                extra = {k: v for k, v in e["detail"].items()
                         if k in ("op", "t", "token", "before", "after",
                                  "bound_place", "taken", "value", "actor", "at_time")}
                print(f"     {e['seq']:>2} {e['kind']:<18} {e.get('node_kind') or '':<12} {extra}")
            print(f"     probes={d['probes']}")
            for c in d["checks"]:
                print(f"     check {c['metric']} {c['value']} <= {c['bound']:g} "
                      f"-> {'PASS' if c['passed'] else 'FAIL'}")
            if d["constraint_findings"]:
                print(f"     模型约束问题：{d['constraint_findings']}")
            for r in d["receipt_corroboration"]:
                print(f"     回执核对 {r['token']}: replay={r['replay_value']!r} "
                      f"receipt={r['receipt_value']!r} match={r['match']}")
    return 0


def cmd_compare(args: argparse.Namespace) -> int:
    pkg = load_package(Path(args.package).resolve())
    targets = _targets_from_args(args, pkg)
    analysis = analyze_package(pkg, targets)
    if args.json:
        _dump(analysis)
        return 0
    print(f"场景包：{args.package}")
    print(f"指纹：source={analysis['fingerprints']['source.txt'][:16]}… "
          f"scenario={analysis['fingerprints']['scenario.json'][:16]}…")
    for a in analysis["assessments"]:
        print(f"\n● {a['question']} → {a['classification']}")
        if "label" in a:
            print(f"  {a['label']}")
        if a["question"] == "missed_meetup" and "old_verdict" in a:
            for side, label in (("old_verdict", pkg.comparison.get("old")),
                                ("candidate_verdict", pkg.comparison.get("candidate"))):
                v = a[side]
                print(f"  {label}: {v.get('status')}/{v.get('value')} — {v.get('summary','')}")
                for w in v.get("worlds", []) or []:
                    print(f"    世界 {w.get('world_id')}: {w.get('status')}/{w.get('value')} — {w.get('summary')}")
            for ch in a.get("premise_changes", []):
                print(f"  前提变化[{ch['premise']}]: {ch['meaning']}")
        if a["question"] == "shorter_wait" and "verdict" in a:
            print(f"  {a['verdict']['summary']}")
    bd = analysis["blocking_decision"]
    print(f"\n阻断核定：{bd['decision']}")
    print(bd["conclusion"])
    for s in bd["separate_approvals"]:
        print(f"  单独核准：{s['target']} → {s['decision']}")
    if analysis["residual_uncertainty"]:
        print("\n未决顺序的合法世界（已全部保留）：")
        for u in analysis["residual_uncertainty"]:
            print(f"  - {u['run_id']}/{u['world_id']} 顺序={u['order']} "
                  f"missed={u['missed_meetup_value']}")
    return 0


def cmd_slice(args: argparse.Namespace) -> int:
    pkg = load_package(Path(args.package).resolve())
    targets = _targets_from_args(args, pkg)
    sl = build_slice(pkg, targets)
    if args.out:
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "reduced.scene").write_text(sl.reduced_scene_text, encoding="utf-8")
        _dump({"written": str(out / "reduced.scene"), "slice": sl.to_dict()})
    else:
        print(sl.reduced_scene_text)
        print("\n# ---- 切片元数据 ----", file=sys.stderr)
        _dump(sl.to_dict())
    return 0


def cmd_handoff(args: argparse.Namespace) -> int:
    pkg = load_package(Path(args.package).resolve())
    targets = _targets_from_args(args, pkg)
    result = build_handoff(pkg, targets, args.out, run_self_check=not args.no_self_check)
    print(f"移交包已生成：{result.out_dir}")
    print(f"  缩减场景 : {result.reduced_scene_path}")
    print(f"  缩减程序 : {result.program_path}")
    print(f"  复核入口 : {result.review_path}")
    print(f"  证据     : {result.evidence_path}")
    print(f"  清单     : {result.manifest_path}")
    if result.check_output:
        last = [ln for ln in result.check_output.splitlines() if "CHECK" in ln]
        for ln in last:
            print("  " + ln.strip())
    if result.review_output:
        last = [ln for ln in result.review_output.splitlines() if "REVIEW" in ln]
        for ln in last:
            print("  " + ln.strip())
    return 0


def cmd_review(args: argparse.Namespace) -> int:
    result = review_handoff(args.handoff_dir)
    if args.json:
        _dump(result)
    else:
        print(result["human_report"])
    return 0 if result["ok"] else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python3 -m scenelang",
        description="场馆场景语言：编译、重放、依赖切片与可移交复核包生成")
    parser.add_argument("--version", action="version", version=f"scenelang {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_inspect = sub.add_parser("inspect", help="解析并打印场景结构、模型与记录")
    p_inspect.add_argument("--package", default="examples", help="交换包目录（默认 examples）")
    p_inspect.set_defaults(func=cmd_inspect)

    p_replay = sub.add_parser("replay", help="按设备记录重放并输出追溯")
    p_replay.add_argument("--package", default="examples")
    p_replay.add_argument("--run", help="只重放指定 run id")
    p_replay.add_argument("--json", action="store_true")
    p_replay.set_defaults(func=cmd_replay)

    p_compare = sub.add_parser("compare", help="修订对照、分类与旧反例阻断核定")
    p_compare.add_argument("--package", default="examples")
    p_compare.add_argument("--targets", help="逗号分隔目标，默认取 comparison.questions")
    p_compare.add_argument("--json", action="store_true")
    p_compare.set_defaults(func=cmd_compare)

    p_slice = sub.add_parser("slice", help="计算依赖锥并输出缩减场景")
    p_slice.add_argument("--package", default="examples")
    p_slice.add_argument("--targets", help="逗号分隔目标")
    p_slice.add_argument("--out", help="写入目录（不指定则打印缩减源码与元数据）")
    p_slice.set_defaults(func=cmd_slice)

    p_hand = sub.add_parser("handoff", help="生成完整可移交复核包")
    p_hand.add_argument("--package", default="examples")
    p_hand.add_argument("--targets", help="逗号分隔目标")
    p_hand.add_argument("--out", default="handoff", help="输出目录（默认 handoff）")
    p_hand.add_argument("--no-self-check", action="store_true", help="跳过生成后自检")
    p_hand.set_defaults(func=cmd_handoff)

    p_rev = sub.add_parser("review", help="复核已生成的移交包")
    p_rev.add_argument("handoff_dir", help="移交包目录")
    p_rev.add_argument("--json", action="store_true")
    p_rev.set_defaults(func=cmd_review)
    return parser


def main(argv: list[str] | None = None) -> int:
    # Windows/某些 C  locale 下保证中文输出
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8")
            except Exception:
                pass
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (ParseError, ValueError, FileNotFoundError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
