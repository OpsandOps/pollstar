# Django Email Guide — Pollster Project

A practical, end-to-end guide on using Django's email system inside your Pollster project. Every example is grounded in your existing apps: `polls`, `accounts`, and `payments`.

---

## Table of Contents

1. [How Django Email Works](#1-how-django-email-works)
2. [Configuring Email in settings.py](#2-configuring-email-in-settingspy)
3. [Sending a Simple Email with send_mail()](#3-sending-a-simple-email-with-send_mail)
4. [Sending HTML Email with EmailMultiAlternatives](#4-sending-html-email-with-emailmultialternatives)
5. [Sending Bulk Email with send_mass_mail()](#5-sending-bulk-email-with-send_mass_mail)
6. [Using EmailMessage for Advanced Control](#6-using-emailmessage-for-advanced-control)
7. [Sending Multiple Emails Over One Connection](#7-sending-multiple-emails-over-one-connection)
8. [Notifying Admins with mail_admins()](#8-notifying-admins-with-mail_admins)
9. [Using Templates for Email Content](#9-using-templates-for-email-content)
10. [Scenario: Welcome Email After Registration](#10-scenario-welcome-email-after-registration)
11. [Scenario: Payment Confirmation Email](#11-scenario-payment-confirmation-email)
12. [Scenario: Poll Results Notification](#12-scenario-poll-results-notification)
13. [Scenario: New Poll Created Admin Alert](#13-scenario-new-poll-created-admin-alert)
14. [Testing Email in Development](#14-testing-email-in-development)
15. [Switching to Production SMTP](#15-switching-to-production-smtp)
16. [Security: Preventing Header Injection](#16-security-preventing-header-injection)

---

## 1. How Django Email Works

Django provides lightweight wrappers over Python's `smtplib`. The architecture has three layers:

```
┌─────────────────────┐      ┌──────────────────┐      ┌─────────────────────┐
│   Email Message     │ ────▶│  Email Backend    │ ────▶│  SMTP Server /      │
│   (EmailMessage)    │      │  (Backend class)  │      │  Console / File     │
└─────────────────────┘      └──────────────────┘      └─────────────────────┘
```

- **Message objects** (`EmailMessage`, `EmailMultiAlternatives`) hold the subject, body, recipients, attachments, etc.
- **Backends** handle the actual delivery (SMTP, console, file, memory, dummy).
- **Settings** (`EMAIL_BACKEND`, `EMAIL_HOST`, etc.) configure which backend to use and how to connect.

All email code lives in `django.core.mail`.

---

## 2. Configuring Email in settings.py

Your project already has email settings configured. Here is what each setting does:

```python
# --- Current development config (prints emails to terminal) ---
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

DEFAULT_FROM_EMAIL = 'polling <noreply@tennisclub.com>'
ADMINS = [('Admin', 'polling@polls.com')]
MANAGERS = ADMINS
EMAIL_TIMEOUT = 10
```

| Setting | Purpose |
|---|---|
| `EMAIL_BACKEND` | Which backend class handles delivery |
| `DEFAULT_FROM_EMAIL` | Fallback "From" address when none is specified |
| `ADMINS` | List of `(name, email)` tuples for `mail_admins()` |
| `MANAGERS` | List of `(name, email)` tuples for `mail_managers()` |
| `EMAIL_TIMEOUT` | Seconds before a connection times out |

### Available Backends

| Backend | Use Case |
|---|---|
| `smtp.EmailBackend` | **Production** — sends real emails via SMTP |
| `console.EmailBackend` | **Development** — prints emails to terminal |
| `filebased.EmailBackend` | **Development** — writes emails to files |
| `locmem.EmailBackend` | **Testing** — stores in memory (used by Django test runner) |
| `dummy.EmailBackend` | **Testing** — discards all emails |

---

## 3. Sending a Simple Email with send_mail()

`send_mail()` is the simplest way to send email. It opens a connection, sends one message, and closes the connection.

### Signature

```python
send_mail(
    subject,          # str — email subject line
    message,          # str — plain text body
    from_email,       # str or None (uses DEFAULT_FROM_EMAIL)
    recipient_list,   # list of str — recipient email addresses
    *,
    fail_silently=False,
    auth_user=None,
    auth_password=None,
    connection=None,
    html_message=None,  # if provided, sends multipart (text + html)
)
```

Returns `1` if delivered, `0` if not.

### Example: Notify a user their account is activated

```python
from django.core.mail import send_mail

def notify_account_activated(user):
    send_mail(
        subject="Your Pollster account is now active!",
        message=(
            f"Hi {user.username},\n\n"
            "Your payment has been confirmed and your account is now active.\n"
            "You can start voting on polls right away!\n\n"
            "— The Pollster Team"
        ),
        from_email=None,   # uses DEFAULT_FROM_EMAIL
        recipient_list=[user.email],
        fail_silently=False,
    )
```

### Where to place this in your project

In `payments/views.py`, after the payment succeeds and the user is activated:

```python
# Inside checkout_view, after:
request.user.is_active = True
request.user.save()

# Add:
notify_account_activated(request.user)
```

---

## 4. Sending HTML Email with EmailMultiAlternatives

For rich emails with HTML formatting, use `EmailMultiAlternatives`. You send a plain-text fallback (for accessibility) plus an HTML version.

### Example: Beautiful HTML payment receipt

```python
from django.core.mail import EmailMultiAlternatives

def send_payment_receipt(user, payment):
    # Plain text fallback
    text_content = (
        f"Hi {user.username},\n\n"
        f"Your payment of ${payment.amount} for the {payment.get_plan_display()} plan "
        f"was successful.\n"
        f"Transaction ID: {payment.transaction_id}\n\n"
        "— The Pollster Team"
    )

    # HTML version
    html_content = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <h2 style="color: #6366f1;">Payment Confirmed!</h2>
        <p>Hi <strong>{user.username}</strong>,</p>
        <p>Your payment was successful:</p>
        <table style="width: 100%; border-collapse: collapse;">
            <tr>
                <td style="padding: 8px; border-bottom: 1px solid #eee;">Plan</td>
                <td style="padding: 8px; border-bottom: 1px solid #eee;">
                    <strong>{payment.get_plan_display()}</strong>
                </td>
            </tr>
            <tr>
                <td style="padding: 8px; border-bottom: 1px solid #eee;">Amount</td>
                <td style="padding: 8px; border-bottom: 1px solid #eee;">
                    <strong>${payment.amount}</strong>
                </td>
            </tr>
            <tr>
                <td style="padding: 8px; border-bottom: 1px solid #eee;">Transaction ID</td>
                <td style="padding: 8px; border-bottom: 1px solid #eee;">
                    <code>{payment.transaction_id}</code>
                </td>
            </tr>
            <tr>
                <td style="padding: 8px;">Card</td>
                <td style="padding: 8px;">****{payment.card_last4}</td>
            </tr>
        </table>
        <p style="color: #64748b; font-size: 14px;">
            Thank you for joining Pollster!
        </p>
    </div>
    """

    msg = EmailMultiAlternatives(
        subject="Your Pollster Payment Receipt",
        body=text_content,
        from_email=None,  # uses DEFAULT_FROM_EMAIL
        to=[user.email],
    )
    msg.attach_alternative(html_content, "text/html")
    msg.send()
```

### Key points

- `body` is always plain text (the fallback).
- `attach_alternative(html, "text/html")` adds the HTML version.
- Email clients that support HTML will show the HTML; others fall back to plain text.

---

## 5. Sending Bulk Email with send_mass_mail()

When you need to send **different messages to different recipients**, `send_mass_mail()` is more efficient than calling `send_mail()` multiple times — it opens only **one connection** to the mail server.

### Signature

```python
send_mass_mail(
    datatuple,       # tuple of (subject, message, from_email, recipient_list)
    *,
    fail_silently=False,
    auth_user=None,
    auth_password=None,
    connection=None,
)
```

Returns the number of successfully delivered messages.

### Example: Email all members about a new poll

```python
from django.contrib.auth.models import User
from django.core.mail import send_mass_mail

def announce_new_poll(question):
    members = User.objects.filter(is_active=True).exclude(email='')

    messages = tuple(
        (
            f"New poll: {question.question_text}",
            (
                f"Hi {member.username},\n\n"
                f"A new poll has been posted: \"{question.question_text}\"\n"
                "Head over to Pollster and cast your vote!\n\n"
                "— The Pollster Team"
            ),
            None,                # uses DEFAULT_FROM_EMAIL
            [member.email],
        )
        for member in members
    )

    send_mass_mail(messages, fail_silently=False)
```

### send_mail() vs send_mass_mail()

| Feature | `send_mail()` | `send_mass_mail()` |
|---|---|---|
| Messages per call | 1 | Many |
| SMTP connections opened | 1 per call | 1 for all messages |
| Recipients see each other | Yes (same "To:" field) | No (separate emails) |
| Efficiency | Lower for bulk | Higher for bulk |

---

## 6. Using EmailMessage for Advanced Control

`EmailMessage` gives you full control: BCC, CC, Reply-To, attachments, custom headers.

### Example: Send poll results with a CSV attachment

```python
from django.core.mail import EmailMessage

def send_poll_results_report(question):
    # Build CSV content
    csv_lines = ["Choice,Votes"]
    for choice in question.choice_set.all():
        csv_lines.append(f'"{choice.choice_text}",{choice.votes}')
    csv_content = "\n".join(csv_lines)

    email = EmailMessage(
        subject=f"Results: {question.question_text}",
        body=(
            f"Attached are the results for the poll:\n"
            f"\"{question.question_text}\"\n\n"
            "— The Pollster Team"
        ),
        from_email=None,
        to=["admin@polls.com"],
        bcc=["archive@polls.com"],          # hidden recipients
        reply_to=["support@polls.com"],      # where replies go
        headers={"X-Campaign": "poll-results"},
    )

    # Attach the CSV file
    email.attach("poll_results.csv", csv_content, "text/csv")

    email.send()
```

### Key EmailMessage parameters

| Parameter | Description |
|---|---|
| `subject` | Email subject line |
| `body` | Plain text body |
| `from_email` | Sender address (None = DEFAULT_FROM_EMAIL) |
| `to` | List of "To" recipients |
| `cc` | List of "CC" recipients |
| `bcc` | List of "BCC" recipients (hidden) |
| `reply_to` | List of "Reply-To" addresses |
| `attachments` | List of `(filename, content, mimetype)` or `MIMEPart` |
| `headers` | Dict of extra email headers |
| `connection` | Backend instance for connection reuse |

### Key methods

| Method | Description |
|---|---|
| `.send()` | Send this single message |
| `.attach(filename, content, mimetype)` | Add a file attachment |
| `.attach_file(path)` | Attach a file from disk |
| `.message()` | Get the underlying Python email object |

---

## 7. Sending Multiple Emails Over One Connection

Opening/closing SMTP connections is expensive. Reuse a connection to send many emails efficiently.

### Method 1: send_messages() with a list

```python
from django.core import mail

connection = mail.get_connection()
messages = build_all_notification_emails()  # returns list of EmailMessage
connection.send_messages(messages)
```

### Method 2: Manual open/close (context manager)

```python
from django.core import mail

with mail.get_connection() as connection:
    # Send welcome email
    mail.EmailMessage(
        "Welcome to Pollster!",
        "Thanks for joining.",
        None,
        [user.email],
        connection=connection,
    ).send()

    # Send payment receipt
    mail.EmailMessage(
        "Payment Receipt",
        "Your payment was confirmed.",
        None,
        [user.email],
        connection=connection,
    ).send()
```

The `with` block automatically opens and closes the connection. This is especially useful when sending emails in a loop (e.g., to all members).

---

## 8. Notifying Admins with mail_admins()

Django has shortcuts to email the addresses listed in `ADMINS` and `MANAGERS` settings.

```python
from django.core.mail import mail_admins, mail_managers

# Sends to everyone in settings.ADMINS
mail_admins(
    subject="New poll created",
    message="A new poll was posted: 'What is your favorite language?'",
    fail_silently=True,
)

# Sends to everyone in settings.MANAGERS
mail_managers(
    subject="Daily stats",
    message="Today: 42 votes cast across 6 polls.",
)
```

**Note:** The subject is automatically prefixed with `[Django] ` (controlled by `EMAIL_SUBJECT_PREFIX` setting). The "From" address uses `SERVER_EMAIL` setting.

---

## 9. Using Templates for Email Content

Hard-coding email strings is messy. Use Django templates to render email bodies — both plain text and HTML.

### Step 1: Create email templates

Create a directory for email templates:

```
polls/templates/polls/emails/
├── welcome.txt          # Plain text version
├── welcome.html         # HTML version
├── payment_receipt.txt
├── payment_receipt.html
├── poll_announcement.txt
└── poll_announcement.html
```

### Step 2: Write the template files

**`welcome.txt`** (plain text):
```
Hi {{ user.username }},

Welcome to Pollster! Your account has been activated.

You can now:
- Browse active polls
- Cast your vote
- See real-time results

Happy voting!
— The Pollster Team
```

**`welcome.html`** (HTML):
```html
<!DOCTYPE html>
<html>
<head>
    <style>
        body { font-family: Arial, sans-serif; color: #333; }
        .container { max-width: 600px; margin: 0 auto; padding: 20px; }
        .header { background: #6366f1; color: white; padding: 20px; text-align: center; }
        .content { padding: 20px; background: #f9fafb; }
        .btn { background: #6366f1; color: white; padding: 12px 24px;
               text-decoration: none; border-radius: 8px; display: inline-block; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>Welcome to Pollster!</h1>
        </div>
        <div class="content">
            <p>Hi <strong>{{ user.username }}</strong>,</p>
            <p>Your account has been activated. You're all set to start voting!</p>
            <p style="text-align: center; margin: 30px 0;">
                <a href="{{ site_url }}" class="btn">Browse Polls →</a>
            </p>
            <p>Happy voting!<br>— The Pollster Team</p>
        </div>
    </div>
</body>
</html>
```

### Step 3: Render and send

```python
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

def send_welcome_email(user):
    context = {
        "user": user,
        "site_url": "http://127.0.0.1:8000/polls/",
    }

    # Render both versions from templates
    text_content = render_to_string("polls/emails/welcome.txt", context)
    html_content = render_to_string("polls/emails/welcome.html", context)

    msg = EmailMultiAlternatives(
        subject="Welcome to Pollster!",
        body=text_content,
        from_email=None,
        to=[user.email],
    )
    msg.attach_alternative(html_content, "text/html")
    msg.send()
```

### Why this pattern is powerful

- **Separation of concerns**: Email content lives in templates, not in Python code.
- **Reusability**: Same templates can be rendered in different contexts.
- **Testability**: You can assert template content in tests.
- **Maintainability**: Designers can edit HTML templates without touching views.

---

## 10. Scenario: Welcome Email After Registration

**Trigger**: User registers and completes payment.

**Where to add it**: In `payments/views.py`, inside `checkout_view()`, after the payment succeeds.

### Implementation

```python
# payments/views.py — inside checkout_view, after user activation:

from django.template.loader import render_to_string
from django.core.mail import EmailMultiAlternatives

request.user.is_active = True
request.user.save()

# Send welcome email
context = {
    "user": request.user,
    "plan": payment.get_plan_display(),
    "site_url": request.build_absolute_uri("/polls/"),
}
text_content = render_to_string("polls/emails/welcome.txt", context)
html_content = render_to_string("polls/emails/welcome.html", context)

msg = EmailMultiAlternatives(
    subject="Welcome to Pollster!",
    body=text_content,
    from_email=None,
    to=[request.user.email],
)
msg.attach_alternative(html_content, "text/html")
msg.send()
```

### Email flow diagram

```
User fills registration form
        │
        ▼
  register_view()
  - Creates user (is_active=False)
  - Redirects to /payments/checkout/
        │
        ▼
  checkout_view()
  - User selects plan & pays
  - Payment created (status='completed')
  - User activated (is_active=True)
  - ★ SEND WELCOME EMAIL ★
  - Redirect to /payments/success/
        │
        ▼
  User sees success page
  User receives email in inbox
```

---

## 11. Scenario: Payment Confirmation Email

**Trigger**: Payment is successfully processed.

**What to send**: A receipt with plan name, amount, transaction ID, and card last 4 digits.

### Implementation

```python
def send_payment_confirmation(user, payment):
    context = {
        "user": user,
        "payment": payment,
    }
    text_content = render_to_string("polls/emails/payment_receipt.txt", context)
    html_content = render_to_string("polls/emails/payment_receipt.html", context)

    msg = EmailMultiAlternatives(
        subject=f"Payment Receipt — {payment.get_plan_display()}",
        body=text_content,
        from_email=None,
        to=[user.email],
    )
    msg.attach_alternative(html_content, "text/html")
    msg.send()
```

### Template: `payment_receipt.txt`

```
Hi {{ user.username }},

Your payment has been confirmed!

  Plan:          {{ payment.get_plan_display }}
  Amount:        ${{ payment.amount }}
  Transaction:   {{ payment.transaction_id }}
  Card:          ****{{ payment.card_last4 }}
  Date:          {{ payment.created_at|date:"F j, Y" }}

Thank you for your purchase!
— The Pollster Team
```

---

## 12. Scenario: Poll Results Notification

**Trigger**: A poll reaches a vote threshold, or periodically via a management command.

### Example: Notify the poll creator (or admin) when voting closes

```python
from django.core.mail import send_mail

def notify_poll_closed(question):
    total_votes = sum(c.votes for c in question.choice_set.all())
    winning_choice = question.choice_set.order_by("-votes").first()

    send_mail(
        subject=f"Poll closed: {question.question_text}",
        message=(
            f"The poll \"{question.question_text}\" has ended.\n\n"
            f"Total votes: {total_votes}\n"
            f"Winner: {winning_choice.choice_text} ({winning_choice.votes} votes)\n\n"
            "View full results on the site.\n"
            "— The Pollster Team"
        ),
        from_email=None,
        recipient_list=["admin@polls.com"],
        fail_silently=True,
    )
```

### Example: Mass-email all voters the results

```python
from django.core.mail import send_mass_mail

def email_results_to_voters(question, voter_emails):
    total_votes = sum(c.votes for c in question.choice_set.all())

    results_text = "\n".join(
        f"  - {c.choice_text}: {c.votes} votes ({c.votes * 100 // total_votes}%)"
        for c in question.choice_set.order_by("-votes")
    )

    messages = tuple(
        (
            f"Results are in: {question.question_text}",
            (
                f"Hi,\n\n"
                f"The results for \"{question.question_text}\" are here!\n\n"
                f"{results_text}\n\n"
                f"Total votes: {total_votes}\n\n"
                "— The Pollster Team"
            ),
            None,
            [email],
        )
        for email in voter_emails
    )

    send_mass_mail(messages, fail_silently=True)
```

---

## 13. Scenario: New Poll Created Admin Alert

**Trigger**: A new `Question` is saved to the database.

### Option A: Using Django signals

```python
# polls/signals.py
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.mail import mail_admins

from .models import Question


@receiver(post_save, sender=Question)
def notify_admins_new_poll(sender, instance, created, **kwargs):
    if created:
        mail_admins(
            subject=f"New poll created: {instance.question_text}",
            message=(
                f"A new poll has been created:\n\n"
                f"  Question: {instance.question_text}\n"
                f"  Published: {instance.pub_date}\n"
                f"  Recent: {instance.was_published_recently()}\n\n"
                f"Review it in the admin panel."
            ),
            fail_silently=True,
        )
```

Then register the signal in `polls/apps.py`:

```python
# polls/apps.py
from django.apps import AppConfig


class PollsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "polls"

    def ready(self):
        import polls.signals  # noqa: F401
```

### Option B: Using mail_admins directly in the view

If you prefer not to use signals, call `mail_admins()` directly wherever a `Question` is created.

---

## 14. Testing Email in Development

### Console Backend (current config)

Your project currently uses the **console backend**:

```python
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
```

When any email is sent, it prints the full email (headers + body) to your terminal instead of sending it. Example output:

```
Content-Type: text/plain; charset="utf-8"
MIME-Version: 1.0
Content-Transfer-Encoding: 7bit
Subject: Welcome to Pollster!
From: polling <noreply@tennisclub.com>
To: alice@example.com
Date: Mon, 15 Jun 2026 12:00:00 -0000
Message-ID: <...>

Hi alice,

Welcome to Pollster! Your account has been activated.
...
```

### File Backend (inspect emails as files)

```python
EMAIL_BACKEND = 'django.core.mail.backends.filebased.EmailBackend'
EMAIL_FILE_PATH = BASE_DIR / 'sent_emails'
```

Each email session creates a new file in the `sent_emails/` directory. Open them in any text editor.

### In-Memory Backend (for unit tests)

Django's test runner automatically switches to `locmem`. In your tests:

```python
from django.core import mail
from django.test import TestCase


class EmailTests(TestCase):
    def test_welcome_email_sent(self):
        # ... trigger the action that sends the email ...

        # Check the outbox
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].subject, "Welcome to Pollster!")
        self.assertEqual(mail.outbox[0].to, ["alice@example.com"])
        self.assertIn("activated", mail.outbox[0].body)
```

### Using aiosmtpd (local SMTP server)

For a more realistic test, run a local SMTP server that displays emails:

```bash
pip install "aiosmtpd>=1.4.5"
python -m aiosmtpd -n -l localhost:8025
```

Then in settings:

```python
EMAIL_HOST = 'localhost'
EMAIL_PORT = 8025
```

---

## 15. Switching to Production SMTP

When you're ready to send real emails, switch to the SMTP backend.

### Gmail SMTP Example

```python
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'your-email@gmail.com'
EMAIL_HOST_PASSWORD = 'your-app-password'   # NOT your regular password
DEFAULT_FROM_EMAIL = 'Pollster <your-email@gmail.com>'
```

**Important**: Gmail requires an "App Password" (not your regular password). Generate one at:
Google Account → Security → 2-Step Verification → App Passwords.

### Other SMTP Providers

| Provider | Host | Port | Encryption |
|---|---|---|---|
| Gmail | `smtp.gmail.com` | 587 | TLS |
| Mailgun | `smtp.mailgun.org` | 587 | TLS |
| SendGrid | `smtp.sendgrid.net` | 587 | TLS |
| Amazon SES | `email-smtp.us-east-1.amazonaws.com` | 587 | TLS |
| Outlook | `smtp-mail.outlook.com` | 587 | TLS |

### SSL vs TLS

```python
# TLS (port 587) — most common
EMAIL_USE_TLS = True
EMAIL_USE_SSL = False

# SSL (port 465)
EMAIL_USE_TLS = False
EMAIL_USE_SSL = True
```

Never set both to `True`.

### Environment Variables (recommended for production)

Never hard-code credentials in `settings.py`. Use environment variables:

```python
import os

EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = os.environ.get('EMAIL_HOST', 'smtp.gmail.com')
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', 587))
EMAIL_USE_TLS = os.environ.get('EMAIL_USE_TLS', 'True') == 'True'
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD')
DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL', 'Pollster <noreply@example.com>')
```

---

## 16. Security: Preventing Header Injection

Header injection is when an attacker inserts newline characters into email fields (subject, from, to) to add fake headers or redirect emails.

### How Django protects you

Django **automatically** prevents header injection. If any header value (`subject`, `from_email`, or `recipient_list`) contains a newline (`\n`, `\r`, or `\r\n`), Django raises a `ValueError` and **will not send the email**.

```python
from django.core.mail import send_mail

# This raises ValueError:
send_mail(
    "Subject\nFake-Header: injected",  # ← newline in subject
    "Body",
    "from@example.com",
    ["to@example.com"],
)
```

### Best practices

1. **Never trust user input** for email headers. Always validate or sanitize.
2. **Use forms** to validate email fields before passing to `send_mail()`.
3. **Catch ValueError** if there's any chance of bad input:

```python
from django.core.mail import send_mail

def contact_view(request):
    subject = request.POST.get("subject", "")
    message = request.POST.get("message", "")
    from_email = request.POST.get("from_email", "")

    if subject and message and from_email:
        try:
            send_mail(subject, message, from_email, ["admin@example.com"])
        except ValueError:
            return HttpResponse("Invalid email header found.")
        return HttpResponseRedirect("/contact/thanks/")
    return HttpResponse("Please fill in all fields.")
```

---

## Quick Reference Card

| Task | Function/Class |
|---|---|
| Send one plain email | `send_mail()` |
| Send one HTML email | `EmailMultiAlternatives` + `attach_alternative()` |
| Send many different emails | `send_mass_mail()` |
| Attach a file | `EmailMessage.attach()` or `attach_file()` |
| BCC / CC / Reply-To | `EmailMessage` constructor params |
| Email site admins | `mail_admins()` |
| Email site managers | `mail_managers()` |
| Reuse SMTP connection | `mail.get_connection()` as context manager |
| Dev: print to terminal | `console.EmailBackend` |
| Dev: save to files | `filebased.EmailBackend` |
| Test: in-memory outbox | `locmem.EmailBackend` (auto in tests) |
| Production: real email | `smtp.EmailBackend` |
| Render email templates | `render_to_string()` from `django.template.loader` |

---

## Suggested Integration Points in Your Project

| Event | App | Email Action |
|---|---|---|
| User registers | `accounts` | — (redirect to payment first) |
| Payment succeeds | `payments` | Send welcome + receipt email |
| New poll created | `polls` | Alert admin via `mail_admins()` |
| Poll closes / reaches threshold | `polls` | Send results to voters |
| Admin needs notification | any | `mail_admins()` / `mail_managers()` |
| Periodic digest | management command | `send_mass_mail()` to all members |
