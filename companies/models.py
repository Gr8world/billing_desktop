from django.db import models
from django.conf import settings


class Company(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="companies"
    )
    name = models.CharField(max_length=255)
    owner_name = models.CharField(max_length=255)
    phone = models.CharField(max_length=15)
    email = models.EmailField(blank=True)
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)
    gst_number = models.CharField(max_length=15, blank=True)
    pan_number = models.CharField(max_length=10, blank=True)
    logo = models.ImageField(upload_to="company_logos/", blank=True, null=True)
    bank_name = models.CharField(max_length=255, blank=True)
    account_number = models.CharField(max_length=50, blank=True)
    ifsc_code = models.CharField(max_length=20, blank=True)
    upi_id = models.CharField(max_length=255, blank=True, help_text="UPI ID for payments (e.g., name@bank)")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "Companies"

    def __str__(self):
        return self.name


def get_current_company(request):
    if not getattr(request, "user", None) or not request.user.is_authenticated:
        return None

    companies = Company.objects.filter(user=request.user).order_by("-created_at")
    company_id = request.session.get("company_id")

    if company_id:
        try:
            return companies.get(id=company_id)
        except Company.DoesNotExist:
            request.session.pop("company_id", None)

    company = companies.first()
    if company:
        request.session["company_id"] = company.id
    return company
