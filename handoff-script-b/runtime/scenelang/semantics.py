"""场景语义的共享规则（运行时与切片器共用，独立内核在缩减计划上另实现等价简化版）。

约定：``share token <name>`` 省略初值时，其约定初始地点取
**引用该 token 的 wait 语句所属演员** 在最近一次 ``assign`` 中被分配的地点；
若无法按演员对应，则回退到源码中最近一次布置的目标地点。
"""

from __future__ import annotations

from typing import Any

from .ast_nodes import AssignStmt, Scene, ShareTokenStmt, WaitStmt


def wait_actor_by_token(scene: Scene) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for node in scene.all_nodes():
        if isinstance(node, WaitStmt):
            mapping.setdefault(node.token, node.actor)
    return mapping


def assign_value_by_actor(scene: Scene) -> dict[str, Any]:
    """演员 → 最近一次 assign 给它的字面值（按源码顺序）。"""
    values: dict[str, Any] = {}
    for stmt in scene.body:
        if isinstance(stmt, AssignStmt):
            for target in stmt.targets:
                values[target] = stmt.value
    return values


def last_assign_value(scene: Scene) -> Any:
    for stmt in reversed(scene.body):
        if isinstance(stmt, AssignStmt):
            return stmt.value
    return None


def resolve_share_initial(scene: Scene, share: ShareTokenStmt) -> tuple[Any, str]:
    """返回 (初始值, 来源说明)。"""
    if share.initial is not None:
        return share.initial, "explicit_literal"
    waiter = wait_actor_by_token(scene).get(share.name)
    if waiter is not None:
        value = assign_value_by_actor(scene).get(waiter)
        if value is not None:
            return value, f"assign_wait_actor:{waiter}"
    value = last_assign_value(scene)
    if value is not None:
        return value, "assign_last_base_place"
    return None, "unset"
