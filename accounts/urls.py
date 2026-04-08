from django.urls import path
from . import views

app_name = "accounts"

urlpatterns = [
    path("", views.landing_view, name="landing"),
    path("features/", views.features_view, name="features"),
    path("solutions/", views.solutions_view, name="solutions"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("register/", views.register, name="register"),
    path("forgot-password/", views.forgot_password_view, name="forgot_password"),
    path("reset-password/<str:uidb64>/<str:token>/", views.password_reset_view, name="password_reset"),
    # Subscription URLs
    path("pricing/", views.pricing_view, name="pricing"),
    path("checkout/", views.checkout_view, name="checkout"),
    path("payment-success/", views.payment_success_view, name="payment_success"),
    path("payment-failed/", views.payment_failed_view, name="payment_failed"),
]
