from django.http import StreamingHttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.checkout.serializers.analytics import (
    DashboardStatsSerializer,
    PeriodSerializer,
)
from apps.checkout.services.analytics import dashboard, export_orders
from apps.profile.permissions import IsStaffRole


def _read_period(request: Request) -> str:
    serializer = PeriodSerializer(data=request.query_params)
    serializer.is_valid(raise_exception=True)
    period: str = serializer.validated_data["period"]
    return period


class DashboardAnalyticsView(APIView):
    permission_classes = [IsStaffRole]

    @extend_schema(
        summary="Dashboard analytics",
        parameters=[PeriodSerializer],
        responses={200: DashboardStatsSerializer},
    )
    def get(self, request: Request) -> Response:
        """Sales figures of placed orders, without cancelled ones."""
        return Response(DashboardStatsSerializer(dashboard(_read_period(request))).data)


class OrdersExportCsvView(APIView):
    permission_classes = [IsStaffRole]
    throttle_scope = "export"

    @extend_schema(
        summary="Export orders CSV",
        parameters=[PeriodSerializer],
        responses={
            200: OpenApiResponse(
                response=OpenApiTypes.BINARY, description="CSV file (text/csv)"
            )
        },
    )
    def get(self, request: Request) -> StreamingHttpResponse:
        period = _read_period(request)
        return StreamingHttpResponse(
            export_orders(period),
            content_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="orders_{period}.csv"'
            },
        )
