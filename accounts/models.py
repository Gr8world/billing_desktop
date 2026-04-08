from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
from datetime import timedelta


class User(AbstractUser):
    is_subscribed = models.BooleanField(default=False)
    subscription_plan = models.CharField(max_length=50, null=True, blank=True)
    subscription_id = models.CharField(max_length=255, null=True, blank=True)
    phone = models.CharField(max_length=15, blank=True)
    is_owner = models.BooleanField(default=True)

    class Meta:
        ordering = ["-id"]


class Subscription(models.Model):
    PLAN_CHOICES = [
        ('free', 'Free Plan'),
        ('pro', 'Pro Plan - ₹199/month'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='subscription')
    plan = models.CharField(max_length=10, choices=PLAN_CHOICES, default='free')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.get_plan_display()}"
    
    def is_pro(self):
        return self.plan == 'pro' and self.is_active
    
    def is_expired(self):
        if self.expires_at is None:
            return False
        return timezone.now() > self.expires_at
    
    def days_remaining(self):
        if self.expires_at is None:
            return None
        return (self.expires_at - timezone.now()).days


class Payment(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payments')
    subscription = models.ForeignKey(Subscription, on_delete=models.SET_NULL, null=True)
    amount = models.IntegerField()  # Amount in paise (₹199 = 19900 paise)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Razorpay fields
    razorpay_order_id = models.CharField(max_length=255, unique=True)
    razorpay_payment_id = models.CharField(max_length=255, blank=True)
    razorpay_signature = models.CharField(max_length=255, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - ₹{self.amount/100} - {self.status}"


# Signal to create Subscription when User is created
from django.db.models.signals import post_save
from django.dispatch import receiver

@receiver(post_save, sender=User)
def create_subscription(sender, instance, created, **kwargs):
    """Automatically create a free subscription for new users"""
    if created:
        Subscription.objects.get_or_create(
            user=instance,
            defaults={'plan': 'free', 'is_active': True}
        )
