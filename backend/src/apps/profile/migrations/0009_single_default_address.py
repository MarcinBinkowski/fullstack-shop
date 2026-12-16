from django.db import migrations

KEEP_NEWEST_DEFAULT = """
UPDATE profile_address AS address SET is_default = false
WHERE address.is_default AND EXISTS (
    SELECT 1 FROM profile_address AS newer
    WHERE newer.profile_id = address.profile_id
      AND newer.is_default
      AND (newer.updated_at, newer.id) > (address.updated_at, address.id)
);
"""


class Migration(migrations.Migration):
    dependencies = [("profile", "0008_profile_hardening")]

    operations = [migrations.RunSQL(KEEP_NEWEST_DEFAULT, migrations.RunSQL.noop)]
