from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import F, Sum
from django.core.paginator import Paginator
from datetime import datetime, timedelta
import calendar
from companies.models import get_current_company
from invoices.models import Invoice, InvoiceItem
from customers.models import Customer
from products.models import Product


@login_required
def home(request):
    company = get_current_company(request)
    if not company:
        messages.warning(request, "Create or select a company to get started.")
        return redirect("companies:company_list")

    request.session["company_id"] = company.id

    today = datetime.today()
    start_of_month = today.replace(day=1)
    end_of_month = today.replace(day=calendar.monthrange(today.year, today.month)[1])

    total_invoices = Invoice.objects.filter(company=company).count()
    paid_invoices = Invoice.objects.filter(
        company=company, payment_status="paid"
    ).count()
    unpaid_invoices = Invoice.objects.filter(
        company=company, payment_status="unpaid"
    ).count()

    total_sales = (
        Invoice.objects.filter(company=company, is_cancelled=False).aggregate(
            Sum("grand_total")
        )["grand_total__sum"]
        or 0
    )
    monthly_sales = (
        Invoice.objects.filter(
            company=company,
            invoice_date__gte=start_of_month.date(),
            invoice_date__lte=end_of_month.date(),
            is_cancelled=False,
        ).aggregate(Sum("grand_total"))["grand_total__sum"]
        or 0
    )

    total_customers = Customer.objects.filter(company=company).count()
    total_products = Product.objects.filter(company=company, is_active=True).count()
    low_stock_products = Product.objects.filter(
        company=company, is_active=True, stock_quantity__lte=F("min_stock_level")
    ).count()

    recent_invoices_qs = (
        Invoice.objects.filter(company=company)
        .select_related("customer")
        .order_by("-created_at")
    )
    paginator = Paginator(recent_invoices_qs, 10)
    page_number = request.GET.get("page")
    recent_invoices = paginator.get_page(page_number)

    sales_by_month = []
    for i in range(5, -1, -1):
        month_date = today.replace(day=1) - timedelta(days=i * 30)
        month_start = month_date.replace(day=1)
        month_end = month_date.replace(
            day=calendar.monthrange(month_date.year, month_date.month)[1]
        )
        monthly = (
            Invoice.objects.filter(
                company=company,
                invoice_date__gte=month_start.date(),
                invoice_date__lte=month_end.date(),
                is_cancelled=False,
            ).aggregate(Sum("grand_total"))["grand_total__sum"]
            or 0
        )
        sales_by_month.append(
            {"month": month_start.strftime("%b %Y"), "amount": float(monthly)}
        )

    context = {
        "company": company,
        "total_invoices": total_invoices,
        "paid_invoices": paid_invoices,
        "unpaid_invoices": unpaid_invoices,
        "total_sales": total_sales,
        "monthly_sales": monthly_sales,
        "total_customers": total_customers,
        "total_products": total_products,
        "low_stock_products": low_stock_products,
        "recent_invoices": recent_invoices,
        "sales_by_month": sales_by_month,
    }
    return render(request, "dashboard/home.html", context)


@login_required
def daily_sales_report(request):
    company = get_current_company(request)
    if not company:
        messages.warning(request, "Create or select a company first.")
        return redirect("companies:company_list")

    date_str = request.GET.get("date")
    if date_str:
        try:
            report_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            report_date = datetime.today().date()
    else:
        report_date = datetime.today().date()

    invoices_qs = (
        Invoice.objects.filter(company=company, invoice_date=report_date, is_cancelled=False)
        .select_related("customer")
        .order_by("-created_at")
    )

    total_amount = invoices_qs.aggregate(Sum("grand_total"))["grand_total__sum"] or 0
    total_cgst = invoices_qs.aggregate(Sum("total_cgst"))["total_cgst__sum"] or 0
    total_sgst = invoices_qs.aggregate(Sum("total_sgst"))["total_sgst__sum"] or 0
    total_invoices = invoices_qs.count()

    print_mode = request.GET.get("print") == "true"
    per_page = (total_invoices or 1) if print_mode else 10
    page_number = 1 if print_mode else request.GET.get("page")
    paginator = Paginator(invoices_qs, per_page)
    page_obj = paginator.get_page(page_number)

    context = {
        "company": company,
        "report_date": report_date,
        "page_obj": page_obj,
        "total_invoices": total_invoices,
        "total_amount": total_amount,
        "total_cgst": total_cgst,
        "total_sgst": total_sgst,
    }
    return render(request, "dashboard/daily_sales_report.html", context)


@login_required
def monthly_sales_report(request):
    company = get_current_company(request)
    if not company:
        messages.warning(request, "Create or select a company first.")
        return redirect("companies:company_list")

    year = int(request.GET.get("year", datetime.today().year))
    month = int(request.GET.get("month", datetime.today().month))

    start_date = datetime(year, month, 1).date()
    end_date = datetime(year, month, calendar.monthrange(year, month)[1]).date()

    invoices_qs = Invoice.objects.filter(
        company=company,
        invoice_date__gte=start_date,
        invoice_date__lte=end_date,
        is_cancelled=False,
    ).select_related("customer").order_by("invoice_date", "-created_at")

    total_amount = invoices_qs.aggregate(Sum("grand_total"))["grand_total__sum"] or 0
    total_cgst = invoices_qs.aggregate(Sum("total_cgst"))["total_cgst__sum"] or 0
    total_sgst = invoices_qs.aggregate(Sum("total_sgst"))["total_sgst__sum"] or 0
    total_gst = invoices_qs.aggregate(Sum("total_gst"))["total_gst__sum"] or 0
    total_invoices = invoices_qs.count()

    invoices_by_day = []
    current = start_date
    while current <= end_date:
        day_total = (
            invoices_qs.filter(invoice_date=current).aggregate(Sum("grand_total"))[
                "grand_total__sum"
            ]
            or 0
        )
        invoices_by_day.append(
            {
                "date": current,
                "count": invoices_qs.filter(invoice_date=current).count(),
                "amount": float(day_total),
            }
        )
        current += timedelta(days=1)

    paginator = Paginator(invoices_qs, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "company": company,
        "year": year,
        "month": month,
        "month_name": calendar.month_name[month],
        "page_obj": page_obj,
        "total_invoices": total_invoices,
        "total_amount": total_amount,
        "total_cgst": total_cgst,
        "total_sgst": total_sgst,
        "total_gst": total_gst,
        "invoices_by_day": invoices_by_day,
        "years": range(2020, datetime.today().year + 1),
        "months": list(calendar.month_name)[1:],
    }
    return render(request, "dashboard/monthly_sales_report.html", context)


@login_required
def gst_report(request):
    company = get_current_company(request)
    if not company:
        messages.warning(request, "Create or select a company first.")
        return redirect("companies:company_list")

    year = int(request.GET.get("year", datetime.today().year))
    month = int(request.GET.get("month", datetime.today().month))

    start_date = datetime(year, month, 1).date()
    end_date = datetime(year, month, calendar.monthrange(year, month)[1]).date()

    invoices_qs = Invoice.objects.filter(
        company=company,
        invoice_date__gte=start_date,
        invoice_date__lte=end_date,
        is_cancelled=False,
    ).select_related("customer").prefetch_related("items").order_by("invoice_date")

    total_cgst = invoices_qs.aggregate(Sum("total_cgst"))["total_cgst__sum"] or 0
    total_sgst = invoices_qs.aggregate(Sum("total_sgst"))["total_sgst__sum"] or 0
    total_igst = invoices_qs.aggregate(Sum("total_igst"))["total_igst__sum"] or 0
    total_taxable = invoices_qs.aggregate(Sum("subtotal"))["subtotal__sum"] or 0

    gst_breakdown = {}
    for invoice in invoices_qs:
        for item in invoice.items.all():
            gst_key = str(int(item.gst_percentage))
            if gst_key not in gst_breakdown:
                gst_breakdown[gst_key] = {"taxable": 0, "cgst": 0, "sgst": 0}
            gst_breakdown[gst_key]["taxable"] += float(item.taxable_amount)
            gst_breakdown[gst_key]["cgst"] += float(item.cgst_amount)
            gst_breakdown[gst_key]["sgst"] += float(item.sgst_amount)

    paginator = Paginator(invoices_qs, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "company": company,
        "year": year,
        "month": month,
        "month_name": calendar.month_name[month],
        "page_obj": page_obj,
        "total_cgst": total_cgst,
        "total_sgst": total_sgst,
        "total_igst": total_igst,
        "total_taxable": total_taxable,
        "gst_breakdown": gst_breakdown,
        "years": range(2020, datetime.today().year + 1),
        "months": list(calendar.month_name)[1:],
    }
    return render(request, "dashboard/gst_report.html", context)


@login_required
def sales_summary(request):
    company = get_current_company(request)
    if not company:
        messages.warning(request, "Create or select a company first.")
        return redirect("companies:company_list")

    year = int(request.GET.get("year", datetime.today().year))

    monthly_data = []
    for month in range(1, 13):
        start_date = datetime(year, month, 1).date()
        end_date = datetime(year, month, calendar.monthrange(year, month)[1]).date()

        invoices = Invoice.objects.filter(
            company=company,
            invoice_date__gte=start_date,
            invoice_date__lte=end_date,
            is_cancelled=False,
        )

        monthly_data.append(
            {
                "month": calendar.month_abbr[month],
                "count": invoices.count(),
                "total": float(
                    invoices.aggregate(Sum("grand_total"))["grand_total__sum"] or 0
                ),
                "taxable": float(
                    invoices.aggregate(Sum("subtotal"))["subtotal__sum"] or 0
                ),
                "cgst": float(
                    invoices.aggregate(Sum("total_cgst"))["total_cgst__sum"] or 0
                ),
                "sgst": float(
                    invoices.aggregate(Sum("total_sgst"))["total_sgst__sum"] or 0
                ),
            }
        )

    total_yearly_sales = sum(m["total"] for m in monthly_data)
    total_yearly_invoices = sum(m["count"] for m in monthly_data)

    context = {
        "company": company,
        "year": year,
        "monthly_data": monthly_data,
        "total_yearly_sales": total_yearly_sales,
        "total_yearly_invoices": total_yearly_invoices,
        "years": range(2020, datetime.today().year + 1),
    }
    return render(request, "dashboard/sales_summary.html", context)
