from pathlib import Path

from django.db import migrations

TEMPLATE = Path(__file__).resolve().parent.parent / "invoice_templates" / "default.html"


def add_template(apps, schema_editor):
    """Give a shop without a default invoice template a working one."""
    InvoiceTemplate = apps.get_model("checkout", "InvoiceTemplate")
    if InvoiceTemplate.objects.filter(is_default=True).exists():
        return
    InvoiceTemplate.objects.get_or_create(
        name="Standard invoice",
        defaults={"content": TEMPLATE.read_text(encoding="utf-8"), "is_default": True},
    )


def remove_template(apps, schema_editor):
    """Templates without an author cannot exist before this migration."""
    apps.get_model("checkout", "InvoiceTemplate").objects.filter(
        created_by__isnull=True
    ).delete()


class Migration(migrations.Migration):
    dependencies = [("checkout", "0016_shipment_status_trigger")]

    operations = [migrations.RunPython(add_template, remove_template)]
