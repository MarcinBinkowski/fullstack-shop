import re
import threading
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest
from django.contrib.auth.models import User
from rest_framework.test import APIClient

from apps.catalog.models import Product
from apps.checkout.models import Invoice, InvoiceTemplate, Order
from apps.checkout.services.invoice_templates import (
    DEFAULT_TEMPLATE,
    MAX_TEMPLATE_LENGTH,
    InvalidTemplate,
    render_template,
    sample_context,
    validate_template,
)
from apps.checkout.services.invoices import build_context, ensure_invoice, render_pdf
from tests.conftest import Shopper

ATTACKS = [
    "{{ ''.__class__.__mro__[1].__subclasses__() }}",
    "{{ order['__class__'] }}",
    "{{ order|attr('__class__') }}",
    "{{ order.__init__.__globals__ }}",
    "{{ cycler.__init__.__globals__.os.popen('id').read() }}",
    "{{ lipsum.__globals__['os'].environ }}",
    "{{ self._TemplateReference__context }}",
    "{{ config }}",
    "{{ request }}",
    "{{ order.save() }}",
    "{{ order.clear() }}",
    "{{ user.password }}",
    "{% include '/etc/passwd' %}",
    "{% import 'os' as os %}",
    "{% extends 'x' %}",
    "{% macro x() %}{{ x() }}{% endmacro %}{{ x() }}",
    "{% for i in range(999999999) %}x{% endfor %}",
    "{{ 'x' * 999999999 }}",
    "{{ 2 ** 999999999 }}",
    "{{ 'x'|center(999999999) }}",
    "{{ '%999999999d'|format(1) }}",
    "{{ '%s%s'|format('a', 'b') }}",
    "{{ order.created_at.strftime('%999999999d') }}",
    "{{ order.created_at.strftime(order.order_number) }}",
    "{% set a = 'xx' %}{% set a = a ~ a %}",
    "{% set a = 'xx' %}{% set a = a + a %}",
    "{% for a in order_items %}{% for b in order_items %}{% for c in order_items %}"
    "x{% endfor %}{% endfor %}{% endfor %}",
    "{{ order.missing }}",
    "{{ order.total / 0 }}",
    "{{ unclosed",
    "x" * (MAX_TEMPLATE_LENGTH + 1),
    "{{" + "(" * 5000 + "1" + ")" * 5000 + "}}",
]

ALLOWED = [
    DEFAULT_TEMPLATE,
    "<b>{{ order.order_number }}</b>",
    "{% for item in order_items %}{{ loop.index }} {{ item.product.name }}{% endfor %}",
    "{{ '%.2f'|format(order.total) }}",
    "{{ order.created_at.strftime('%d.%m.%Y') }}",
    "{{ user.first_name|upper }} {{ shipping_address.street_address }}",
    "{% if order.coupon_discount > 0 %}{{ order.applied_coupon.code }}{% endif %}",
    "{{ order.subtotal + order.shipping_cost - order.coupon_discount }}",
    "{% set name = user.first_name %}{{ name|default('x') }}",
]


@pytest.mark.parametrize("content", ATTACKS, ids=lambda text: text[:40])
def test_dangerous_template_is_rejected(content: str) -> None:
    with pytest.raises(InvalidTemplate):
        validate_template(content)


@pytest.mark.parametrize("content", ALLOWED, ids=lambda text: text[:40])
def test_normal_template_is_accepted(content: str) -> None:
    validate_template(content)


def test_customer_text_is_escaped() -> None:
    context = sample_context()
    context["user"]["first_name"] = "<script>alert(1)</script>"
    html = render_template("{{ user.first_name }}", context)
    assert html == "&lt;script&gt;alert(1)&lt;/script&gt;"


def test_customer_text_is_not_run_as_template() -> None:
    context = sample_context()
    context["user"]["first_name"] = "{{ 7 * 7 }}"
    assert render_template("{{ user.first_name }}", context) == "{{ 7 * 7 }}"


class TestPdf:
    def test_is_a_pdf(self) -> None:
        html = render_template(DEFAULT_TEMPLATE, sample_context())
        assert render_pdf(Invoice(html_content=html)).startswith(b"%PDF")

    def test_loads_nothing_from_disk_or_network(self, tmp_path: Path) -> None:
        requested: list[str] = []

        class Recorder(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                requested.append(self.path)
                self.send_response(404)
                self.end_headers()

        server = HTTPServer(("127.0.0.1", 0), Recorder)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{server.server_port}"
        secret = tmp_path / "secret.txt"
        secret.write_text("TOP-SECRET")
        html = f"""
            <style>@import url({base}/style.css);
            body {{ background: url({base}/back.png) }}</style>
            <link rel="stylesheet" href="{base}/link.css">
            <img src="{base}/image.png"><img src="file:///etc/passwd">
            <link rel="attachment" href="file://{secret}">
            <object data="file://{secret}"></object>
        """
        try:
            pdf = render_pdf(Invoice(html_content=html))
        finally:
            server.shutdown()
        assert requested == []
        assert b"secret.txt" not in pdf
        assert not re.search(rb"/EmbeddedFile\b", pdf)


@pytest.mark.django_db
class TestInvoicesOfOrders:
    def test_real_order_offers_the_documented_variables(
        self, shopper: Shopper, product: Product, buy: Callable[..., Order]
    ) -> None:
        real, sample = build_context(buy(shopper, product)), sample_context()
        assert real.keys() == sample.keys()
        for name in ("order", "user", "shipping_address", "shipping_method"):
            assert real[name].keys() == sample[name].keys()
        assert real["order_items"][0].keys() == sample["order_items"][0].keys()

    def test_download_creates_invoice_once(
        self, shopper: Shopper, product: Product, buy: Callable[..., Order]
    ) -> None:
        order = buy(shopper, product)
        url = f"/api/checkout/invoices/download_by_order/?order_id={order.pk}"
        for _ in range(2):
            response = shopper.client.get(url)
            assert response.status_code == 200
            assert response["Content-Type"] == "application/pdf"
        assert Invoice.objects.count() == 1

    def test_unpaid_order_has_no_invoice(
        self, shopper: Shopper, product: Product
    ) -> None:
        shopper.add(product)
        shopper.checkout()
        order = Order.objects.get()
        url = f"/api/checkout/invoices/download_by_order/?order_id={order.pk}"
        assert shopper.client.get(url).status_code == 404

    @pytest.mark.parametrize("value", ["", "abc", "-1", "1;DROP"])
    def test_bad_order_id(self, shopper: Shopper, value: str) -> None:
        url = "/api/checkout/invoices/download_by_order/"
        assert shopper.client.get(url, {"order_id": value}).status_code == 400

    def test_broken_stored_template_falls_back(
        self, shopper: Shopper, product: Product, buy: Callable[..., Order]
    ) -> None:
        InvoiceTemplate.objects.update(content="{{ cycler.__init__ }}")
        invoice = ensure_invoice(buy(shopper, product))
        assert "<h1>Invoice</h1>" in invoice.html_content

    def test_api_rejects_dangerous_template_and_switches_default(
        self, admin: User, client_for: Callable[[User | None], APIClient]
    ) -> None:
        client = client_for(admin)
        url = "/api/checkout/invoice-templates/"
        bad = client.post(
            url, {"name": "Bad", "content": "{{ ''.__class__ }}"}, format="json"
        )
        assert bad.status_code == 400
        good = client.post(
            url,
            {"name": "New", "content": "{{ order.total }}", "is_default": True},
            format="json",
        )
        assert good.status_code == 201
        assert InvoiceTemplate.objects.get(is_default=True).name == "New"
