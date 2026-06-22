"""Email functions for the accounts app.

All account-related email sending logic lives here, keeping views
focused on HTTP request/response handling.
"""
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string


def send_welcome_email(user, request):
    """Send a welcome email to a newly registered user.

    Sent immediately after registration, before payment checkout.
    Includes a link to complete payment and activate the account.
    Templates live in accounts/templates/accounts/emails/.
    """
    checkout_url = request.build_absolute_uri("/accounts/../payments/checkout/")
    context = {
        "user": user,
        "checkout_url": checkout_url,
    }

    text_content = render_to_string(
        "accounts/emails/welcome.txt", context
    )
    html_content = render_to_string(
        "accounts/emails/welcome.html", context
    )

    msg = EmailMultiAlternatives(
        subject="Welcome to Pollster — Complete Your Registration",
        body=text_content,
        from_email=None,  # uses DEFAULT_FROM_EMAIL from settings
        to=[user.email],
    )
    msg.attach_alternative(html_content, "text/html")
    msg.send()
