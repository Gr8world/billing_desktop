from django.contrib import admin
from .models import Company


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ["name", "owner_name", "phone", "city", "is_active", "created_at"]
    list_filter = ["is_active", "city", "state"]
    search_fields = ["name", "owner_name", "gst_number", "phone"]
    readonly_fields = ["created_at", "updated_at"]
