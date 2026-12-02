"""生成可移交、可在另一办公室复跑的复核包。

产物目录::

    handoff/
      README_复核说明.md        复核步骤与重放边界（中文）
      report.md                 人读核定报告
      evidence.json             缩减证据 + 完整 trace + 切片 + 对照核定 + 期望结论
      reduced.scene             缩减场景源程序（同语言，语句逐字保留）
      reduced_program.py        自包含编译产物（标准库单文件，嵌入证据，可直接重放）
      review.py                 复核入口：指纹校验 + 重编译 reduced.scene + 全量追溯
      MANIFEST.json             包内全部文件的 sha256
      original/                 原始 source.txt / scenario.json / manifest.json 字节副本
      runtime/scenelang/        与编制侧同版本的运行时（供 review.py 全量 trace）

缩减程序与 review 路径使用两套实现重放同一证据，构建时会实际运行
``reduced_program.py --check`` 与 ``review.py --check`` 做一致性自检。
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .analysis import TOOL_NAME, TOOL_VERSION, analyze_package
from .package import Package, load_package
from .slicer import build_slice, reduced_run_records
from .standalone import KERNEL_SOURCE


REVIEW_PY = r'''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""移交包复核入口：校验字节指纹，重编译 reduced.scene 并全量重放核定。

用法:
    python3 review.py            # 人读复核报告
    python3 review.py --json     # 机器可读复核结果
    python3 review.py --check    # 任一步骤不一致则退出码 1
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "runtime"))

from scenelang.handoff import review_handoff  # noqa: E402


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    as_json = "--json" in argv
    check = "--check" in argv
    result = review_handoff(HERE)
    if as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(result["human_report"])
    if check and not result["ok"]:
        print("\n[REVIEW] 复核未通过：", file=sys.stderr)
        for problem in result["problems"]:
            print("  - " + problem, file=sys.stderr)
        return 1
    if check:
        print("\n[REVIEW] 指纹、缩减场景重放与编译核定全部一致。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''


@dataclass
class HandoffResult:
    out_dir: Path
    evidence_path: Path
    reduced_scene_path: Path
    program_path: Path
    review_path: Path
    manifest_path: Path
    check_output: str
    review_output: str


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_expected_summary(analysis: dict[str, Any]) -> dict[str, Any]:
    """把库侧分析结果映射为独立内核 summary 的可比对子集。"""
    expected_runs: dict[str, Any] = {}
    for rid, rv in analysis["run_verdicts"].items():
        missed = rv.get("missed_meetup")
        replays = analysis["replays"][rid]
        if missed is None:
            continue
        if "worlds" in missed:
            worlds = [{"status": w["status"], "value": w["value"]}
                      for w in missed["worlds"]]
            aggregate = {"status": missed["status"], "value": missed["value"]}
        else:
            worlds = [{"status": missed["status"], "value": missed["value"]}]
            aggregate = {"status": missed["status"], "value": missed["value"]}
        expected_runs[rid] = {
            "ordering_status": replays["ordering"]["status"],
            "aggregate": aggregate,
            "worlds": worlds,
        }

    expected_assessments: list[dict[str, Any]] = []
    for a in analysis["assessments"]:
        q = a.get("question")
        if q == "missed_meetup" and "old_verdict" in a:
            ov, cv = a["old_verdict"], a["candidate_verdict"]
            expected_assessments.append({
                "question": q,
                "classification": a["classification"],
                "old": {"status": ov.get("status"), "value": ov.get("value")},
                "candidate": {"status": cv.get("status"), "value": cv.get("value")},
                "premise_changes": [{"premise": c["premise"]}
                                    for c in a.get("premise_changes", [])],
            })
        elif q == "shorter_wait" and "verdict" in a:
            m = a["verdict"]["metrics"]
            expected_assessments.append({
                "question": q,
                "classification": a["classification"],
                "delta_minutes": m["delta_minutes"],
                "transfer_old": m["transfer_old"],
                "transfer_candidate": m["transfer_candidate"],
            })

    bd = analysis["blocking_decision"]
    expected = {
        "runs": expected_runs,
        "assessments": expected_assessments,
        "blocking_decision": bd["decision"],
        "blocking_items": [
            {"prior_ref": item["prior_ref"], "target": item["target"],
             "chain_on_candidate": item["chain_on_candidate"].get("replayable")}
            for item in bd["items"]
        ],
        "separate_approvals": [
            {"target": s["target"], "decision": s["decision"]}
            for s in bd["separate_approvals"]
        ],
    }
    return expected


def _format_precondition(pre: dict[str, Any]) -> str:
    kind = pre.get("kind")
    if kind == "input_choice":
        return (f"输入选择 {pre.get('condition')} 必须为 {pre.get('required_value')!r}"
                f"（记录观测值 {pre.get('observed_value')!r}；来源 {pre.get('origin')}）——{pre.get('reason','')}")
    if kind == "ordering_relation":
        return (f"顺序关系 {pre.get('relation')}：改写节点 {pre.get('rewrite_node')} @t={pre.get('rewrite_at')} "
                f"先于等待节点 {pre.get('wait_node')} @t={pre.get('wait_at')}（记录 {pre.get('origin')}）——{pre.get('reason','')}")
    if kind == "shared_object_identity":
        return (f"共享同一引用对象 `{pre.get('token')}`，约定初始值 {pre.get('agreed_value')!r}——{pre.get('reason','')}")
    if kind == "timeline_observations":
        return f"时序观测前提：{pre.get('reason','')}（{pre.get('old_run')} → {pre.get('candidate_run')}）"
    return json.dumps(pre, ensure_ascii=False)


def render_report(pkg: Package, targets: list[str], analysis: dict[str, Any],
                  slice_dict: dict[str, Any]) -> str:
    fp = analysis["fingerprints"]
    bd = analysis["blocking_decision"]
    lines: list[str] = []
    lines.append("# 场馆模拟开场流程 —— 缩减场景复核报告")
    lines.append("")
    lines.append(f"- 生成工具：{TOOL_NAME} {TOOL_VERSION}（Python 标准库）")
    lines.append(f"- 目标结论：{', '.join(targets)}")
    lines.append(f"- 原始源码 `source.txt` sha256：`{fp['source.txt']}`")
    lines.append(f"- 场景记录 `scenario.json` sha256：`{fp['scenario.json']}`")
    lines.append("")
    lines.append("## 1. 核定结论总览")
    lines.append("")
    lines.append("| 结论 | 旧运行 | 修订候选 | 分类 | 核定 |")
    lines.append("|---|---|---|---|---|")
    for a in analysis["assessments"]:
        q = a["question"]
        if q == "missed_meetup" and "old_verdict" in a:
            ov, cv = a["old_verdict"], a["candidate_verdict"]
            lines.append(f"| `{q}` | {ov.get('status')} / {ov.get('value')}（{pkg.comparison.get('old')}）"
                         f" | {cv.get('status')} / {cv.get('value')}（{pkg.comparison.get('candidate')}）"
                         f" | {a['classification']} | {a['label']} |")
        elif q == "shorter_wait" and "verdict" in a:
            v = a["verdict"]
            m = v["metrics"]
            lines.append(f"| `{q}` | transfer={m['transfer_old']} | transfer={m['transfer_candidate']} "
                         f"（Δ={m['delta_minutes']} 分钟） | {a['classification']} | {v['title']} |")
        else:
            lines.append(f"| `{q}` | — | — | {a.get('classification')} | {a.get('label','')} |")
    lines.append("")
    lines.append(f"**阻断核定：`{bd['decision']}`**")
    lines.append("")
    lines.append(bd["conclusion"])
    lines.append("")
    for item in bd["items"]:
        chain = item["chain_on_candidate"]
        replayable = chain.get("replayable")
        lines.append(f"- 旧材料 `{item['prior_ref']}`（运行 {item['prior_run']}，范围 {item['target']}）"
                     f"在其原始运行上核实：{'成立' if item['prior_verified_on_its_run'] else '未通过'}；"
                     f"在修订候选 {pkg.comparison.get('candidate')} 上的因果链："
                     f"{'可重放（旧反例仍有效）' if replayable is True else ('顺序未知、存在可达世界' if replayable == 'uncertain' else '不可重放（前提已变）')}。")
    for s in bd["separate_approvals"]:
        extra = f"，实际缩短 {s.get('actual_delta_minutes')} 分钟" if s.get("actual_delta_minutes") is not None else ""
        lines.append(f"- 单独核准项：`{s['target']}` → **{s['decision']}**{extra}。{s.get('basis','')}")
    lines.append("")

    lines.append("## 2. 关键因果链与追溯坐标")
    lines.append("")
    for rid in analysis["run_ids"]:
        rv = analysis["run_verdicts"][rid].get("missed_meetup")
        if not rv:
            continue
        lines.append(f"### 运行 `{rid}`")
        worlds = rv.get("worlds") or [rv]
        for w in worlds:
            tag = w.get("world_id") or "confirmed"
            lines.append(f"**世界 `{tag}` — {w.get('title','')}（status={w.get('status')}, value={w.get('value')}）**")
            lines.append("")
            lines.append(w.get("summary", ""))
            if w.get("metrics", {}).get("path_order"):
                lines.append("")
                lines.append("实际走过的动作顺序：" + "  ⇒  ".join(w["metrics"]["path_order"]))
            lines.append("")
            for step in w.get("chain", []):
                lines.append(f"{step['seq']}.  [{step['kind']}] {step['summary']}")
            for pre in w.get("preconditions", []):
                lines.append(f"    - 前置条件：{_format_precondition(pre)}")
            for op in w.get("order_preconditions", []) or []:
                lines.append(f"    - 顺序裁决前置：{op.get('relation')} @t={op.get('at_timestamp')}：{op.get('note','')}")
            lines.append("")
    lines.append("## 3. 无法确认先后时的合法解释（不得删除任一）")
    lines.append("")
    if analysis["residual_uncertainty"]:
        for u in analysis["residual_uncertainty"]:
            lines.append(f"- 运行 `{u['run_id']}` 世界 `{u['world_id']}`，顺序 {u['order']}："
                         f"missed_meetup={u['missed_meetup_value']}；前置条件 "
                         f"{[p.get('relation') for p in u['preconditions']]}。")
        lines.append("")
        lines.append("缩减程序对该运行保留全部世界并分别给出结论；在取得明确先后记录前，"
                     "move-first 解释仍是足以造成错过集合点差异的合法前置，不能被静默删除。")
    else:
        lines.append("本包所有相关运行的动作先后均可由时间戳确认，无未决顺序世界。")
    lines.append("")

    lines.append("## 4. 切片保留与删除")
    lines.append("")
    lines.append(f"- 保留顶层语句节点：{', '.join(slice_dict['retained_body_ids'])}")
    lines.append(f"- 保留探针：{', '.join(slice_dict['retained_probe_names'])}")
    lines.append(f"- 依赖边 {len(slice_dict['cone_edges'])} 条；全部节点坐标见 `evidence.json:slice` 与 `analysis.replays`。")
    if slice_dict["pruned_nodes"]:
        lines.append("- 删除的锥外语法语句：")
        for p in slice_dict["pruned_nodes"]:
            lines.append(f"  - `{p['id']}` {p['kind']} @ {p['span']['location']}：`{p['text'][:60]}` — {p['reason']}")
    else:
        lines.append("- 源脚本本身已全部位于结论依赖锥内（无锥外语句可删）。")
    if slice_dict["pruned_fields"]:
        lines.append("- 缩减证据中裁剪的记录字段（完整字节仍在 `original/scenario.json`）：")
        for p in slice_dict["pruned_fields"]:
            lines.append(f"  - 运行 `{p['run_id']}` 字段 `{p['field']}`：{p['reason']}")
    lines.append("- **已登记模型前置约束整包保留**于 `evidence.json:model`，重放时强制校验"
                 "合法输入字段、类型与到达延时上限；任一条违反都会在 trace 的 constraint_findings 中留痕。")
    lines.append("")

    lines.append("## 5. 重放边界与复核方法")
    lines.append("")
    b = bd["replay_boundary"]
    lines.append("重放边界：")
    lines.append(f"- 包目录（编制侧）：`{b['package_folder']}`")
    lines.append(f"- 对照：`{b['comparison_old']}` → `{b['comparison_candidate']}`；重放运行：{', '.join(b['replay_runs'])}")
    lines.append(f"- 指纹：source `{b['source_sha256'][:16]}…` / scenario `{b['scenario_sha256'][:16]}…`")
    lines.append("- 本材料的结论仅在上述脚本字节、记录与目标范围内有效；更换脚本或对照运行后须重新编译核定。")
    lines.append("")
    lines.append("复核命令（复制整个 handoff 目录到另一办公室，仅需 Python 3.11+ 标准库）：")
    lines.append("")
    lines.append("```bash")
    lines.append("python3 reduced_program.py --check     # 自包含缩减程序重放并比对期望结论")
    lines.append("python3 review.py --check              # 指纹校验 + 重编译 reduced.scene + 全量 trace 核定")
    lines.append("python3 reduced_program.py --json      # 机器可读重放结果")
    lines.append("```")
    lines.append("")
    lines.append("`reduced_program.py` 不读取本目录之外的任何文件；`original/` 保存原始字节依据。")
    lines.append("")
    return "\n".join(lines)


def render_readme() -> str:
    return """# 移交复核包：场馆模拟开场流程缩减程序

本目录由 `scenelang` 从指定结论（`missed_meetup`、`shorter_wait`）编译生成，
包含可在另一办公室独立运行的缩减程序与原始依据。**只依赖 Python 3.11+ 标准库。**

## 快速复核

```bash
python3 reduced_program.py --check
python3 review.py --check
```

两条命令都应以退出码 0 结束；前者是嵌入证据的自包含编译产物，
后者会校验 `original/` 与 `MANIFEST.json` 的字节指纹、重新解析 `reduced.scene`
并用随包运行时做全量追溯，再与编译期核定结论比对。

## 文件说明

| 文件 | 作用 |
|---|---|
| `reduced.scene` | 缩减后的场景源程序（同一门场景语言；保留语句为 source.txt 逐字区间，行首注释给出原节点 id 与坐标） |
| `reduced_program.py` | 编译产物：内嵌证据与迷你重放内核，单文件、零外部依赖，`--json` 输出完整判定 |
| `review.py` + `runtime/scenelang/` | 复核入口与完整运行时（解析/网关/重放/切片/审计），可查看逐事件 trace |
| `evidence.json` | 缩减证据：模型约束、选中的现场观测段、完整 trace、数据引用、切片理由、修订对照与阻断核定、期望结论 |
| `report.md` | 人读核定报告：因果链、坐标、未决顺序的两种解释、删除项与核准决定 |
| `original/` | 编制侧 `source.txt` / `scenario.json` / `manifest.json` 的字节副本（原始依据，指纹可验） |
| `MANIFEST.json` | 本目录全部交付文件的 sha256 |

## 重放边界

结论只对 `evidence.json` 中记录的源码/场景字节指纹、运行记录
（orig / v2 / unknown）与指定目标有效。组织者更换另一份脚本或对照运行后，
应在编制侧对新交换包重新运行：

```bash
python3 -m scenelang handoff --package <新交换包目录> \
    --targets missed_meetup,shorter_wait --out handoff_new
```

新包会从实际差异重新生成带明确边界的材料，不会沿用本包的前提结论。

## 安全约定

- 访问场馆模拟器的通道只有源码 `probe` 列明的观测与交换包登记记录通道；
  原始设备流中的无关操作（如 `irrelevant-light`）不进入重放路径。
- 顺序无法确认时，程序枚举全部合法顺序世界并保留各自前置条件，不单选解释。
- 模型 `map1` 的字段白名单、类型与 `max_delay` 约束在每次重放时强制校验。
"""


def _copy_runtime(dst_runtime: Path) -> None:
    src_pkg = Path(__file__).parent
    dst_pkg = dst_runtime / "scenelang"
    if dst_pkg.exists():
        shutil.rmtree(dst_pkg)
    dst_pkg.mkdir(parents=True)
    for py in sorted(src_pkg.glob("*.py")):
        shutil.copyfile(py, dst_pkg / py.name)


def build_handoff(pkg: Package, targets: list[str], out_dir: str | Path,
                  *, run_self_check: bool = True) -> HandoffResult:
    out = Path(out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)

    analysis = analyze_package(pkg, targets)
    slice_obj = build_slice(pkg, targets)
    slice_dict = slice_obj.to_dict()
    expected = build_expected_summary(analysis)

    boundary = dict(analysis["blocking_decision"]["replay_boundary"])
    evidence = {
        "format": "scenelang-handoff-evidence/1",
        "tool": {"name": TOOL_NAME, "version": TOOL_VERSION},
        "targets": targets,
        "boundary": boundary,
        "source": {
            "source_name": "source.txt",
            "sha256": pkg.source_sha256,
            "reduced_scene": "reduced.scene",
            "original_copy": "original/source.txt",
        },
        "scenario": {
            "sha256": pkg.scenario_sha256,
            "original_copy": "original/scenario.json",
        },
        "model": pkg.model.raw if pkg.model else None,
        "runs": reduced_run_records(pkg),
        "comparison": pkg.comparison,
        "prior": pkg.prior,
        "plan": slice_obj.plan,
        "slice": slice_dict,
        "analysis": analysis,
        "expected": expected,
    }

    reduced_scene_path = out / "reduced.scene"
    reduced_scene_path.write_text(slice_obj.reduced_scene_text, encoding="utf-8")
    evidence_path = out / "evidence.json"
    _write_json(evidence_path, evidence)

    program_path = out / "reduced_program.py"
    program_source = KERNEL_SOURCE.replace("__EMBEDDED_EVIDENCE__", repr(evidence))
    program_path.write_text(program_source, encoding="utf-8")
    program_path.chmod(0o755)

    # 原始依据字节副本
    orig_dir = out / "original"
    orig_dir.mkdir(exist_ok=True)
    for name in ("source.txt", "scenario.json", "manifest.json"):
        shutil.copyfile(pkg.folder / name, orig_dir / name)

    # 随包运行时与复核入口
    runtime_dir = out / "runtime"
    _copy_runtime(runtime_dir)
    review_path = out / "review.py"
    review_path.write_text(REVIEW_PY, encoding="utf-8")
    review_path.chmod(0o755)

    (out / "README_复核说明.md").write_text(render_readme(), encoding="utf-8")
    report_path = out / "report.md"
    report_path.write_text(render_report(pkg, targets, analysis, slice_dict), encoding="utf-8")

    # MANIFEST（最后写；不含自身）
    manifest_files: dict[str, str] = {}
    for path in sorted(out.rglob("*")):
        if path.is_file() and path.name != "MANIFEST.json":
            rel = path.relative_to(out).as_posix()
            manifest_files[rel] = sha256_file(path)
    manifest = {
        "format": "scenelang-handoff-manifest/1",
        "tool": f"{TOOL_NAME} {TOOL_VERSION}",
        "files": manifest_files,
    }
    _write_json(out / "MANIFEST.json", manifest)
    manifest_path = out / "MANIFEST.json"

    check_output = ""
    review_output = ""
    if run_self_check:
        env = dict(__import__("os").environ)
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        proc = subprocess.run(
            [sys.executable, str(program_path), "--check"],
            cwd=out, capture_output=True, text=True, env=env, timeout=120,
        )
        check_output = proc.stdout + proc.stderr
        if proc.returncode != 0:
            raise HandoffError(f"生成的缩减程序自检失败:\n{check_output}")
        proc2 = subprocess.run(
            [sys.executable, str(review_path), "--check"],
            cwd=out, capture_output=True, text=True, env=env, timeout=120,
        )
        review_output = proc2.stdout + proc2.stderr
        if proc2.returncode != 0:
            raise HandoffError(f"review.py 复核自检失败:\n{review_output}")

    return HandoffResult(
        out_dir=out, evidence_path=evidence_path,
        reduced_scene_path=reduced_scene_path, program_path=program_path,
        review_path=review_path, manifest_path=manifest_path,
        check_output=check_output, review_output=review_output,
    )


class HandoffError(RuntimeError):
    pass


# ---- review.py 调用的复核逻辑 ------------------------------------------

def review_handoff(handoff_dir: str | Path) -> dict[str, Any]:
    out = Path(handoff_dir).resolve()
    problems: list[str] = []
    human: list[str] = []

    # 1) 原始字节指纹
    orig_manifest_path = out / "original" / "manifest.json"
    if not orig_manifest_path.is_file():
        problems.append("缺少 original/manifest.json 原始交接清单")
        orig_manifest = {"sha256": {}}
    else:
        orig_manifest = json.loads(orig_manifest_path.read_text(encoding="utf-8"))
    for name in ("source.txt", "scenario.json"):
        p = out / "original" / name
        if not p.is_file():
            problems.append(f"缺少 original/{name}")
            continue
        actual = hashlib.sha256(p.read_bytes()).hexdigest()
        expected = orig_manifest.get("sha256", {}).get(name)
        if actual != expected:
            problems.append(f"原始字节指纹不一致 original/{name}")
        else:
            human.append(f"[指纹] original/{name} sha256 校验通过")

    # 2) 移交包 MANIFEST
    handoff_manifest_path = out / "MANIFEST.json"
    if handoff_manifest_path.is_file():
        hm = json.loads(handoff_manifest_path.read_text(encoding="utf-8"))
        for rel, expected_hash in hm.get("files", {}).items():
            p = out / rel
            if not p.is_file():
                problems.append(f"MANIFEST 登记文件缺失: {rel}")
            elif sha256_file(p) != expected_hash:
                problems.append(f"MANIFEST 哈希不一致: {rel}")
        human.append(f"[指纹] MANIFEST 登记 {len(hm.get('files', {}))} 个文件全部核对")
    else:
        problems.append("缺少 MANIFEST.json")

    # 3) 证据与缩减场景
    evidence_path = out / "evidence.json"
    if not evidence_path.is_file():
        return {"ok": False, "problems": problems + ["缺少 evidence.json"],
                "human_report": "\n".join(human + problems)}
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    targets = evidence.get("targets", [])

    reduced_scene_path = out / "reduced.scene"
    if not reduced_scene_path.is_file():
        problems.append("缺少 reduced.scene")
        return {"ok": False, "problems": problems, "human_report": "\n".join(human + problems)}

    # 4) 用随包运行时重编译 reduced.scene，并在原始记录上全量重放
    try:
        pkg = load_package(out / "original")
        from .parser import parse_scene
        pkg.scene = parse_scene(reduced_scene_path.read_text(encoding="utf-8"),
                                source_name="reduced.scene")
        analysis2 = analyze_package(pkg, targets)
    except Exception as exc:  # noqa: BLE001 - 复核入口需要把任何失败变成结论
        problems.append(f"缩减场景重编译/重放异常: {type(exc).__name__}: {exc}")
        return {"ok": False, "problems": problems, "human_report": "\n".join(human + problems)}

    # 5) 与编译期核定结论比对（关键决策）
    old_a = evidence.get("analysis", {})
    checks = []
    if analysis2["blocking_decision"]["decision"] != \
            old_a.get("blocking_decision", {}).get("decision"):
        problems.append(
            f"阻断核定不一致: 重放={analysis2['blocking_decision']['decision']} "
            f"编译期={old_a.get('blocking_decision', {}).get('decision')}")
    else:
        checks.append(f"[核定] 阻断决策一致：{analysis2['blocking_decision']['decision']}")

    old_assess = {a.get("question"): a for a in old_a.get("assessments", [])}
    for a in analysis2["assessments"]:
        q = a.get("question")
        old = old_assess.get(q)
        if not old:
            continue
        if a.get("classification") != old.get("classification"):
            problems.append(f"目标 {q} 分类不一致: 重放={a.get('classification')} "
                            f"编译期={old.get('classification')}")
        else:
            checks.append(f"[核定] 目标 {q} 分类一致：{a.get('classification')}")
        if q == "missed_meetup":
            for side in ("old_verdict", "candidate_verdict"):
                nv = a.get(side, {})
                ov = old.get(side, {})
                if nv.get("status") != ov.get("status") or nv.get("value") != ov.get("value"):
                    problems.append(f"目标 {q} 的 {side} 判定不一致")
        if q == "shorter_wait":
            nm = a.get("verdict", {}).get("metrics", {})
            om = old.get("verdict", {}).get("metrics", {})
            if nm.get("delta_minutes") != om.get("delta_minutes"):
                problems.append("shorter_wait 实际差异分钟数不一致")

    # 6) 生成人读报告片段
    human.extend(checks)
    human.append("")
    human.append(analysis2["blocking_decision"]["conclusion"])
    human.append("")
    human.append("重放运行：" + ", ".join(analysis2["run_ids"]))
    for rid, rv in analysis2["run_verdicts"].items():
        mm = rv.get("missed_meetup")
        if mm:
            human.append(f"  - {rid}: missed_meetup={mm.get('status')}/{mm.get('value')}")
    if problems:
        human.append("")
        human.append("复核发现问题：")
        human.extend("  * " + p for p in problems)
    else:
        human.append("")
        human.append("复核通过：缩减程序可在本目录自洽重放，结论与原始依据和编译核定一致。")

    return {
        "ok": not problems,
        "problems": problems,
        "checks": checks,
        "human_report": "\n".join(human),
        "replayed": {
            "decisions": analysis2["blocking_decision"]["decision"],
            "assessments": [
                {"question": a.get("question"), "classification": a.get("classification")}
                for a in analysis2["assessments"]
            ],
            "run_verdicts": {
                rid: {q: {"status": v.get("status"), "value": v.get("value")}
                      for q, v in rvs.items()}
                for rid, rvs in analysis2["run_verdicts"].items()
            },
        },
    }
