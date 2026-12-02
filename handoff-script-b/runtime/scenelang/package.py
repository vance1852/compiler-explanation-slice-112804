"""交换包读取与登记模型约束校验。

交换包目录结构（与 ``bundle.py`` 的交接约定一致）::

    <folder>/
      manifest.json      # source.txt / scenario.json 的 sha256
      source.txt         # 场地方提交的场景源码（字节原样）
      scenario.json      # 合成场景、设备回执、模型、对照与 prior 材料

本模块是 ``bundle.read_package`` 的场景语言侧实现：同样强制字节指纹，
并额外把 ``models`` 中的前置约束编译为可在重放时执行的校验项。
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .ast_nodes import RefExpr, Scene
from .parser import parse_scene


PACKAGE_FILES = ("source.txt", "scenario.json")


class PackageError(ValueError):
    """交换包无法按交接约定读取或校验。"""


@dataclass
class RunRecord:
    id: str
    inputs: dict[str, dict[str, Any]] = field(default_factory=dict)
    times: list[list[Any]] = field(default_factory=list)
    meetup: str | None = None
    time_order: str | None = None
    ops: list[str] | None = None
    raw: dict[str, Any] = field(default_factory=dict)

    def event(self, op: str) -> tuple[int, int] | None:
        """返回某动作在 times 中的 ``(序号, 时间戳)``，不存在则 None。"""
        for idx, entry in enumerate(self.times):
            if entry and entry[0] == op:
                return idx, int(entry[1])
        return None


@dataclass
class ModelSpec:
    id: str
    valid_vars: list[str]
    max_delay: int | None
    checks: list[dict[str, Any]]
    raw: dict[str, Any]

    def type_for(self, dotted: str) -> str | None:
        for check in self.checks:
            if check.get("var") == dotted:
                return check.get("type")
        leaf = dotted.split(".")[-1]
        for check in self.checks:
            if check.get("var", "").split(".")[-1] == leaf:
                return check.get("type")
        return None


@dataclass
class Package:
    folder: Path
    source_bytes: bytes
    source_text: str
    scenario: dict[str, Any]
    manifest: dict[str, Any]
    scene: Scene
    runs: dict[str, RunRecord]
    model: ModelSpec | None
    comparison: dict[str, Any]
    prior: list[dict[str, Any]]

    @property
    def source_sha256(self) -> str:
        return hashlib.sha256(self.source_bytes).hexdigest()

    @property
    def scenario_sha256(self) -> str:
        return hashlib.sha256((self.folder / "scenario.json").read_bytes()).hexdigest()

    def run(self, run_id: str) -> RunRecord:
        if run_id not in self.runs:
            raise PackageError(f"场景记录中不存在 run {run_id!r}；可用：{sorted(self.runs)}")
        return self.runs[run_id]

    def evidence_runs(self) -> list[RunRecord]:
        """本次移交需要保留的现场记录：对照双方、prior 引用方、顺序未知方。"""
        wanted: list[str] = []
        comp = self.comparison or {}
        for key in ("old", "candidate"):
            if comp.get(key):
                wanted.append(comp[key])
        for item in self.prior or []:
            if item.get("run"):
                wanted.append(item["run"])
        for run in self.runs.values():
            if run.time_order == "unknown":
                wanted.append(run.id)
        result: list[RunRecord] = []
        seen: set[str] = set()
        for rid in wanted:
            if rid in self.runs and rid not in seen:
                seen.add(rid)
                result.append(self.runs[rid])
        # 兜底：没有任何引用信息时保留全部记录
        if not result:
            result = list(self.runs.values())
        return result


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_package(folder: str | Path, *, parse: bool = True) -> Package:
    root = Path(folder)
    manifest_path = root / "manifest.json"
    if not manifest_path.is_file():
        raise PackageError(f"缺少交接清单 {manifest_path}")
    try:
        manifest = json.loads(manifest_path.read_bytes())
    except json.JSONDecodeError as exc:
        raise PackageError(f"manifest.json 不是合法 JSON：{exc}") from exc
    hashes = manifest.get("sha256", {})
    contents: dict[str, bytes] = {}
    for name in PACKAGE_FILES:
        path = root / name
        if not path.is_file():
            raise PackageError(f"交换包缺少 {name}")
        data = path.read_bytes()
        expected = hashes.get(name)
        if expected is None:
            raise PackageError(f"manifest.json 未登记 {name} 的指纹")
        actual = sha256_bytes(data)
        if actual != expected:
            raise PackageError(f"交换包字节不一致 {name}")
        contents[name] = data
    try:
        scenario = json.loads(contents["scenario.json"].decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PackageError(f"scenario.json 无法解析：{exc}") from exc
    source_text = contents["source.txt"].decode("utf-8")
    scene = parse_scene(source_text, source_name="source.txt") if parse else None

    runs: dict[str, RunRecord] = {}
    actor_keys = ("lead", "group", "staff", "visitor")
    for raw_run in scenario.get("runs", []):
        rid = raw_run.get("id")
        if not rid:
            raise PackageError("runs 中存在没有 id 的记录")
        inputs = {
            actor: dict(raw_run[actor])
            for actor in actor_keys
            if isinstance(raw_run.get(actor), dict)
        }
        runs[rid] = RunRecord(
            id=rid,
            inputs=inputs,
            times=[list(e) for e in raw_run.get("times", [])],
            meetup=raw_run.get("meetup"),
            time_order=raw_run.get("time_order"),
            ops=raw_run.get("ops"),
            raw=raw_run,
        )

    model_raw = scenario.get("models")
    model = None
    if model_raw:
        model = ModelSpec(
            id=model_raw.get("id", "model"),
            valid_vars=list(model_raw.get("valid_vars", [])),
            max_delay=model_raw.get("max_delay"),
            checks=list(model_raw.get("checks", [])),
            raw=model_raw,
        )

    return Package(
        folder=root,
        source_bytes=contents["source.txt"],
        source_text=source_text,
        scenario=scenario,
        manifest=manifest,
        scene=scene,
        runs=runs,
        model=model,
        comparison=scenario.get("comparison", {}) or {},
        prior=list(scenario.get("prior", []) or []),
    )


# ---- 模型前置约束 -------------------------------------------------------

_TYPE_CHECKS = {
    "bool": lambda v: isinstance(v, bool),
    "int": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "float": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "str": lambda v: isinstance(v, str),
}


def referenced_vars(scene: Scene) -> list[str]:
    """收集场景中以 ``演员.字段`` 形式引用的全部输入变量（去重保序）。"""
    found: list[str] = []
    for node in scene.all_nodes():
        if isinstance(node, RefExpr):
            if len(node.parts) >= 2:
                if node.dotted not in found:
                    found.append(node.dotted)
    return found


def validate_run_constraints(pkg: Package, run: RunRecord) -> list[dict[str, Any]]:
    """按登记模型校验一条运行记录；返回约束检查结果列表（空列表表示通过）。"""
    findings: list[dict[str, Any]] = []
    model = pkg.model
    if model is None:
        return findings

    for dotted in referenced_vars(pkg.scene):
        actor, field = dotted.split(".", 1)
        actor_fields = run.inputs.get(actor, {})
        if field not in actor_fields:
            findings.append({
                "constraint": "required_input",
                "var": dotted,
                "status": "missing",
                "detail": f"运行 {run.id} 缺少模型登记的输入 {dotted}",
            })
            continue
        value = actor_fields[field]
        allowed = dotted in [c.get("var") for c in model.checks] or field in model.valid_vars
        if not allowed:
            findings.append({
                "constraint": "valid_vars",
                "var": dotted,
                "status": "violation",
                "detail": f"{dotted} 不在模型 {model.id} 允许的输入字段 {model.valid_vars} / checks 中",
            })
        type_name = model.type_for(dotted)
        if type_name and type_name in _TYPE_CHECKS and not _TYPE_CHECKS[type_name](value):
            findings.append({
                "constraint": "type",
                "var": dotted,
                "expected": type_name,
                "actual": type(value).__name__,
                "value": value,
                "status": "violation",
                "detail": f"{dotted} 应为 {type_name}，实际 {value!r}",
            })
        if model.max_delay is not None and field.endswith("delay"):
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                if value > model.max_delay:
                    findings.append({
                        "constraint": "max_delay",
                        "var": dotted,
                        "bound": model.max_delay,
                        "value": value,
                        "status": "violation",
                        "detail": f"{dotted}={value} 超过到达延时上限 {model.max_delay}",
                    })
    return findings


def json_pointer(path: str) -> str:
    """把 ``runs/0/times/0/1`` 风格路径转成 JSON Pointer。"""
    parts = [p.replace("~", "~0").replace("/", "~1") for p in path.split("/")]
    return "/" + "/".join(parts)
