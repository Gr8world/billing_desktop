from django.contrib import admin
from .models import Invoice, InvoiceItem, InvoicePayment


class InvoiceItemInline(admin.TabularInline):
    model = InvoiceItem
    extra = 1
    readonly_fields = [
        "cgst_amount",
        "sgst_amount",
        "igst_amount",
        "taxable_amount",
        "total_amount",
    ]


class InvoicePaymentInline(admin.TabularInline):
    model = InvoicePayment
    extra = 1


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = [
        "invoice_number",
        "customer",
        "invoice_date",
        "grand_total",
        "payment_status",
        "is_cancelled",
    ]
    list_filter = [
        "company",
        "payment_status",
        "payment_method",
        "is_cancelled",
        "invoice_date",
    ]
    search_fields = ["invoice_number", "customer__name", "customer__phone"]
    readonly_fields = [
        "invoice_number",
        "created_at",
        "updated_at",
        "total_cgst",
        "total_sgst",
        "total_igst",
        "total_gst",
        "amount_in_words",
    ]
    inlines = [InvoiceItemInline, InvoicePaymentInline]


@admin.register(InvoiceItem)
class InvoiceItemAdmin(admin.ModelAdmin):
    list_display = ["invoice", "product_name", "quantity", "rate", "total_amount"]
    list_filter = ["invoice__company"]


@admin.register(InvoicePayment)
class InvoicePaymentAdmin(admin.ModelAdmin):
    list_display = ["invoice", "amount", "payment_method", "payment_date"]
    list_filter = ["payment_method", "payment_date"]
