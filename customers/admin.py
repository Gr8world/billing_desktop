from django.contrib import admin
from .models import Customer, CustomerGroup


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "phone",
        "email",
        "city",
        "gst_number",
        "company",
        "created_at",
    ]
    list_filter = ["company", "city", "state"]
    search_fields = ["name", "phone", "email", "gst_number"]
    readonly_fields = ["created_at", "updated_at"]


@admin.register(CustomerGroup)
class CustomerGroupAdmin(admin.ModelAdmin):
    list_display = ["name", "company", "created_at"]
    list_filter = ["company"]
