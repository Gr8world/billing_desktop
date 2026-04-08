from django.db import models
from django.core.exceptions import ValidationError
from decimal import Decimal
from companies.models import Company


class Category(models.Model):
    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="product_categories"
    )
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name


class Product(models.Model):
    UNIT_CHOICES = [
        ("pcs", "Pieces"),
        ("kg", "Kilogram"),
        ("g", "Gram"),
        ("l", "Litre"),
        ("ml", "Millilitre"),
        ("m", "Meter"),
        ("ft", "Feet"),
        ("box", "Box"),
        ("dozen", "Dozen"),
        ("unit", "Unit"),
        ("tablet", "Tablet"),
        ("capsule", "Capsule"),
        ("strip", "Strip"),
        ("bottle", "Bottle"),
        ("syrup", "Syrup"),
        ("vial", "Vial"),
        ("ampoule", "Ampoule"),
    ]

    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="products"
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products",
    )
    name = models.CharField(max_length=255)
    hsn_code = models.CharField(max_length=20, blank=True)
    sac_code = models.CharField(max_length=20, blank=True)
    unit = models.CharField(max_length=20, choices=UNIT_CHOICES, default="pcs")
    
    # Base unit tracking - stock is kept in this base unit
    base_unit = models.CharField(
        max_length=20, 
        choices=UNIT_CHOICES, 
        default="pcs",
        help_text="Unit in which stock quantity is stored (e.g., 'g' for grams, 'ml' for ml)"
    )
    
    purchase_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    sale_price = models.DecimalField(max_digits=12, decimal_places=2)
    gst_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=18)
    stock_quantity = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    min_stock_level = models.DecimalField(max_digits=12, decimal_places=2, default=10)
    description = models.TextField(blank=True)
    composition = models.CharField(max_length=255, blank=True)
    batch_no = models.CharField(max_length=100, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    
    # JSON field for unit conversions: {"100g": 100, "500g": 500, "1kg": 1000}
    unit_conversions = models.JSONField(
        default=dict,
        blank=True,
        help_text="Unit conversions for quick selection. E.g., {'100g': 100, '500g': 500, '1kg': 1000}"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} ({self.company.name})"

    @property
    def cgst(self):
        return float(self.sale_price) * (float(self.gst_percentage) / 200)

    @property
    def sgst(self):
        return float(self.sale_price) * (float(self.gst_percentage) / 200)

    @property
    def total_gst(self):
        return float(self.sale_price) * (float(self.gst_percentage) / 100)

    @property
    def is_low_stock(self):
        return self.stock_quantity <= self.min_stock_level

    def is_expired(self):
        from datetime import date
        return self.expiry_date and self.expiry_date < date.today()

    def can_sell_qty(self, qty, unit=None):
        """Check if product has enough stock in given unit"""
        try:
            qty_in_base = self.convert_to_base_unit(qty, unit or self.unit)
            return self.stock_quantity >= Decimal(str(qty_in_base))
        except:
            return False

    def convert_to_base_unit(self, quantity, from_unit):
        """Convert quantity from given unit to base unit"""
        quantity = Decimal(str(quantity))
        
        # If already in base unit, return as is
        if from_unit == self.base_unit:
            return quantity
        
        # Check if conversion exists in unit_conversions
        if self.unit_conversions:
            for key, base_qty in self.unit_conversions.items():
                # Parse "100g" or "1kg" format
                unit_part = ''.join([c for c in key if c.isalpha()])
                qty_part = Decimal(''.join([c for c in key if c.isdigit() or c == '.']))
                
                if unit_part == from_unit and qty_part > 0:
                    # quantity in from_unit = base_qty in base_unit
                    return (quantity * Decimal(str(base_qty))) / qty_part
        
        # Default fallback: assume 1:1 conversion
        return quantity

    def deduct_stock(self, quantity, unit=None):
        """Deduct stock in given unit, converting to base unit"""
        qty_in_base = self.convert_to_base_unit(quantity, unit or self.unit)
        if self.stock_quantity >= Decimal(str(qty_in_base)):
            self.stock_quantity -= Decimal(str(qty_in_base))
            self.save(update_fields=["stock_quantity"])
            return True
        return False


class ProductImage(models.Model):
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="images"
    )
    image = models.ImageField(upload_to="product_images/")
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Image for {self.product.name}"
