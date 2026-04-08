from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from .models import Customer
from .forms import CustomerForm, CustomerSearchForm
from companies.models import get_current_company


@login_required
def customer_list(request):
    company = get_current_company(request)
    if not company:
        messages.warning(request, "Create or select a company first.")
        return redirect("companies:company_list")

    customers = Customer.objects.filter(company=company)
    search_form = CustomerSearchForm(request.GET)

    if search_form.is_valid() and search_form.cleaned_data["search"]:
        search = search_form.cleaned_data["search"]
        customers = customers.filter(
            Q(name__icontains=search)
            | Q(phone__icontains=search)
            | Q(email__icontains=search)
            | Q(gst_number__icontains=search)
        )

    paginator = Paginator(customers, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        "customers/customer_list.html",
        {"page_obj": page_obj, "search_form": search_form, "company": company},
    )


@login_required
def customer_create(request):
    company = get_current_company(request)
    if not company:
        messages.warning(request, "Create or select a company first.")
        return redirect("companies:company_list")

    if request.method == "POST":
        form = CustomerForm(request.POST, company=company)
        if form.is_valid():
            customer = form.save(commit=False)
            customer.company = company
            customer.save()
            messages.success(
                request, f'Customer "{customer.name}" created successfully!'
            )
            return redirect("customers:customer_list")
    else:
        form = CustomerForm(company=company)
    return render(
        request, "customers/customer_form.html", {"form": form, "action": "Create"}
    )


@login_required
def customer_update(request, pk):
    company = get_current_company(request)
    if not company:
        messages.warning(request, "Create or select a company first.")
        return redirect("companies:company_list")

    customer = get_object_or_404(Customer, pk=pk, company=company)
    if request.method == "POST":
        form = CustomerForm(request.POST, instance=customer, company=company)
        if form.is_valid():
            form.save()
            messages.success(
                request, f'Customer "{customer.name}" updated successfully!'
            )
            return redirect("customers:customer_list")
    else:
        form = CustomerForm(instance=customer, company=company)
    return render(
        request,
        "customers/customer_form.html",
        {"form": form, "action": "Update", "customer": customer},
    )


@login_required
def customer_delete(request, pk):
    company = get_current_company(request)
    if not company:
        messages.warning(request, "Create or select a company first.")
        return redirect("companies:company_list")

    customer = get_object_or_404(Customer, pk=pk, company=company)
    if request.method == "POST":
        customer.delete()
        messages.success(request, "Customer deleted successfully!")
        return redirect("customers:customer_list")
    return render(
        request, "customers/customer_confirm_delete.html", {"customer": customer}
    )


@login_required
def customer_detail(request, pk):
    company = get_current_company(request)
    if not company:
        messages.warning(request, "Create or select a company first.")
        return redirect("companies:company_list")

    customer = get_object_or_404(Customer, pk=pk, company=company)
    return render(request, "customers/customer_detail.html", {"customer": customer})
