import re
from decimal import Decimal, InvalidOperation

from django import forms
from billing_desktop.validators import (
    normalize_multiline_text,
    normalize_text,
    normalize_upper,
    validate_hsn_code,
    validate_sac_code,
)
from .models import Category, Product


class ProductForm(forms.ModelForm):
    unit_conversions_text = forms.CharField(
        required=False,
        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Optional: Define unit conversions for flexible units.\nExample:\n100g=100\n500g=500\n1kg=1000\n(Format: display_label=base_unit_qty)",
            }
        ),
        label="Unit Conversions (Optional)",
        help_text="Define quick-selling units. E.g., '100g=100', '500g=500', '1kg=1000'",
    )

    def __init__(self, *args, company=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.company = company
        self.fields["category"].queryset = (
            Category.objects.filter(company=company).order_by("name")
            if company
            else Category.objects.none()
        )

        # Populate the conversions text from JSON data if editing
        if self.instance.pk and self.instance.unit_conversions:
            conversions_text = "\n".join(
                f"{key}={value}"
                for key, value in self.instance.unit_conversions.items()
            )
            self.fields["unit_conversions_text"].initial = conversions_text

    class Meta:
        model = Product
        fields = [
            "name",
            "category",
            "hsn_code",
            "sac_code",
            "unit",
            "base_unit",
            "purchase_price",
            "sale_price",
            "gst_percentage",
            "stock_quantity",
            "min_stock_level",
            "description",
            "composition",
            "batch_no",
            "expiry_date",
            "is_active",
        ]
        widgets = {
            "name": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Product Name"}
            ),
            "category": forms.Select(attrs={"class": "form-select"}),
            "hsn_code": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "HSN Code"}
            ),
            "sac_code": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "SAC Code"}
            ),
            "unit": forms.Select(
                attrs={"class": "form-select"}, choices=Product.UNIT_CHOICES
            ),
            "base_unit": forms.Select(
                attrs={"class": "form-select"}, choices=Product.UNIT_CHOICES
            ),
            "purchase_price": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01"}
            ),
            "sale_price": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01"}
            ),
            "gst_percentage": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01"}
            ),
            "stock_quantity": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01"}
            ),
            "min_stock_level": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01"}
            ),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "composition": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "e.g., Paracetamol 500mg",
                }
            ),
            "batch_no": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Batch Number"}
            ),
            "expiry_date": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def clean_name(self):
        name = normalize_text(self.cleaned_data["name"])
        if (
            self.company
            and Product.objects.filter(company=self.company, name__iexact=name)
            .exclude(pk=self.instance.pk)
            .exists()
        ):
            raise forms.ValidationError(
                "A product with this name already exists in the selected company."
            )
        return name

    def clean_category(self):
        category = self.cleaned_data.get("category")
        if category and self.company and category.company_id != self.company.id:
            raise forms.ValidationError(
                "Select a valid category for the active company."
            )
        return category

    def clean_hsn_code(self):
        return validate_hsn_code(self.cleaned_data.get("hsn_code", ""))

    def clean_sac_code(self):
        return validate_sac_code(self.cleaned_data.get("sac_code", ""))

    def clean_purchase_price(self):
        value = self.cleaned_data["purchase_price"]
        if value < 0:
            raise forms.ValidationError("Purchase price cannot be negative.")
        return value

    def clean_sale_price(self):
        value = self.cleaned_data["sale_price"]
        if value < 0:
            raise forms.ValidationError("Sale price cannot be negative.")
        if value == 0:
            raise forms.ValidationError("Sale price must be greater than zero.")
        return value

    def clean_gst_percentage(self):
        value = self.cleaned_data["gst_percentage"]
        if value < 0 or value > 100:
            raise forms.ValidationError("GST percentage must be between 0 and 100.")
        return value

    def clean_stock_quantity(self):
        value = self.cleaned_data["stock_quantity"]
        if value < 0:
            raise forms.ValidationError("Stock quantity cannot be negative.")
        return value

    def clean_min_stock_level(self):
        value = self.cleaned_data["min_stock_level"]
        if value < 0:
            raise forms.ValidationError("Minimum stock level cannot be negative.")
        return value

    def clean_description(self):
        return normalize_multiline_text(self.cleaned_data.get("description", ""))

    def clean_composition(self):
        return normalize_text(self.cleaned_data.get("composition", ""))

    def clean_batch_no(self):
        return normalize_upper(self.cleaned_data.get("batch_no", ""))

    def clean_expiry_date(self):
        expiry = self.cleaned_data.get("expiry_date")
        from datetime import date

        if expiry and expiry < date.today():
            raise forms.ValidationError("Expiry date cannot be in the past.")
        return expiry

    def clean_unit_conversions_text(self):
        text = self.cleaned_data.get("unit_conversions_text", "").strip()
        if not text:
            return {}

        conversions = {}
        allowed_units = {choice[0] for choice in Product.UNIT_CHOICES}
        label_regex = re.compile(r"^(?P<qty>\d+(?:\.\d+)?)(?P<unit>[A-Za-z]+)$")
        try:
            for line in text.split("\n"):
                line = line.strip()
                if not line:
                    continue
                if "=" not in line:
                    raise forms.ValidationError(
                        f"Invalid format: '{line}'. Use format: '100g=100' or '1kg=1000'"
                    )
                label, qty_str = line.split("=", 1)
                label = re.sub(r"\s+", "", label.strip())
                if not label:
                    raise forms.ValidationError(
                        "Invalid conversion label. Use format like '100g=100' or '1kg=1000'."
                    )
                match = label_regex.match(label)
                if not match:
                    raise forms.ValidationError(
                        f"Invalid label: '{label}'. Use labels like '100g', '500g', '1kg', '1strip'."
                    )
                unit_part = match.group("unit").lower()
                if unit_part not in allowed_units:
                    raise forms.ValidationError(
                        f"Unknown unit in '{label}'. Use units like: pcs, kg, g, l, ml, strip."
                    )
                try:
                    qty_label = Decimal(match.group("qty"))
                except InvalidOperation:
                    raise forms.ValidationError(
                        f"Invalid label quantity in '{label}'. Use labels like '1kg' or '500g'."
                    )
                if qty_label <= 0:
                    raise forms.ValidationError(
                        f"Invalid label quantity in '{label}'. Quantity must be greater than zero."
                    )
                qty_label_str = format(qty_label, "f")
                if "." in qty_label_str:
                    qty_label_str = qty_label_str.rstrip("0").rstrip(".")
                normalized_label = f"{qty_label_str}{unit_part}"
                try:
                    qty = float(qty_str.strip())
                    if qty <= 0:
                        raise ValueError()
                    if normalized_label in conversions:
                        raise forms.ValidationError(
                            f"Duplicate conversion for '{normalized_label}'."
                        )
                    conversions[normalized_label] = qty
                except ValueError:
                    raise forms.ValidationError(
                        f"Invalid quantity in '{line}'. Quantity must be a positive number."
                    )
        except forms.ValidationError:
            raise
        except Exception as e:
            raise forms.ValidationError(f"Error parsing unit conversions: {str(e)}")

        return conversions

    def clean(self):
        cleaned_data = super().clean()
        purchase_price = cleaned_data.get("purchase_price")
        sale_price = cleaned_data.get("sale_price")
        min_stock = cleaned_data.get("min_stock_level")
        current_stock = cleaned_data.get("stock_quantity")
        hsn_code = cleaned_data.get("hsn_code")
        sac_code = cleaned_data.get("sac_code")
        unit = cleaned_data.get("unit")
        base_unit = cleaned_data.get("base_unit")

        if purchase_price is not None and sale_price is not None:
            if sale_price < purchase_price:
                self.add_error(
                    "sale_price",
                    "Sale price must be greater than or equal to purchase price.",
                )

        if min_stock is not None and current_stock is not None:
            if min_stock > current_stock:
                self.add_error(
                    "min_stock_level",
                    "Minimum stock level cannot be greater than current stock quantity.",
                )


        unit_conversions_data = cleaned_data.get("unit_conversions_text", {})
        if isinstance(unit_conversions_data, dict):
            cleaned_data["unit_conversions"] = unit_conversions_data
        else:
            cleaned_data["unit_conversions"] = {}

        if (
            unit
            and base_unit
            and unit != base_unit
            and isinstance(unit_conversions_data, dict)
        ):
            has_conversion_for_unit = any(
                "".join(ch for ch in key if ch.isalpha()).lower() == unit
                for key in unit_conversions_data.keys()
            )
            if not has_conversion_for_unit:
                self.add_error(
                    "unit_conversions_text",
                    f"Add a conversion for selling unit '{unit}' because base unit is '{base_unit}'. Example: '1{unit}=...'",
                )

        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)

        # Handle unit_conversions from cleaned data if available
        try:
            if hasattr(self, "cleaned_data") and self.cleaned_data.get(
                "unit_conversions"
            ):
                instance.unit_conversions = self.cleaned_data.get(
                    "unit_conversions", {}
                )
            else:
                instance.unit_conversions = {}
        except Exception:
            instance.unit_conversions = {}

        if commit:
            instance.save()
        return instance


class ProductSearchForm(forms.Form):
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Search by name, HSN/SAC code",
            }
        ),
    )
    category = forms.ModelChoiceField(
        queryset=Category.objects.none(),
        required=False,
        empty_label="All Categories",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
