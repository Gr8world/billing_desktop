from django import forms
from billing_desktop.validators import normalize_multiline_text, normalize_text

from products.models import Category


class CategoryForm(forms.ModelForm):
    def __init__(self, *args, company=None, **kwargs):
        self.company = company
        super().__init__(*args, **kwargs)

    class Meta:
        model = Category
        fields = ["name", "description"]
        widgets = {
            "name": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Category Name"}
            ),
            "description": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Short description",
                }
            ),
        }

    def clean_name(self):
        name = normalize_text(self.cleaned_data["name"])
        if not name:
            raise forms.ValidationError("Category name cannot be empty.")
        if len(name) < 2:
            raise forms.ValidationError("Category name must be at least 2 characters long.")
        if (
            self.company
            and Category.objects.filter(company=self.company, name__iexact=name)
            .exclude(pk=self.instance.pk)
            .exists()
        ):
            raise forms.ValidationError(
                "A category with this name already exists in the selected company."
            )
        return name

    def clean_description(self):
        return normalize_multiline_text(self.cleaned_data.get("description", ""))
