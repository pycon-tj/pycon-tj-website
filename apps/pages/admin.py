from django.contrib import admin

from .models import Organizer
from .photos import PortraitForm


@admin.register(Organizer)
class OrganizerAdmin(admin.ModelAdmin):
    form = PortraitForm
    list_display = ["name", "role", "order", "is_active"]
    list_editable = ["order", "is_active"]
