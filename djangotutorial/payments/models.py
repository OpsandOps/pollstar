import uuid

from django.conf import settings
from django.db import models


class Payment(models.Model):
    """Tracks payment attempts linked to user registration."""

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]

    PLAN_CHOICES = [
        ('basic', 'Basic - $9.99'),
        ('pro', 'Pro - $19.99'),
        ('premium', 'Premium - $29.99'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='payment',
    )
    plan = models.CharField(max_length=20, choices=PLAN_CHOICES, default='basic')
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    card_last4 = models.CharField(max_length=4, blank=True)
    transaction_id = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Payment {self.id} - {self.user.username} - {self.get_status_display()}"
