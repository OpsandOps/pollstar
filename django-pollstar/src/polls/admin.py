"""Admin configuration for the polls app using Unfold ModelAdmin.

Uses Unfold's ModelAdmin, @display decorator for colored status labels,
@action decorator with icons and variants, TabularInline for choices,
and django-import-export for CSV/Excel import/export on orders.
"""
from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from django.utils import timezone

from import_export import resources
from import_export.admin import ImportExportModelAdmin
from unfold.admin import ModelAdmin, TabularInline
from unfold.contrib.import_export.forms import (
    ExportForm,
    ImportForm,
    SelectableFieldsExportForm,
)
from unfold.decorators import action, display
from unfold.enums import ActionVariant

from .emails import send_order_notification
from .models import Choice, Order, Question


class ChoiceInline(TabularInline):
    """Inline for Choices displayed on the Question change form."""

    model = Choice
    extra = 3


@admin.register(Question)
class QuestionAdmin(ModelAdmin):
    """Admin for poll questions with fieldsets, inlines, and custom displays."""

    list_display = (
        "question_text",
        "pub_date",
        "published_recently",
    )
    list_filter = ("pub_date",)
    search_fields = ("question_text",)
    list_per_page = 25

    fieldsets = [
        (_("Question"), {"fields": ["question_text"]}),
        (_("Date information"), {"fields": ["pub_date"], "classes": ["collapse"]}),
    ]

    inlines = [ChoiceInline]

    @display(
        description=_("Published recently?"),
        boolean=True,
        ordering="pub_date",
        label=True,
    )
    def published_recently(self, obj):
        return obj.was_published_recently()


@admin.register(Choice)
class ChoiceAdmin(ModelAdmin):
    """Admin for poll choices."""

    list_display = ("choice_text", "question", "votes")
    list_filter = ("question",)
    search_fields = ("choice_text",)
    list_per_page = 25


@admin.action(description=_("Mark selected orders as shipped"))
def update_order_to_shipped(modeladmin, request, queryset):
    """Bulk action: mark orders as shipped and notify users."""
    orders_to_ship = queryset.exclude(status=Order.OrderStatus.SHIPPED)
    orders = list(orders_to_ship)
    orders_to_ship.update(status=Order.OrderStatus.SHIPPED)

    for order in orders:
        send_order_notification(order, "shipped")

    modeladmin.message_user(
        request,
        f"{len(orders)} order(s) marked as shipped and users notified.",
    )


@admin.action(description=_("Mark selected orders as delivered"))
def update_order_to_delivered(modeladmin, request, queryset):
    """Bulk action: mark orders as delivered and notify users."""
    orders_to_deliver = queryset.exclude(status=Order.OrderStatus.DELIVERED)
    orders = list(orders_to_deliver)
    orders_to_deliver.update(status=Order.OrderStatus.DELIVERED)

    for order in orders:
        send_order_notification(order, "delivered")

    modeladmin.message_user(
        request,
        f"{len(orders)} order(s) marked as delivered and users notified.",
    )


class OrderResource(resources.ModelResource):
    """django-import-export resource for the Order model.

    Handles the FK to User by importing/exporting the username,
    so uploaded files reference users by username rather than PK.
    """

    class Meta:
        model = Order
        fields = (
            "id",
            "user__username",
            "status",
            "created_at",
            "updated_at",
        )
        export_order = (
            "id",
            "user__username",
            "status",
            "created_at",
            "updated_at",
        )


@admin.register(Order)
class OrderAdmin(ModelAdmin, ImportExportModelAdmin):
    """Admin for orders with import/export, status badges, and custom actions."""

    resource_class = OrderResource

    list_display = (
        "order_id",
        "user_info",
        "status_label",
        "created_at",
        "updated_at",
    )
    list_filter = ("status",)
    search_fields = ("user__username", "user__email")
    list_per_page = 25
    list_filter_submit = True

    fieldsets = [
        (_("Order"), {"fields": ["user"]}),
        (
            _("Order Metadata"),
            {"fields": ["status", "created_at", "updated_at"], "classes": ["collapse"]},
        ),
    ]

    actions = [update_order_to_shipped, update_order_to_delivered]
    actions_list = ["mark_shipped_row"]
    actions_row = ["duplicate_order"]
    actions_detail = ["send_reminder"]
    actions_list_hide_default = False

    # Unfold-styled import/export forms
    import_form_class = ImportForm
    export_form_class = ExportForm
    export_selectable_fields_form_class = SelectableFieldsExportForm

    @display(description=_("Order"), ordering="id")
    def order_id(self, obj):
        return f"#{obj.id}"

    @display(description=_("User"), header=True)
    def user_info(self, obj):
        return [
            obj.user.get_full_name() or obj.user.username,
            obj.user.email,
            obj.user.username[:2].upper(),
        ]

    @display(
        description=_("Status"),
        ordering="status",
        label={
            Order.OrderStatus.PENDING: "warning",
            Order.OrderStatus.SHIPPED: "info",
            Order.OrderStatus.DELIVERED: "success",
        },
    )
    def status_label(self, obj):
        return obj.status

    @action(
        description=_("Mark shipped"),
        icon="local_shipping",
        variant=ActionVariant.SUCCESS,
    )
    def mark_shipped_row(self, request, object_id):
        """Row action: mark a single order as shipped from the changelist."""
        from django.shortcuts import redirect

        order = Order.objects.get(pk=object_id)
        if order.status != Order.OrderStatus.SHIPPED:
            order.status = Order.OrderStatus.SHIPPED
            order.save()
            send_order_notification(order, "shipped")
            self.message_user(request, f"Order #{order.id} marked as shipped.")
        return redirect(request.META.get("HTTP_REFERER", "/admin/"))

    @action(description=_("Duplicate"), icon="content_copy")
    def duplicate_order(self, request, object_id):
        """Row action: create a copy of an order."""
        from django.shortcuts import redirect

        original = Order.objects.get(pk=object_id)
        Order.objects.create(
            user=original.user,
            status=Order.OrderStatus.PENDING,
            created_at=timezone.now(),
            updated_at=timezone.now(),
        )
        self.message_user(request, f"Order #{original.id} duplicated.")
        return redirect(request.META.get("HTTP_REFERER", "/admin/"))

    @action(description=_("Send reminder"), icon="mail")
    def send_reminder(self, request, object_id):
        """Detail action: send a notification to the order's user."""
        order = Order.objects.get(pk=object_id)
        send_order_notification(order, "updated")
        self.message_user(request, f"Reminder sent to {order.user.username}.")
