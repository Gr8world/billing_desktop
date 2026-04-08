from decimal import Decimal

from django.db import models
from django.conf import settings
from companies.models import Company
from customers.models import Customer
from products.models import Product


class Invoice(models.Model):
    PAYMENT_STATUS = [
        ("paid", "Paid"),
        ("unpaid", "Unpaid"),
        ("partial", "Partial"),
        ("cancelled", "Cancelled"),
    ]

    PAYMENT_METHOD = [
        ("cash", "Cash"),
        ("upi", "UPI"),
        ("card", "Card"),
        ("bank_transfer", "Bank Transfer"),
        ("cheque", "Cheque"),
    ]

    INVOICE_TYPE = [
        ("tax_invoice", "Tax Invoice"),
        ("retail_invoice", "Retail Invoice"),
        ("bill_supply", "Bill of Supply"),
    ]

    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="invoices"
    )
    customer = models.ForeignKey(
        Customer, on_delete=models.CASCADE, related_name="invoices"
    )
    invoice_number = models.CharField(max_length=50, unique=True)
    invoice_type = models.CharField(
        max_length=20, choices=INVOICE_TYPE, default="tax_invoice"
    )
    invoice_date = models.DateField()
    invoice_time = models.TimeField(auto_now_add=True)

    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total_cgst = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total_sgst = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total_igst = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total_gst = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    discount_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    grand_total = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    amount_in_words = models.CharField(max_length=500, blank=True)

    payment_status = models.CharField(
        max_length=20, choices=PAYMENT_STATUS, default="unpaid"
    )
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD, blank=True)
    amount_paid = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    amount_due = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    notes = models.TextField(blank=True)
    terms_conditions = models.TextField(blank=True)

    is_cancelled = models.BooleanField(default=False)
    cancelled_reason = models.TextField(blank=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Invoice #{self.invoice_number}"

    def save(self, *args, **kwargs):
        if not self.pk and not self.invoice_number:
            max_attempts = 10
            for attempt in range(max_attempts):
                try:
                    last_invoice = (
                        Invoice.objects.filter(company=self.company).order_by("-id").first()
                    )
                    if last_invoice:
                        try:
                            last_num = int(last_invoice.invoice_number.split("/")[-1])
                            proposed_number = f"{self.company.name[:3].upper()}/{last_num + 1:05d}"
                        except:
                            proposed_number = f"{self.company.name[:3].upper()}/00001"
                    else:
                        proposed_number = f"{self.company.name[:3].upper()}/00001"
                    
                    self.invoice_number = proposed_number
                    super().save(*args, **kwargs)
                    break
                except Exception as e:
                    if "UNIQUE constraint failed: invoices_invoice.invoice_number" in str(e):
                        continue
                    raise
            else:
                raise ValueError("Could not generate unique invoice number after 10 attempts")
        else:
            if not self.grand_total:
                self.grand_total = self.subtotal + self.total_gst - self.discount_amount
            super().save(*args, **kwargs)


class InvoiceItem(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True)
    product_name = models.CharField(max_length=255)
    hsn_code = models.CharField(max_length=20, blank=True)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    unit = models.CharField(max_length=20)
    selling_unit = models.CharField(
        max_length=20,
        blank=True,
        help_text="Unit in which product is being sold (can be different from base unit)"
    )
    quantity_in_base_unit = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        default=0,
        help_text="Quantity converted to base unit for accurate stock deduction"
    )
    rate = models.DecimalField(max_digits=12, decimal_places=2)
    gst_percentage = models.DecimalField(max_digits=5, decimal_places=2)
    cgst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    sgst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    igst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    discount_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    taxable_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.product_name} x {self.quantity} {self.unit}"

    def calculate_amounts(self):
        quantity = Decimal(self.quantity or 0)
        rate = Decimal(self.rate or 0)
        gst_percentage = Decimal(self.gst_percentage or 0)
        discount_percentage = Decimal(self.discount_percentage or 0)

        self.taxable_amount = quantity * rate
        total_gst = self.taxable_amount * (gst_percentage / Decimal("100"))
        self.cgst_amount = total_gst / Decimal("2")
        self.sgst_amount = total_gst / Decimal("2")
        self.igst_amount = total_gst
        self.discount_amount = (
            self.taxable_amount * (discount_percentage / Decimal("100"))
            if discount_percentage > 0
            else Decimal("0")
        )
        self.total_amount = (
            self.taxable_amount
            + self.cgst_amount
            + self.sgst_amount
            - self.discount_amount
        )
        
        # Calculate quantity in base unit for stock deduction
        if self.product and not self.quantity_in_base_unit:
            selling_unit = self.selling_unit or self.unit
            self.quantity_in_base_unit = self.product.convert_to_base_unit(
                self.quantity, 
                selling_unit
            )

    def save(self, *args, **kwargs):
        self.calculate_amounts()
        super().save(*args, **kwargs)


class InvoicePayment(models.Model):
    invoice = models.ForeignKey(
        Invoice, on_delete=models.CASCADE, related_name="payments"
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    payment_method = models.CharField(max_length=20, choices=Invoice.PAYMENT_METHOD)
    payment_date = models.DateField()
    transaction_id = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Payment of {self.amount} for Invoice #{self.invoice.invoice_number}"
