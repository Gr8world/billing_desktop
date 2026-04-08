from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from companies.models import get_current_company
from products.models import Category

from .forms import CategoryForm


def get_company_for_request(request):
    company = get_current_company(request)
    if not company:
        messages.warning(request, "Create or select a company first.")
        return None
    return company


@login_required
def category_list(request):
    company = get_company_for_request(request)
    if company is None:
        return redirect("companies:company_list")

    categories = Category.objects.filter(company=company).order_by("name")
    return render(
        request,
        "categories/category_list.html",
        {"categories": categories, "company": company},
    )


@login_required
def category_create(request):
    company = get_company_for_request(request)
    if company is None:
        return redirect("companies:company_list")

    if request.method == "POST":
        form = CategoryForm(request.POST, company=company)
        if form.is_valid():
            category = form.save(commit=False)
            category.company = company
            category.save()
            messages.success(
                request, f'Category "{category.name}" created successfully!'
            )
            return redirect("categories:category_list")
    else:
        form = CategoryForm(company=company)

    return render(
        request,
        "categories/category_form.html",
        {"form": form, "action": "Add"},
    )


@login_required
def category_update(request, pk):
    company = get_company_for_request(request)
    if company is None:
        return redirect("companies:company_list")

    category = get_object_or_404(Category, pk=pk, company=company)

    if request.method == "POST":
        form = CategoryForm(request.POST, instance=category, company=company)
        if form.is_valid():
            form.save()
            messages.success(
                request, f'Category "{category.name}" updated successfully!'
            )
            return redirect("categories:category_list")
    else:
        form = CategoryForm(instance=category, company=company)

    return render(
        request,
        "categories/category_form.html",
        {"form": form, "action": "Update", "category": category},
    )


@login_required
def category_delete(request, pk):
    company = get_company_for_request(request)
    if company is None:
        return redirect("companies:company_list")

    category = get_object_or_404(Category, pk=pk, company=company)
    if request.method == "POST":
        category.delete()
        messages.success(request, "Category deleted successfully!")
        return redirect("categories:category_list")

    return render(
        request,
        "categories/category_confirm_delete.html",
        {"category": category},
    )
