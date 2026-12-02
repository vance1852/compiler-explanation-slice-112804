"""追溯数据结构与序列化辅助。

重放产生的每一条事件都携带：语法节点 id/坐标、经过的数据引用来源、
共享对象版本变化以及网关观测记录，保证“源文本结构 / 实际路径 / 数据引用”
三条线索可以互相跳转核对。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class TraceEvent:
    seq: int
    kind: str
    node_id: str | None = None
    node_kind: str | None = None
    span: dict[str, Any] | None = None
    text: str | None = None
    actor: str | None = None
    detail: dict[str, Any] = field(default_factory=dict)
    refs: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "seq": self.seq,
            "kind": self.kind,
            "node_id": self.node_id,
            "node_kind": self.node_kind,
            "span": self.span,
            "text": self.text,
            "actor": self.actor,
            "detail": self.detail,
            "refs": self.refs,
        }


def node_ref(node: Any) -> dict[str, Any]:
    return {
        "node_id": node.id,
        "kind": node.kind(),
        "span": node.span.to_dict(),
        "text": getattr(node, "_verbatim", None),
    }


def data_ref(ref: str, kind: str, origin: str, value: Any = None,
             *, extra: dict[str, Any] | None = None) -> dict[str, Any]:
    item: dict[str, Any] = {"ref": ref, "kind": kind, "origin": origin}
    if value is not None:
        item["value"] = value
    if extra:
        item.update(extra)
    return item
