"""Admin configuration for the payments app using Unfold ModelAdmin.

Uses Unfold's @display decorator for colored status badges and header
display, plus enhanced filters from unfold.contrib.filters.
"""
from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from unfold.admin import ModelAdmin
from unfold.contrib.filters.admin import (
    RangeDateFilter,
    RangeNumericFilter,
)
from unfold.decorators import display

from .models import Payment


@admin.register(Payment)
class PaymentAdmin(ModelAdmin):
    """Admin for payment records with status badges and enhanced filters."""

    list_display = (
        "payment_user",
        "plan",
        "amount",
        "status_label",
        "card_last4",
        "transaction_id",
        "created_at",
    )
    list_filter = (
        "status",
        "plan",
        ("created_at", RangeDateFilter),
        ("amount", RangeNumericFilter),
    )
    search_fields = ("user__username", "user__email", "transaction_id")
    readonly_fields = ("id", "created_at", "updated_at")
    list_per_page = 25
    list_filter_submit = True

    @display(description=_("User"), header=True)
    def payment_user(self, obj):
        """Show user name, email, and initials in a single cell."""
        return [
            obj.user.get_full_name() or obj.user.username,
            obj.user.email,
            obj.user.username[:2].upper(),
        ]

    @display(
        description=_("Status"),
        ordering="status",
        label={
            "pending": "warning",
            "completed": "success",
            "failed": "danger",
        },
    )
    def status_label(self, obj):
        """Render status as a colored badge."""
        return obj.status
