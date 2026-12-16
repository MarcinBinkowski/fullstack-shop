"""Renders invoice templates written by admins.

Templates are untrusted input. They run in Jinja's sandbox, may only use the syntax
listed here, and only ever see plain values, never model instances.
"""

import re
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from jinja2 import ChainableUndefined, StrictUndefined, TemplateError, nodes
from jinja2.exceptions import SecurityError
from jinja2.sandbox import ImmutableSandboxedEnvironment

MAX_TEMPLATE_LENGTH = 100_000
MAX_LOOP_DEPTH = 2
DEFAULT_TEMPLATE = (
    Path(__file__).resolve().parent.parent / "invoice_templates" / "default.html"
).read_text(encoding="utf-8")

ALLOWED_FILTERS = frozenset(
    {
        "capitalize",
        "count",
        "d",
        "default",
        "e",
        "escape",
        "float",
        "format",
        "int",
        "length",
        "lower",
        "round",
        "title",
        "trim",
        "upper",
    }
)
ALLOWED_NODES = (
    nodes.Template,
    nodes.Output,
    nodes.TemplateData,
    nodes.Name,
    nodes.Getattr,
    nodes.Getitem,
    nodes.Const,
    nodes.For,
    nodes.If,
    nodes.CondExpr,
    nodes.Assign,
    nodes.Compare,
    nodes.Operand,
    nodes.And,
    nodes.Or,
    nodes.Not,
    nodes.Test,
    nodes.Add,
    nodes.Sub,
    nodes.Mul,
    nodes.Div,
    nodes.Neg,
    nodes.Pos,
    nodes.Filter,
    nodes.Call,
)
ONE_NUMBER_FORMAT = re.compile(r"[^%]*%[+0]?\d{0,2}(\.\d)?[dfs][^%]*")
DATE_FORMAT = re.compile(r"(?:[^%]|%-?[A-Za-z%])*")


class InvalidTemplate(Exception):
    """The template uses something that is not allowed, or fails to render."""


class Details(dict[str, Any]):
    """Values that print as `label` when a template uses the whole object."""

    def __init__(self, label: str, **values: Any) -> None:
        super().__init__(values)
        self.label = label

    def __str__(self) -> str:
        return self.label


class _InvoiceEnvironment(ImmutableSandboxedEnvironment):
    """Limits `+` and `*` to numbers, so text cannot be multiplied in size."""

    intercepted_binops = frozenset({"+", "*"})

    def call_binop(self, context: Any, operator: str, left: Any, right: Any) -> Any:
        if not all(isinstance(value, int | float | Decimal) for value in (left, right)):
            raise SecurityError(f"'{operator}' can only be used with numbers")
        return super().call_binop(context, operator, left, right)


_strict = _InvoiceEnvironment(autoescape=True, undefined=StrictUndefined)
_lenient = _InvoiceEnvironment(autoescape=True, undefined=ChainableUndefined)


def sample_context() -> dict[str, Any]:
    """Example values. Also the single definition of what templates can use."""
    coupon = Details("WELCOME5", code="WELCOME5")
    address = Details(
        "1 Main Street, Springfield, 12345, Poland",
        address="1 Main Street",
        street_address="1 Main Street",
        city="Springfield",
        postal_code="12345",
        country="Poland",
    )
    method = Details("Standard", name="Standard", price=Decimal("5.00"))
    placed_at = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
    return {
        "order": Details(
            "ORD-EXAMPLE",
            order_number="ORD-EXAMPLE",
            status="Confirmed",
            created_at=placed_at,
            updated_at=placed_at,
            currency="USD",
            subtotal=Decimal("20.00"),
            shipping_cost=Decimal("5.00"),
            coupon_discount=Decimal("5.00"),
            total=Decimal("20.00"),
            shipping_address=address,
            shipping_method=method,
            applied_coupon=coupon,
        ),
        "order_items": [
            {
                "product": Details(
                    "Example product", name="Example product", sku="SKU-1"
                ),
                "quantity": 2,
                "unit_price": Decimal("10.00"),
                "total_price": Decimal("20.00"),
            }
        ],
        "user": Details(
            "Alex Example",
            first_name="Alex",
            last_name="Example",
            email="alex@example.com",
            phone="+48123456789",
        ),
        "shipping_address": address,
        "shipping_method": method,
    }


def available_variables() -> dict[str, list[str]]:
    sample = sample_context()
    item = sample["order_items"][0]
    groups = {**sample, "order_items": item, "product": item["product"]}
    return {name: list(values) for name, values in groups.items()}


def _check_call(node: nodes.Call) -> None:
    is_strftime = (
        isinstance(node.node, nodes.Getattr)
        and node.node.attr == "strftime"
        and len(node.args) == 1
        and not (node.kwargs or node.dyn_args or node.dyn_kwargs)
    )
    pattern = node.args[0] if is_strftime else None
    if not (
        isinstance(pattern, nodes.Const)
        and isinstance(pattern.value, str)
        and DATE_FORMAT.fullmatch(pattern.value)
    ):
        raise InvalidTemplate("Only strftime with a simple format can be called.")


def _check_filter(node: nodes.Filter) -> None:
    if node.name not in ALLOWED_FILTERS:
        raise InvalidTemplate(f"Filter '{node.name}' is not allowed.")
    if node.name == "format" and not (
        isinstance(node.node, nodes.Const)
        and isinstance(node.node.value, str)
        and ONE_NUMBER_FORMAT.fullmatch(node.node.value)
    ):
        raise InvalidTemplate("The format filter takes one value, such as '%.2f'.")


def _check_node(node: nodes.Node, loop_depth: int = 0) -> None:
    if not isinstance(node, ALLOWED_NODES + (nodes.Keyword,)):
        raise InvalidTemplate(f"'{type(node).__name__}' is not allowed in templates.")
    if isinstance(node, nodes.Getattr) and node.attr.startswith("_"):
        raise InvalidTemplate(f"'{node.attr}' is not allowed in templates.")
    if isinstance(node, nodes.Call):
        _check_call(node)
    if isinstance(node, nodes.Filter):
        _check_filter(node)
    if isinstance(node, nodes.For):
        loop_depth += 1
        if node.recursive or loop_depth > MAX_LOOP_DEPTH:
            raise InvalidTemplate(f"Loops can be nested {MAX_LOOP_DEPTH} deep at most.")
    for child in node.iter_child_nodes():
        _check_node(child, loop_depth)


def _render(
    environment: _InvoiceEnvironment, content: str, context: dict[str, Any]
) -> str:
    if len(content) > MAX_TEMPLATE_LENGTH:
        raise InvalidTemplate("The template is too long.")
    try:
        _check_node(environment.parse(content))
        return environment.from_string(content).render(context)
    except (TemplateError, ArithmeticError, LookupError, TypeError, ValueError) as exc:
        raise InvalidTemplate(str(exc)) from exc
    except RecursionError as exc:
        raise InvalidTemplate("The template is nested too deeply.") from exc


def validate_template(content: str) -> None:
    """Render with example data and fail on anything unknown or forbidden."""
    _render(_strict, content, sample_context())


def render_template(content: str, context: dict[str, Any]) -> str:
    """Render with real data. Missing values become empty text."""
    return _render(_lenient, content, context)
