import logging
from typing import Any

from weasyprint import HTML
from weasyprint.urls import URLFetcher

from apps.checkout.models import Invoice, InvoiceTemplate, Order
from apps.checkout.services.invoice_templates import (
    DEFAULT_TEMPLATE,
    Details,
    InvalidTemplate,
    render_template,
)

logger = logging.getLogger(__name__)

FALLBACK_STYLE = """<style>
body { font-family: sans-serif; }
table { width: 100%; border-collapse: collapse; margin: 20px 0; }
th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
th { background-color: #f2f2f2; }
</style>"""


def build_context(order: Order) -> dict[str, Any]:
    """Copy the order into plain values, with the same keys as the sample context."""
    address = Details(
        order.full_address,
        address=order.ship_address,
        street_address=order.ship_address,
        city=order.ship_city,
        postal_code=order.ship_postal_code,
        country=order.ship_country,
    )
    method = Details(
        order.shipping_method_name,
        name=order.shipping_method_name,
        price=order.shipping_cost,
    )
    coupon = Details(order.coupon_code, code=order.coupon_code)
    return {
        "order": Details(
            order.order_number,
            order_number=order.order_number,
            status=order.get_status_display(),
            created_at=order.placed_at or order.created_at,
            updated_at=order.updated_at,
            currency=order.currency.upper(),
            subtotal=order.subtotal,
            shipping_cost=order.shipping_cost,
            coupon_discount=order.coupon_discount,
            total=order.total,
            shipping_address=address,
            shipping_method=method,
            applied_coupon=coupon if order.coupon_code else None,
        ),
        "order_items": [
            {
                "product": Details(
                    item.product_name, name=item.product_name, sku=item.product_sku
                ),
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "total_price": item.total_price,
            }
            for item in order.items.all()
        ],
        "user": Details(
            order.buyer_name,
            first_name=order.buyer_first_name,
            last_name=order.buyer_last_name,
            email=order.buyer_email,
            phone=order.buyer_phone,
        ),
        "shipping_address": address,
        "shipping_method": method,
    }


def _render_order(order: Order) -> str:
    context = build_context(order)
    template = InvoiceTemplate.objects.filter(is_default=True).first()
    if template is not None:
        try:
            return render_template(template.content, context)
        except InvalidTemplate:
            logger.exception(
                "Invoice template %s failed, using the built-in one", template.pk
            )
    return render_template(DEFAULT_TEMPLATE, context)


def ensure_invoice(order: Order) -> Invoice:
    """Return the invoice of a placed order, creating it at most once."""
    existing = Invoice.objects.filter(order=order).first()
    if existing is not None:
        return existing
    invoice, _ = Invoice.objects.get_or_create(
        order=order,
        defaults={
            "invoice_number": f"INV-{order.order_number}",
            "html_content": _render_order(order),
        },
    )
    return invoice


def render_pdf(invoice: Invoice) -> bytes:
    """Convert an invoice to PDF. Only inline `data:` resources can be loaded."""
    html = invoice.html_content
    if "<style" not in html:
        html = FALLBACK_STYLE + html
    pdf: bytes = HTML(
        string=html, url_fetcher=URLFetcher(allowed_protocols={"data"})
    ).write_pdf()
    return pdf
