# File-Based Email Backend — Developer Guide

Django's **file-based email backend** writes every outgoing email to a file on
disk instead of connecting to an SMTP server. It is the safest option for local
development when you want a permanent, inspectable record of every email the
project sends without running any external process.

This guide is written against the actual email setup in this project (three apps,
each with their own `emails.py` module).

---

## 1. How It Works

When `EMAIL_BACKEND` is set to `django.core.mail.backends.filebased.EmailBackend`,
Django:

1. Intercepts every call to `send_mail()`, `EmailMultiAlternatives.send()`, or
   any other `django.core.mail` helper.
2. Creates a new `.eml` file in the directory you specify with `EMAIL_FILE_PATH`.
3. Writes the full RFC-2822 email (headers + body) into that file.
4. Never opens a network socket — no SMTP server required.

Each email gets its own uniquely named file, so nothing is ever overwritten.

---

## 2. Configuration

### 2a. Add the settings

Open `mysite/settings.py` and locate the `EMAIL CONFIG` block (around line 143).
Replace the current `EMAIL_BACKEND` line with the two lines below:

```python
# ==================
# EMAIL CONFIG
# ==================

# Development — File-based backend (writes emails to disk)
EMAIL_BACKEND = 'django.core.mail.backends.filebased.EmailBackend'
EMAIL_FILE_PATH = BASE_DIR / 'sent_emails'   # folder will be created automatically

# Keep these as-is; they are used by all three apps
DEFAULT_FROM_EMAIL = 'polling <noreply@polls.com>'
ADMINS = [('Admin', 'polling@polls.com')]
MANAGERS = ADMINS
EMAIL_TIMEOUT = 30
```

> `BASE_DIR` is already defined at the top of `settings.py` as
> `Path(__file__).resolve().parent.parent`, so `EMAIL_FILE_PATH` resolves to
> `djangotutorial/sent_emails/`.

### 2b. Comment out the aiosmtpd lines

The project currently keeps two leftover lines for the local aiosmtpd server.
Because the file backend never connects to a host, they are harmless but
misleading. Comment them out for clarity:

```python
# EMAIL_HOST = 'localhost'   # only needed for smtp / aiosmtpd
# EMAIL_PORT = 8025          # only needed for smtp / aiosmtpd
```

### 2c. Full settings block after the change

```python
# ==================
# EMAIL CONFIG
# ==================
EMAIL_BACKEND = 'django.core.mail.backends.filebased.EmailBackend'
EMAIL_FILE_PATH = BASE_DIR / 'sent_emails'

# EMAIL_HOST = 'localhost'
# EMAIL_PORT = 8025

DEFAULT_FROM_EMAIL = 'polling <noreply@polls.com>'
ADMINS = [('Admin', 'polling@polls.com')]
MANAGERS = ADMINS
EMAIL_TIMEOUT = 30
```

---

## 3. Create the Output Directory

Django creates `sent_emails/` automatically on first send, but you can create it
manually so it is visible in version control (add a `.gitkeep` if needed):

```powershell
New-Item -ItemType Directory -Path djangotutorial\sent_emails -Force
```

To prevent real email files from being committed, add the folder contents to
`.gitignore`:

```
djangotutorial/sent_emails/*.log
```

> Django names the files with a `.log` extension by default.

---

## 4. Emails Sent by This Project

The project sends email from three apps. Every one of them works without any code
change — only the `settings.py` switch above is needed.

### 4a. `accounts/emails.py` — Welcome email

```python
# accounts/emails.py
def send_welcome_email(user, request):
    ...
    msg = EmailMultiAlternatives(
        subject="Welcome to Pollster — Complete Your Registration",
        body=text_content,
        from_email=None,      # → DEFAULT_FROM_EMAIL
        to=[user.email],
    )
    msg.attach_alternative(html_content, "text/html")
    msg.send()                # ← written to sent_emails/ instead of SMTP
```

**Trigger:** Called inside `accounts/views.py` immediately after a user registers.

**Templates used:**
- `accounts/templates/accounts/emails/welcome.txt`
- `accounts/templates/accounts/emails/welcome.html`

---

### 4b. `payments/emails.py` — Payment receipt (async)

```python
# payments/emails.py
async def send_payment_receipt(user, payment, site_url):
    ...
    msg = EmailMultiAlternatives(
        subject=f"Payment Receipt — {payment.get_plan_display()}",
        body=text_content,
        from_email=None,
        to=[user.email],
    )
    msg.attach_alternative(html_content, "text/html")
    await sync_to_async(msg.send)()   # ← still non-blocking; file I/O is fast
```

**Trigger:** Called from the async payment view after a successful checkout.

**Templates used:**
- `payments/templates/payments/emails/payment_receipt.txt`
- `payments/templates/payments/emails/payment_receipt.html`

> The `sync_to_async` wrapper is kept as-is. File writes are so fast that this
> has no downside, and the code stays ready for an SMTP backend without
> modification.

---

### 4c. `polls/emails.py` — New-poll admin alert & order notification

```python
# polls/emails.py — admin alert
def send_new_poll_admin_alert(question):
    admin_emails = [email for name, email in settings.ADMINS]
    msg = EmailMultiAlternatives(
        subject=f"[Pollster] New poll created: {question.question_text}",
        body=text_content,
        from_email=None,
        to=admin_emails,
    )
    msg.attach_alternative(html_content, "text/html")
    msg.send()

# polls/emails.py — order status notification
def send_order_notification(order, status_label):
    send_mail(
        subject=f"Your order has been {status_label}",
        message=...,
        from_email=None,
        recipient_list=[order.user.email],
        fail_silently=True,
    )
```

**Triggers:**
- `send_new_poll_admin_alert` — fired by a Django signal in `polls/signals.py`
  when a new `Question` is saved.
- `send_order_notification` — called from `polls/admin.py` when an order status
  changes.

**Templates used (admin alert only):**
- `polls/templates/polls/emails/new_poll_alert.txt`
- `polls/templates/polls/emails/new_poll_alert.html`

---

## 5. Reading the Email Files

After you trigger any of the three email flows, Django writes one file per
message into `djangotutorial/sent_emails/`.

### List generated files

```powershell
Get-ChildItem djangotutorial\sent_emails
```

### Print a specific file

```powershell
Get-Content djangotutorial\sent_emails\<filename>.log
```

### Example file content

```
Content-Type: multipart/alternative;
 boundary="===============1234567890=="
MIME-Version: 1.0
Subject: Welcome to Pollster — Complete Your Registration
From: polling <noreply@polls.com>
To: alice@example.com
Date: Mon, 22 Jun 2026 10:00:00 -0000
Message-ID: <abc123@localhost>

--===============1234567890==
Content-Type: text/plain; charset="utf-8"
MIME-Version: 1.0
Content-Transfer-Encoding: 7bit

Hi alice,

Thanks for signing up ...
--===============1234567890==
Content-Type: text/html; charset="utf-8"
...
```

The file is a standards-compliant `.eml` / RFC-2822 message. You can open it
in any mail client (Thunderbird, Outlook) by renaming it to `.eml`.

---

## 6. End-to-End Test Walkthrough

Follow these steps to verify every email path in the project.

### Step 1 — Apply the settings change (Section 2)

### Step 2 — Start the dev server

```powershell
cd djangotutorial
python manage.py runserver
```

### Step 3 — Trigger each email

| Email | How to trigger |
|---|---|
| Welcome | Register a new account at `/accounts/register/` |
| Payment receipt | Complete checkout at `/payments/checkout/` |
| New-poll alert | Create a `Question` via Django Admin at `/admin/` |
| Order notification | Change an order status in Django Admin |

### Step 4 — Inspect the output

```powershell
Get-ChildItem djangotutorial\sent_emails
# → one .log file per email sent

Get-Content djangotutorial\sent_emails\<latest_file>.log
```

---

## 7. Switching Back to Another Backend

The `settings.py` comment block already shows the other backends available:

| Backend | Setting | Use case |
|---|---|---|
| File-based | `django.core.mail.backends.filebased.EmailBackend` | Development — inspect on disk |
| Console | `django.core.mail.backends.console.EmailBackend` | Development — print to terminal |
| aiosmtpd (SMTP) | `django.core.mail.backends.smtp.EmailBackend` + `EMAIL_HOST='localhost'`, `EMAIL_PORT=8025` | Local SMTP simulation |
| Gmail (SMTP) | `django.core.mail.backends.smtp.EmailBackend` + Gmail credentials | Production |
| Dummy | `django.core.mail.backends.dummy.EmailBackend` | Unit tests — discards all mail |

To switch, change **only** the `EMAIL_BACKEND` line (and the `EMAIL_HOST` /
`EMAIL_PORT` lines when moving to SMTP). No app code needs to change because all
three `emails.py` modules use the standard `django.core.mail` API.

---

## 8. Common Pitfalls

| Symptom | Cause | Fix |
|---|---|---|
| `FileNotFoundError` on first send | `EMAIL_FILE_PATH` points to a non-existent directory | Django creates it automatically; ensure the parent path is writable, or create manually with `New-Item` |
| Files appear empty | `send()` raised a silent exception | Check `fail_silently=True` in `send_order_notification`; temporarily set it to `False` to surface errors |
| HTML not in file | `attach_alternative` not called | Only `send_mail()` (plain text) is used for order notifications — this is by design |
| Old SMTP errors still appearing | `EMAIL_HOST`/`EMAIL_PORT` still active | These are ignored by the file backend but double-check `EMAIL_BACKEND` is set correctly |
| File backend used in production | Wrong settings file loaded | Confirm `DJANGO_SETTINGS_MODULE` points to the production settings file |
