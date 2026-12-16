from django.db.models import QuerySet
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
)
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.checkout.models import Invoice, InvoiceTemplate, Order
from apps.checkout.serializers.invoice import (
    InvoiceSerializer,
    InvoiceTemplateSerializer,
    TemplateVariablesResponseSerializer,
)
from apps.checkout.services.invoice_templates import available_variables
from apps.checkout.services.invoices import ensure_invoice, render_pdf
from apps.profile.permissions import (
    ADMIN_ROLES,
    STAFF_ROLES,
    RolesAllowed,
    is_staff_role,
    signed_in_user,
)
from shopdjango.filters import ShopFilterBackend, StableOrderingFilter


class InvoiceTemplateViewSet(viewsets.ModelViewSet[InvoiceTemplate]):
    """Invoice templates. Staff see them, admins manage them."""

    queryset = InvoiceTemplate.objects.select_related("created_by")
    serializer_class = InvoiceTemplateSerializer
    filter_backends = [ShopFilterBackend, SearchFilter, StableOrderingFilter]
    filterset_fields = ["id"]
    search_fields = ["name"]
    ordering_fields = ["id", "name", "created_at", "updated_at", "is_default"]
    ordering = ["name"]
    pagination_class = None

    def get_permissions(self) -> list[BasePermission]:
        return [RolesAllowed(write=ADMIN_ROLES, read=STAFF_ROLES)]

    @extend_schema(
        summary="Get available template variables",
        responses={200: TemplateVariablesResponseSerializer},
    )
    @action(detail=False, methods=["get"])
    def variables(self, request: Request) -> Response:
        return Response({"variables": available_variables()})


class InvoiceViewSet(viewsets.ReadOnlyModelViewSet[Invoice]):
    """Invoices. Customers see their own, staff see all."""

    throttle_scope: str | None = None
    permission_classes = [IsAuthenticated]
    queryset = Invoice.objects.select_related("order").defer("html_content")
    serializer_class = InvoiceSerializer
    filter_backends = [ShopFilterBackend, SearchFilter, StableOrderingFilter]
    filterset_fields = ["id", "order"]
    search_fields = [
        "invoice_number",
        "order__order_number",
        "order__buyer_email",
        "order__ship_city",
    ]
    ordering_fields = [
        "id",
        "invoice_number",
        "created_at",
        "updated_at",
        "order__order_number",
        "order__status",
        "order__total",
        "order__buyer_email",
    ]
    ordering = ["-created_at"]

    def get_queryset(self) -> QuerySet[Invoice]:
        queryset = super().get_queryset()
        if is_staff_role(self.request.user):
            return queryset
        return queryset.filter(order__user_id=signed_in_user(self.request).pk)

    @extend_schema(
        summary="Download invoice PDF by order",
        parameters=[OpenApiParameter("order_id", int, required=True)],
        responses={
            (200, "application/pdf"): OpenApiResponse(
                response=OpenApiTypes.BINARY, description="Invoice PDF file."
            )
        },
    )
    @action(detail=False, methods=["get"], throttle_scope="export")
    def download_by_order(self, request: Request) -> HttpResponse:
        """Download the PDF invoice of a placed order."""
        order_id = serializers.IntegerField(min_value=1).run_validation(
            request.query_params.get("order_id")
        )
        orders = Order.objects.placed().prefetch_related("items")
        if not is_staff_role(request.user):
            orders = orders.filter(user_id=signed_in_user(request).pk)
        invoice = ensure_invoice(get_object_or_404(orders, pk=order_id))
        filename = f"invoice_{invoice.invoice_number}.pdf"
        return HttpResponse(
            render_pdf(invoice),
            content_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
