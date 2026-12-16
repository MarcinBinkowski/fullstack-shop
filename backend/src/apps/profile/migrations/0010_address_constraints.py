from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("profile", "0009_single_default_address")]

    operations = [
        migrations.AddConstraint(
            model_name="address",
            constraint=models.UniqueConstraint(
                condition=models.Q(("is_default", True)),
                fields=("profile",),
                name="unique_default_address_per_profile",
            ),
        ),
    ]
