"""The conference moved to May 2027: rename the home page created by 0002."""

from django.db import migrations

OLD, NEW = "PyCon Tajikistan 2026", "PyCon Tajikistan 2027"


def rename(apps, schema_editor, old=OLD, new=NEW):
    page = apps.get_model("wagtailcore", "Page")
    page.objects.filter(title=old).update(title=new)
    page.objects.filter(draft_title=old).update(draft_title=new)


def undo(apps, schema_editor):
    rename(apps, schema_editor, NEW, OLD)


class Migration(migrations.Migration):
    dependencies = [("pages", "0004_organizer")]
    operations = [migrations.RunPython(rename, undo)]
