from django.urls import path
from categories import views as category_views
from . import views

app_name = "products"

urlpatterns = [
    path("", views.product_list, name="product_list"),
    path("create/", views.product_create, name="product_create"),
    path("update/<int:pk>/", views.product_update, name="product_update"),
    path("delete/<int:pk>/", views.product_delete, name="product_delete"),
    path("detail/<int:pk>/", views.product_detail, name="product_detail"),
    path("low-stock/", views.low_stock_list, name="low_stock_list"),
    path("categories/", category_views.category_list, name="category_list"),
    path("categories/create/", category_views.category_create, name="category_create"),
    path(
        "categories/update/<int:pk>/",
        category_views.category_update,
        name="category_update",
    ),
    path(
        "categories/delete/<int:pk>/",
        category_views.category_delete,
        name="category_delete",
    ),
]
