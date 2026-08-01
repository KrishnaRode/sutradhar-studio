"""A tiny, safe expression evaluator for Rule nodes.

Supports comparisons and boolean logic over a flat variable namespace, e.g.
``amount > 50000``, ``confidence < 0.75``, ``status == 'approved'``,
``retry_count < 3 and valid``. Anything outside the allowlist raises — the engine then
treats the rule as unresolved rather than executing arbitrary code.
"""

from __future__ import annotations

import ast
import operator
from typing import Any

_BIN = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
}
_CMP = {
    ast.Gt: operator.gt,
    ast.Lt: operator.lt,
    ast.GtE: operator.ge,
    ast.LtE: operator.le,
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
}


class UnresolvedExpression(Exception):
    """Raised when an expression references a variable that isn't available."""


def evaluate(expression: str, namespace: dict[str, Any]) -> bool:
    if not expression or not expression.strip():
        raise UnresolvedExpression("empty expression")
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise UnresolvedExpression(f"cannot parse: {exc}") from exc
    return bool(_eval(tree.body, namespace))


def _eval(node: ast.AST, ns: dict[str, Any]) -> Any:
    if isinstance(node, ast.BoolOp):
        vals = [_eval(v, ns) for v in node.values]
        return all(vals) if isinstance(node.op, ast.And) else any(vals)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        return not _eval(node.operand, ns)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_eval(node.operand, ns)
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN:
        return _BIN[type(node.op)](_eval(node.left, ns), _eval(node.right, ns))
    if isinstance(node, ast.Compare):
        left = _eval(node.left, ns)
        for op, comparator in zip(node.ops, node.comparators, strict=False):
            if type(op) not in _CMP:
                raise UnresolvedExpression(f"unsupported comparison: {ast.dump(op)}")
            right = _eval(comparator, ns)
            if not _CMP[type(op)](left, right):
                return False
            left = right
        return True
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        if node.id in ns:
            return ns[node.id]
        if node.id.lower() in ("true", "yes"):
            return True
        if node.id.lower() in ("false", "no"):
            return False
        raise UnresolvedExpression(f"unknown variable '{node.id}'")
    raise UnresolvedExpression(f"unsupported expression node: {type(node).__name__}")
