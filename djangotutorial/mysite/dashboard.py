"""Dashboard callback for Unfold admin index page.

Provides custom context variables to templates/admin/index.html.
"""


def dashboard_callback(request, context):
    """Inject stats into the admin dashboard template."""
    from polls.models import Question, Order
    from payments.models import Payment
    from django.contrib.auth.models import User

    context.update(
        {
            "total_questions": Question.objects.count(),
            "total_orders": Order.objects.count(),
            "total_payments": Payment.objects.count(),
            "active_users": User.objects.filter(is_active=True).count(),
        }
    )
    return context
