from django.contrib import admin
from .models import Product, Category, ProductImage


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "category",
        "hsn_code",
        "sale_price",
        "gst_percentage",
        "stock_quantity",
        "is_active",
    ]
    list_filter = ["company", "category", "is_active", "gst_percentage"]
    search_fields = ["name", "hsn_code", "sac_code"]
    readonly_fields = ["created_at", "updated_at"]
    inlines = [ProductImageInline]


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "company", "created_at"]
    list_filter = ["company"]
    search_fields = ["name"]
