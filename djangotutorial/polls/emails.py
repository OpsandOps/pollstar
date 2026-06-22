"""Email functions for the polls app.

All poll-related email sending logic lives here, keeping admin.py
and views focused on their own responsibilities.
"""
from django.core.mail import EmailMultiAlternatives, send_mail
from django.template.loader import render_to_string


def send_order_notification(order, status_label):
    """Send an email notification to the order's user about a status change.

    Reusable for any order status transition (shipped, delivered, etc.).
    Uses send_mail() from django.core.mail with DEFAULT_FROM_EMAIL.
    """
    send_mail(
        subject=f"Your order has been {status_label}",
        message=(
            f"Dear {order.user.username},\n\n"
            f"Your order (ID: {order.id}) has been {status_label}.\n\n"
            f"Thank you for shopping with us!"
        ),
        from_email=None,
        recipient_list=[order.user.email],
        fail_silently=True,
    )


def send_new_poll_admin_alert(question):
    """Notify site admins when a new poll/question is created.

    Sends both a plain text and HTML version using EmailMultiAlternatives.
    Uses the ADMINS setting from settings.py as the recipient list.
    Templates live in polls/templates/polls/emails/.
    """
    from django.conf import settings

    if not settings.ADMINS:
        return

    context = {"question": question}

    text_content = render_to_string(
        "polls/emails/new_poll_alert.txt", context
    )
    html_content = render_to_string(
        "polls/emails/new_poll_alert.html", context
    )

    admin_emails = [email for name, email in settings.ADMINS]

    msg = EmailMultiAlternatives(
        subject=f"[Pollster] New poll created: {question.question_text}",
        body=text_content,
        from_email=None,
        to=admin_emails,
    )
    msg.attach_alternative(html_content, "text/html")
    msg.send()
