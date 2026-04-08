from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.generic import CreateView
from django.utils import timezone
from .forms import CustomUserCreationForm, LoginForm
from django.conf import settings
from razorpay import Client
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import hmac
import hashlib
from .models import Subscription, User

razorpay_client = Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

MARKETING_METRICS = [
    {"value": "60 sec", "label": "to create a GST-ready invoice"},
    {"value": "1 flow", "label": "for customers, products, billing, and reporting"},
    {"value": "Daily", "label": "visibility into sales, collections, and tax totals"},
]

MARKETING_FEATURES = [
    {
        "icon": "fas fa-file-invoice-dollar",
        "title": "Fast invoicing",
        "description": (
            "Create clean invoices with line items, taxes, payment status, and print "
            "ready output in one place."
        ),
    },
    {
        "icon": "fas fa-box-open",
        "title": "Inventory awareness",
        "description": (
            "Track products, categories, stock quantity, and low-stock alerts before "
            "the rush starts hurting sales."
        ),
    },
    {
        "icon": "fas fa-users",
        "title": "Customer records",
        "description": (
            "Keep customer details linked to invoices so repeat billing and account "
            "tracking stay simple."
        ),
    },
    {
        "icon": "fas fa-chart-line",
        "title": "Live business view",
        "description": (
            "See dashboard metrics for sales, paid invoices, pending amounts, and "
            "recent billing activity."
        ),
    },
    {
        "icon": "fas fa-receipt",
        "title": "GST reporting",
        "description": (
            "Review taxable amount, CGST, SGST, and monthly tax summaries without "
            "manual spreadsheet work."
        ),
    },
    {
        "icon": "fas fa-building",
        "title": "Company separation",
        "description": (
            "Operate with clear company-specific data so billing, products, and "
            "customers stay organized."
        ),
    },
]

WORKFLOW_STEPS = [
    {
        "title": "Set up your company",
        "description": (
            "Create your company profile once and start managing billing with a clean "
            "workspace from day one."
        ),
    },
    {
        "title": "Add products and customers",
        "description": (
            "Store your catalog and customer list centrally so every invoice can be "
            "generated faster."
        ),
    },
    {
        "title": "Generate invoices confidently",
        "description": (
            "Apply taxes, manage item quantities, and keep payment status visible "
            "while billing."
        ),
    },
    {
        "title": "Review sales and GST reports",
        "description": (
            "Open daily, monthly, and tax summaries whenever you need operational "
            "clarity."
        ),
    },
]

MARKETING_SOLUTIONS = [
    {
        "title": "Retail counters",
        "description": (
            "Move quickly during busy hours while still keeping customer records, "
            "product quantities, and payment tracking aligned."
        ),
        "outcome": "Shorter billing time with cleaner records.",
    },
    {
        "title": "Wholesale operations",
        "description": (
            "Handle larger invoices and repeat buyers with organized product data, "
            "tax details, and invoice history."
        ),
        "outcome": "Less follow-up chaos and easier reconciliation.",
    },
    {
        "title": "Service-led businesses",
        "description": (
            "Create professional invoices, monitor collections, and keep daily sales "
            "visibility without juggling separate tools."
        ),
        "outcome": "Faster cash tracking and better reporting discipline.",
    },
]

OPERATIONS_HIGHLIGHTS = [
    {
        "title": "Clear invoice lifecycle",
        "description": (
            "Track paid, partial, unpaid, and cancelled invoices without second "
            "guessing your current status."
        ),
    },
    {
        "title": "Actionable reports",
        "description": (
            "Spot daily momentum, monthly performance, and GST totals from one "
            "reporting area."
        ),
    },
    {
        "title": "Reduced admin overhead",
        "description": (
            "Keep billing, products, and customer data together so your team spends "
            "less time updating the same information twice."
        ),
    },
]

MARKETING_FAQS = [
    {
        "question": "Who is Billing Desktop for?",
        "answer": (
            "It fits small and growing businesses that need invoicing, GST tracking, "
            "inventory visibility, and customer management in one desktop workflow."
        ),
    },
    {
        "question": "Can teams review tax reports easily?",
        "answer": (
            "Yes. The app already includes daily sales, monthly sales, GST report, "
            "and yearly sales summary views."
        ),
    },
    {
        "question": "Does it help with stock monitoring?",
        "answer": (
            "Yes. Products carry stock quantity and minimum stock levels, and the "
            "workspace includes a low-stock view for faster action."
        ),
    },
]


def _marketing_context():
    return {
        "marketing_metrics": MARKETING_METRICS,
        "marketing_features": MARKETING_FEATURES,
        "workflow_steps": WORKFLOW_STEPS,
        "marketing_solutions": MARKETING_SOLUTIONS,
        "operations_highlights": OPERATIONS_HIGHLIGHTS,
        "marketing_faqs": MARKETING_FAQS,
    }


def landing_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard:home")
    return render(request, "accounts/landing.html", _marketing_context())


def features_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard:home")
    return render(request, "accounts/features.html", _marketing_context())


def solutions_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard:home")
    return render(request, "accounts/solutions.html", _marketing_context())


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard:home")

    if request.method == "POST":
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Account created successfully.")
            return redirect("companies:company_list")
    else:
        form = CustomUserCreationForm()

    return render(request, "accounts/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard:home")

    if request.method == "POST":
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f"Welcome back, {user.username}!")
            return redirect("dashboard:home")
    else:
        form = LoginForm()
    return render(request, "accounts/login.html", {"form": form})


@login_required
def logout_view(request):
    logout(request)
    messages.success(request, "You have been logged out successfully.")
    return redirect("accounts:landing")


def forgot_password_view(request):
    """Display forgot password form"""
    if request.user.is_authenticated:
        return redirect("dashboard:home")
    
    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        
        if not email:
            messages.error(request, "Please enter your email address.")
            return render(request, "accounts/forgot_password.html")
        
        # Check if user with this email exists
        from django.contrib.auth import get_user_model
        from django.contrib.auth.tokens import default_token_generator
        from django.utils.http import urlsafe_base64_encode
        from django.utils.encoding import force_bytes
        from django.core.mail import send_mail
        from django.conf import settings
        
        User = get_user_model()
        
        try:
            # Use filter().first() to avoid MultipleObjectsReturned error
            user = User.objects.filter(email=email).first()
            
            if user:
                # Generate password reset token and link
                uid = urlsafe_base64_encode(force_bytes(user.pk))
                token = default_token_generator.make_token(user)
                reset_url = request.build_absolute_uri(f'/accounts/reset-password/{uid}/{token}/')
                
                # Print to console for development
                print("\n" + "="*80)
                print("PASSWORD RESET LINK (Use this in development)")
                print("="*80)
                print(f"User: {user.email}")
                print(f"Reset URL: {reset_url}")
                print("="*80 + "\n")
                
                # Prepare email content
                subject = "Password Reset Request - Billing Desktop"
                message = f"""
Hello {user.username},

You have requested to reset your password for Billing Desktop. Please click the link below to reset your password:

{reset_url}

This link will expire in 24 hours.

If you did not request this password reset, please ignore this email.

Best regards,
Billing Desktop Team
"""
                html_message = f"""
<html>
<body style="font-family: Arial, sans-serif; color: #333;">
    <h2>Password Reset Request</h2>
    <p>Hello <strong>{user.username}</strong>,</p>
    <p>You have requested to reset your password for Billing Desktop. Click the button below to reset your password:</p>
    <p style="margin: 20px 0;">
        <a href="{reset_url}" style="background-color: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; display: inline-block;">
            Reset Password
        </a>
    </p>
    <p style="color: #666; font-size: 12px;">This link will expire in 24 hours.</p>
    <p style="color: #666; font-size: 12px;">If you did not request this password reset, please ignore this email.</p>
    <p style="margin-top: 20px; padding-top: 10px; border-top: 1px solid #ddd;">
        <small>Billing Desktop Team</small>
    </p>
</body>
</html>
"""
                
                try:
                    # Send the email
                    send_mail(
                        subject,
                        message,
                        settings.DEFAULT_FROM_EMAIL,
                        [user.email],
                        html_message=html_message,
                        fail_silently=False,
                    )
                    print("✅ Email sent successfully!")
                except Exception as e:
                    # Print detailed error for debugging
                    error_msg = str(e)
                    print(f"\n❌ EMAIL ERROR: {error_msg}\n")
                    import traceback
                    traceback.print_exc()
                    # Still show success message for security
                    pass
            
            # Always show same message for security (don't reveal if email exists)
            messages.success(
                request, 
                f"If an account exists with {email}, you will receive password reset instructions shortly. Please check your email and spam folder."
            )
            return redirect("accounts:login")
        except Exception as e:
            messages.error(request, "An error occurred. Please try again later.")
            return render(request, "accounts/forgot_password.html")
    
    return render(request, "accounts/forgot_password.html")


def password_reset_view(request, uidb64=None, token=None):
    """Handle password reset with token"""
    if request.user.is_authenticated:
        return redirect("dashboard:home")
    
    from django.contrib.auth import get_user_model
    from django.utils.http import urlsafe_base64_decode
    from django.contrib.auth.tokens import default_token_generator
    
    User = get_user_model()
    
    try:
        if uidb64:
            uid = urlsafe_base64_decode(uidb64).decode()
            user = User.objects.get(pk=uid)
        else:
            user = None
    except Exception:
        user = None
    
    if user is None or not default_token_generator.check_token(user, token or ""):
        messages.error(request, "This password reset link is invalid or has expired.")
        return redirect("accounts:forgot_password")
    
    if request.method == "POST":
        password1 = request.POST.get("password1", "")
        password2 = request.POST.get("password2", "")
        
        if not password1 or not password2:
            messages.error(request, "Please enter your new password.")
            return render(request, "accounts/password_reset.html", {
                "uidb64": uidb64,
                "token": token
            })
        
        if password1 != password2:
            messages.error(request, "Passwords do not match.")
            return render(request, "accounts/password_reset.html", {
                "uidb64": uidb64,
                "token": token
            })
        
        if len(password1) < 8:
            messages.error(request, "Password must be at least 8 characters long.")
            return render(request, "accounts/password_reset.html", {
                "uidb64": uidb64,
                "token": token
            })
        
        user.set_password(password1)
        user.save()
        messages.success(request, "Your password has been reset successfully. You can now login with your new password.")
        return redirect("accounts:login")
    
    return render(request, "accounts/password_reset.html", {
        "uidb64": uidb64,
        "token": token
    })


@login_required
def pricing_view(request):
    """Display pricing and subscription plans"""
    user = request.user
    subscription = user.subscription
    
    context = {
        'subscription': subscription,
        'is_pro': subscription.is_pro(),
    }
    return render(request, 'accounts/pricing.html', context)


@login_required
def checkout_view(request):
    """Initiate payment for Pro plan"""
    import razorpay
    from django.conf import settings
    
    user = request.user
    
    # Check if already subscribed to Pro
    if user.subscription.is_pro() and not user.subscription.is_expired():
        messages.warning(request, "You already have an active Pro subscription!")
        return redirect('accounts:pricing')
    
    if request.method == 'POST':
        # Create Razorpay client
        client = razorpay.Client(
            auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
        )
        
        amount = settings.SUBSCRIPTION_AMOUNTS['pro']  # 19900 paise = ₹199
        
        # Create Razorpay order
        order_data = {
            'amount': amount,
            'currency': 'INR',
            'receipt': f"sub_{user.id}_{timezone.now().timestamp()}",
            'payment_capture': 1  # Auto-capture payment
        }
        
        try:
            razorpay_order = client.order.create(data=order_data)
            
            # Save payment record
            from .models import Payment
            payment = Payment.objects.create(
                user=user,
                subscription=user.subscription,
                amount=amount,
                razorpay_order_id=razorpay_order['id'],
                status='pending'
            )
            
            context = {
                'razorpay_key': settings.RAZORPAY_KEY_ID,
                'razorpay_order_id': razorpay_order['id'],
                'amount': amount,
                'user_email': user.email,
                'user_phone': user.phone,
                'user_name': user.get_full_name() or user.username,
            }
            return render(request, 'accounts/checkout.html', context)
        except Exception as e:
            messages.error(request, f"Payment initiation failed: {str(e)}")
            return redirect('accounts:pricing')
    
    return redirect('accounts:pricing')


@login_required
def payment_success_view(request):
    """Handle successful payment"""
    import razorpay
    import hmac
    import hashlib
    from django.conf import settings
    from .models import Payment, Subscription
    from datetime import datetime, timedelta
    
    if request.method == 'POST':
        # Get payment details from POST
        razorpay_payment_id = request.POST.get('razorpay_payment_id')
        razorpay_order_id = request.POST.get('razorpay_order_id')
        razorpay_signature = request.POST.get('razorpay_signature')
        
        # Verify signature
        signature_data = f"{razorpay_order_id}|{razorpay_payment_id}"
        signature = hmac.new(
            settings.RAZORPAY_KEY_SECRET.encode(),
            signature_data.encode(),
            hashlib.sha256
        ).hexdigest()
        
        if signature != razorpay_signature:
            messages.error(request, "Payment verification failed!")
            return redirect('accounts:pricing')
        
        try:
            # Update payment record
            payment = Payment.objects.get(razorpay_order_id=razorpay_order_id)
            payment.razorpay_payment_id = razorpay_payment_id
            payment.razorpay_signature = razorpay_signature
            payment.status = 'completed'
            payment.save()
            
            # Update subscription
            subscription = request.user.subscription
            subscription.plan = 'pro'
            subscription.is_active = True
            subscription.expires_at = datetime.now() + timedelta(days=30)
            subscription.save()
            
            messages.success(request, "Payment successful! Your Pro plan is now active.")
            return redirect('dashboard:home')
        except Payment.DoesNotExist:
            messages.error(request, "Payment record not found!")
            return redirect('accounts:pricing')
    
    return redirect('accounts:pricing')


@login_required
def payment_failed_view(request):
    """Handle failed payment"""
    messages.error(request, "Payment failed. Please try again.")
    return redirect('accounts:pricing')

@login_required
def create_subscription(request):
    if request.method == "POST":
        plan_id = "plan_199_per_month"  # Replace with your Razorpay plan ID
        subscription = razorpay_client.subscription.create({
            "plan_id": plan_id,
            "total_count": 12,
            "customer_notify": 1,
        })

        Subscription.objects.create(
            user=request.user,
            razorpay_subscription_id=subscription['id'],
            status=subscription['status']
        )

        return redirect("subscription_success")

    return render(request, "accounts/checkout.html")

@login_required
def subscription_success(request):
    return render(request, "accounts/subscription_success.html")

@csrf_exempt
def razorpay_webhook(request):
    if request.method == "POST":
        webhook_secret = settings.RAZORPAY_WEBHOOK_SECRET
        received_signature = request.headers.get("X-Razorpay-Signature")
        body = request.body.decode('utf-8')

        generated_signature = hmac.new(
            webhook_secret.encode(), body.encode(), hashlib.sha256
        ).hexdigest()

        if hmac.compare_digest(received_signature, generated_signature):
            # Process the webhook payload
            payload = json.loads(body)
            # Update subscription status based on payload
            return JsonResponse({"status": "success"})

    return JsonResponse({"status": "failure"}, status=400)

@csrf_exempt
def payment_success(request):
    if request.method == "POST":
        data = json.loads(request.body)
        subscription_id = data.get("razorpay_subscription_id")
        user = User.objects.get(subscription_id=subscription_id)
        user.is_active = True
        user.save()
        return JsonResponse({"status": "success"})

    return JsonResponse({"status": "failure"}, status=400)
