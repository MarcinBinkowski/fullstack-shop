from typing import Any

from django.core.management.base import BaseCommand, CommandParser

from apps.checkout.models import Payment
from apps.checkout.services.payments import REFUNDING, settle_unlinked_payment
from apps.checkout.services.stripe_gateway import PaymentProviderError, get_gateway


class Command(BaseCommand):
    help = (
        "List payments from the first version of the shop that have no order. "
        "With --apply ID ..., refund or cancel exactly those payments."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--apply", nargs="+", type=int, metavar="ID")

    def handle(self, *args: Any, **options: Any) -> None:
        payments = Payment.objects.filter(
            order__isnull=True, stripe_payment_intent_id__isnull=False
        ).exclude(status__in=[*REFUNDING, Payment.PaymentStatus.CANCELED])
        if options["apply"]:
            payments = payments.filter(pk__in=options["apply"])
        for payment in payments.order_by("pk"):
            intent_id = payment.stripe_payment_intent_id or ""
            try:
                intent = (
                    settle_unlinked_payment(payment)
                    if options["apply"]
                    else get_gateway().retrieve_intent(intent_id)
                )
            except PaymentProviderError as exc:
                self.stderr.write(f"{payment.pk} {intent_id} error: {exc}")
                continue
            self.stdout.write(
                f"{payment.pk} {intent_id} {payment.amount} {intent.status}"
            )
