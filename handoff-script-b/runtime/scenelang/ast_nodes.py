"""场景语言的 AST 定义。

所有节点都带有 :class:`Span`，记录其在源文本中的字符偏移与行列坐标，
缩减程序因此可以逐字保留原语句，并把每条执行事件回溯到源码位置。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Span:
    """源文本区间（字符偏移，行/列为 1 基）。"""

    start: int
    end: int
    line: int
    col: int
    end_line: int
    end_col: int

    def location(self) -> str:
        if self.line == self.end_line:
            return f"{self.line}:{self.col}"
        return f"{self.line}:{self.col}-{self.end_line}:{self.end_col}"

    def to_dict(self) -> dict[str, Any]:
        return {
            "start": self.start,
            "end": self.end,
            "line": self.line,
            "col": self.col,
            "end_line": self.end_line,
            "end_col": self.end_col,
            "location": self.location(),
        }


@dataclass
class Node:
    """语法节点基类。"""

    id: str
    span: Span

    def kind(self) -> str:  # pragma: no cover - 由子类覆盖
        return type(self).__name__


@dataclass
class LiteralExpr(Node):
    value: Any = None
    raw: str = ""

    def kind(self) -> str:
        return "literal"


@dataclass
class RefExpr(Node):
    """数据引用，如 ``lead.crosses``、``meetup``。"""

    parts: tuple[str, ...] = ()

    @property
    def dotted(self) -> str:
        return ".".join(self.parts)

    def kind(self) -> str:
        return "ref"


@dataclass
class UnaryExpr(Node):
    op: str = "not"
    operand: Node | None = None

    def kind(self) -> str:
        return "unary"


@dataclass
class BinaryExpr(Node):
    op: str = "=="
    left: Node | None = None
    right: Node | None = None

    def kind(self) -> str:
        return "binary"


# ---- 语句 -------------------------------------------------------------


@dataclass
class AssignStmt(Node):
    """``assign lead, group to west``：给演员赋位置/值。"""

    targets: list[str] = field(default_factory=list)
    value: Any = None
    value_raw: str = ""

    def kind(self) -> str:
        return "assign"


@dataclass
class ShareTokenStmt(Node):
    """``share token meetup``：声明跨演员共享的可变引用对象。"""

    name: str = ""
    initial: Any = None
    initial_raw: str | None = None

    def kind(self) -> str:
        return "share_token"


@dataclass
class MoveStmt(Node):
    """``move meetup east``：改写共享对象（赋值给同一引用）。"""

    token: str = ""
    value: Any = None
    value_raw: str = ""

    def kind(self) -> str:
        return "move"


@dataclass
class WaitStmt(Node):
    """``wait group at meetup``：演员在某个（共享）地点等待。"""

    actor: str = ""
    token: str = ""

    def kind(self) -> str:
        return "wait"


@dataclass
class CheckStmt(Node):
    """``check transfer within 6``：登记的计时约束（语义为 metric <= bound）。"""

    metric: str = ""
    bound: float = 0.0
    op: str = "le"  # 规范化比较符：le/lt/ge/gt/eq

    def kind(self) -> str:
        return "check"


@dataclass
class SwitchStmt(Node):
    """``switch light lobby``：对场馆设备的普通动作（非共享集结对象）。"""

    object_name: str = ""
    value: Any = None
    value_raw: str = ""

    def kind(self) -> str:
        return "switch"


@dataclass
class PlayStmt(Node):
    """``play announcement hall``：对场馆媒体的普通动作。"""

    object_name: str = ""
    value: Any = None
    value_raw: str = ""

    def kind(self) -> str:
        return "play"


@dataclass
class IfStmt(Node):
    """``if lead.crosses then move meetup east``：带条件的动作。"""

    condition: Node | None = None
    then_stmt: Node | None = None
    else_stmt: Node | None = None

    def kind(self) -> str:
        return "if"


@dataclass
class ProbeDecl(Node):
    """顶层观测声明：``probe transfer, wait_time``。

    这是场景语言允许访问场馆模拟器的观测通道清单；运行时网关只放行
    这里列明的探针以及交换包中登记的记录通道。
    """

    names: list[str] = field(default_factory=list)

    def kind(self) -> str:
        return "probe_decl"


@dataclass
class Scene(Node):
    """``scene trial { ... }`` 整个场景。"""

    name: str = ""
    body: list[Node] = field(default_factory=list)
    probes: list[ProbeDecl] = field(default_factory=list)
    source_text: str = ""
    source_name: str = "source.txt"

    def kind(self) -> str:
        return "scene"

    def all_nodes(self) -> list[Node]:
        """深度优先返回全部语法节点（含嵌套）。"""
        result: list[Node] = []

        def walk(node: Node | None) -> None:
            if node is None:
                return
            result.append(node)
            for child in _children(node):
                walk(child)

        walk(self)
        return result


def _children(node: Node) -> list[Node]:
    if isinstance(node, Scene):
        return [*node.body, *node.probes]
    if isinstance(node, IfStmt):
        return [c for c in (node.condition, node.then_stmt, node.else_stmt) if c is not None]
    if isinstance(node, UnaryExpr):
        return [node.operand] if node.operand is not None else []
    if isinstance(node, BinaryExpr):
        return [c for c in (node.left, node.right) if c is not None]
    return []


def node_to_dict(node: Node) -> dict[str, Any]:
    """把 AST 节点序列化为可进证据包的字典。"""
    base: dict[str, Any] = {
        "id": node.id,
        "kind": node.kind(),
        "span": node.span.to_dict(),
        "text": getattr(node, "_verbatim", None),
    }
    if isinstance(node, Scene):
        base.update({"name": node.name, "source_name": node.source_name})
    elif isinstance(node, AssignStmt):
        base.update({"targets": node.targets, "value": node.value, "value_raw": node.value_raw})
    elif isinstance(node, ShareTokenStmt):
        base.update({"name": node.name, "initial": node.initial, "initial_raw": node.initial_raw})
    elif isinstance(node, MoveStmt):
        base.update({"token": node.token, "value": node.value, "value_raw": node.value_raw})
    elif isinstance(node, WaitStmt):
        base.update({"actor": node.actor, "token": node.token})
    elif isinstance(node, CheckStmt):
        base.update({"metric": node.metric, "bound": node.bound, "op": node.op})
    elif isinstance(node, SwitchStmt):
        base.update({"object": node.object_name, "value": node.value, "value_raw": node.value_raw})
    elif isinstance(node, PlayStmt):
        base.update({"object": node.object_name, "value": node.value, "value_raw": node.value_raw})
    elif isinstance(node, IfStmt):
        base.update({
            "condition": node_to_dict(node.condition) if node.condition else None,
            "then": node_to_dict(node.then_stmt) if node.then_stmt else None,
            "else": node_to_dict(node.else_stmt) if node.else_stmt else None,
        })
    elif isinstance(node, ProbeDecl):
        base.update({"names": node.names})
    elif isinstance(node, RefExpr):
        base.update({"ref": node.dotted})
    elif isinstance(node, LiteralExpr):
        base.update({"value": node.value, "raw": node.raw})
    elif isinstance(node, (UnaryExpr, BinaryExpr)):
        base.update({
            "op": node.op,
            "operand": node_to_dict(node.operand) if isinstance(node, UnaryExpr) and node.operand else None,
            "left": node_to_dict(node.left) if isinstance(node, BinaryExpr) and node.left else None,
            "right": node_to_dict(node.right) if isinstance(node, BinaryExpr) and node.right else None,
        })
    return base
