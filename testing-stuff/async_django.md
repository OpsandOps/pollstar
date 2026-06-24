# Async Django: From Zero to Production-Ready Async Views

A step-by-step guide to writing asynchronous views in Django, progressing from
the simplest concepts to the full payment checkout flow used in this project's
`payments` app.

All code examples reference the actual models, views, forms, and email
functions in `djangotutorial/payments/`.

---

## Table of Contents

- [Part 1 — Foundations](#part-1--foundations)
  - [1.1 What Is Async Django?](#11-what-is-async-django)
  - [1.2 ASGI vs WSGI](#12-asgi-vs-wsgi)
  - [1.3 The Event Loop in 60 Seconds](#13-the-event-loop-in-60-seconds)
  - [1.4 `sync_to_async` and `async_to_sync`](#14-sync_to_async-and-async_to_sync)
- [Part 2 — First Async Views](#part-2--first-async-views)
  - [2.1 The Simplest Async View](#21-the-simplest-async-view)
  - [2.2 Converting to a Class-Based Async View](#22-converting-to-a-class-based-async-view)
  - [2.3 URL Routing for Async Views](#23-url-routing-for-async-views)
- [Part 3 — Common Pitfalls](#part-3--common-pitfalls)
  - [3.1 Why `LoginRequiredMixin` Breaks Async Views](#31-why-loginrequiredmixin-breaks-async-views)
  - [3.2 The `SimpleLazyObject` Problem (`request.user`)](#32-the-simplelazyobject-problem-requestuser)
  - [3.3 Template Rendering Is Synchronous](#33-template-rendering-is-synchronous)
- [Part 4 — Async ORM Operations](#part-4--async-orm-operations)
  - [4.1 Database Reads](#41-database-reads)
  - [4.2 Database Writes](#42-database-writes)
  - [4.3 Why NOT to Use `afirst()` / `aget()` in Django 6.0](#43-why-not-to-use-afirst--aget-in-django-60)
  - [4.4 Form Validation](#44-form-validation)
- [Part 5 — The Payments App: Full Walkthrough](#part-5--the-payments-app-full-walkthrough)
  - [5.1 The Payment Model](#51-the-payment-model)
  - [5.2 The Payment Form](#52-the-payment-form)
  - [5.3 The Async Email Function](#53-the-async-email-function)
  - [5.4 `CheckoutView` — GET Handler (Line by Line)](#54-checkoutview--get-handler-line-by-line)
  - [5.5 `CheckoutView` — POST Handler (Line by Line)](#55-checkoutview--post-handler-line-by-line)
  - [5.6 `PaymentSuccessView` — Read-Only Async](#56-paymentsuccessview--read-only-async)
  - [5.7 `PaymentFailureView` — Minimal Async](#57-paymentfailureview--minimal-async)
  - [5.8 URL Configuration](#58-url-configuration)
- [Part 6 — Quick Reference](#part-6--quick-reference)
  - [6.1 Decision Table: Wrap or Not?](#61-decision-table-wrap-or-not)
  - [6.2 Common Errors and Fixes](#62-common-errors-and-fixes)
  - [6.3 The `_get_user` Helper — Why It Exists](#63-the-_get_user-helper--why-it-exists)

---

## Part 1 — Foundations

### 1.1 What Is Async Django?

Starting with Django 3.1, views can be declared `async def`. Django 4.0+
added async ORM methods, middleware, and routing. Django 5.0+ continued
expanding async support, and Django 6.0 further refined it.

**Why go async?**

In a traditional (sync/WGI) Django app, each request occupies one worker
thread for its entire lifetime. If that thread spends 200 ms waiting for a
database query or an SMTP connection, no other request can use that thread.

With async (ASGI) Django, a single event loop can handle thousands of
concurrent connections. When a view `await`s an I/O operation, the event
loop **suspends** that coroutine and picks up another pending request.
When the I/O completes, the original coroutine resumes.

```
Sync (WSGI):      [req A: |--DB wait--|--render--|]  [req B: |--DB--|--render--|]
                  ← thread blocked during DB wait →

Async (ASGI):     [req A: |--suspend--|--resume--|--render--|]
                  [req B:   |--DB--|--render--|]    ← runs while A is suspended
```

**When async helps most:**

- Slow external I/O (SMTP email, third-party APIs, webhooks)
- Many concurrent lightweight requests
- Long-polling / WebSocket connections

**When async does NOT help:**

- CPU-bound work (image processing, heavy computation)
- Your database driver is synchronous (most are)
- You're on a small deployment where 1-2 workers is enough

---

### 1.2 ASGI vs WSGI

| Aspect | WSGI (sync) | ASGI (async) |
|--------|-------------|--------------|
| Server | `gunicorn`, `uWSGI` | `uvicorn`, `daphne`, `hypercorn` |
| Protocol | request → response | request → response + WebSockets |
| Concurrency model | One thread per request | One event loop, many coroutines |
| `manage.py runserver` | Uses WSGI handler | Auto-detects ASGI if available |
| Settings file | `wsgi.py` | `asgi.py` |

Django ships both `mysite/wsgi.py` and `mysite/asgi.py`. The development
server (`runserver`) will use ASGI if `asgi.py` exists and is importable.

You do **not** need to change any settings to use async views — Django
automatically detects `async def` views and runs them on the event loop.

---

### 1.3 The Event Loop in 60 Seconds

Python's `asyncio` provides an **event loop** — a single-threaded scheduler
that manages coroutines.

```python
import asyncio

async def fetch_data():
    await asyncio.sleep(1)      # non-blocking sleep
    return {"status": "ok"}

async def main():
    # Both run "concurrently" — total time ~1s, not ~2s
    result1, result2 = await asyncio.gather(
        fetch_data(),
        fetch_data(),
    )

asyncio.run(main())
```

Key concepts:

| Keyword | Meaning |
|---------|---------|
| `async def` | Declares a **coroutine function**. Calling it returns a coroutine object (does not run yet). |
| `await` | Pauses the current coroutine until the awaited coroutine completes. Control returns to the event loop. |
| `asyncio.gather()` | Runs multiple coroutines concurrently. |

**In Django, you never call `asyncio.run()` yourself.** Django's ASGI
handler manages the event loop. You just write `async def view(request)`
and `await` inside it.

---

### 1.4 `sync_to_async` and `async_to_sync`

Django's ORM, template engine, and session framework are **synchronous**.
Calling them directly from an async view would block the event loop.

The `asgiref` library (bundled with Django) provides two bridge functions:

#### `sync_to_async`

Runs a **sync** function in a **thread pool** so the event loop isn't blocked.

```python
from asgiref.sync import sync_to_async

# Sync function (blocks the thread)
def get_payment(payment_id):
    return Payment.objects.get(id=payment_id)

# Called from async context
payment = await sync_to_async(get_payment)(payment_id)
#                              ^^^^^^^^^^^^  ^^^^^^^^^^^
#                              sync function  arguments
```

**How it works under the hood:**

1. `sync_to_async(get_payment)` returns a coroutine wrapper.
2. When you `await` it, the wrapper submits `get_payment(payment_id)` to a
   thread pool.
3. The event loop is free to handle other requests while the thread executes.
4. When the thread finishes, the result is returned to your coroutine.

#### `async_to_sync`

Runs an **async** function from a **sync** context (the reverse). Useful
when calling async code from signals, management commands, or tests.

```python
from asgiref.sync import async_to_sync

# From a sync context (e.g., a signal handler):
async_to_sync(send_payment_receipt)(user, payment, site_url)
```

You will use `sync_to_async` far more often than `async_to_sync`.

---

## Part 2 — First Async Views

### 2.1 The Simplest Async View

The most minimal async view — no database, no forms, no external I/O:

```python
# payments/views.py
from django.http import HttpResponse

async def ping(request):
    return HttpResponse("pong")
```

That's it. Django sees `async def` and runs it on the event loop. There's
nothing to `await` because `HttpResponse` construction is pure Python
(no I/O).

**When to use `async def` even without `await`:** When you know the view
will later gain async I/O (database, email, API calls), starting with
`async def` saves a refactor later.

---

### 2.2 Converting to a Class-Based Async View

Function-based views (FBVs) are fine, but class-based views (CBVs) give
you inheritance, mixins, and method-based dispatch (GET/POST/etc.).

**Sync CBV (before):**

```python
from django.views import View
from django.shortcuts import render

class CheckoutView(View):
    def get(self, request):
        form = PaymentForm()
        return render(request, 'payments/checkout.html', {'form': form})
```

**Async CBV (after):**

```python
from django.views import View
from asgiref.sync import sync_to_async

class CheckoutView(View):
    async def get(self, request):
        form = PaymentForm()                          # sync — fast, no DB
        return await sync_to_async(self._render)(     # sync → wrap it
            request, form
        )

    def _render(self, request, form):
        from django.shortcuts import render
        return render(request, 'payments/checkout.html', {'form': form})
```

Key changes:

1. `def get` → `async def get`
2. `render()` is synchronous → wrapped in `sync_to_async`
3. A private `_render()` helper keeps the view method clean

> **Why wrap `render()`?** Django's template engine reads files and
> processes template tags synchronously. In a high-traffic app, a complex
> template can take 10-50 ms — long enough to matter on the event loop.

---

### 2.3 URL Routing for Async Views

URL routing is **identical** for sync and async views. You use `.as_view()`
for CBVs and the function reference for FBVs.

```python
# payments/urls.py
from django.urls import path
from . import views

app_name = "payments"

urlpatterns = [
    path("checkout/", views.CheckoutView.as_view(), name="checkout"),
    path("success/<uuid:payment_id>/", views.PaymentSuccessView.as_view(), name="success"),
    path("failure/", views.PaymentFailureView.as_view(), name="failure"),
]
```

Django internally checks whether the view callable is a coroutine function
and handles it accordingly. No special URL configuration is needed.

---

## Part 3 — Common Pitfalls

### 3.1 Why `LoginRequiredMixin` Breaks Async Views

The instinct is to use `LoginRequiredMixin` to protect async views:

```python
# BROKEN — will crash at runtime
from django.contrib.auth.mixins import LoginRequiredMixin

class CheckoutView(LoginRequiredMixin, View):
    async def get(self, request):
        ...
```

**What happens:** `LoginRequiredMixin.handle_no_permission()` returns an
`HttpResponseRedirect` (a sync response object). Django's async view
dispatcher tries to `await` the return value of the view method. You get:

```
TypeError: object HttpResponseRedirect can't be used in 'await' expression
```

**The fix:** Remove `LoginRequiredMixin`. Do the auth check manually inside
the async handler:

```python
# CORRECT — manual auth check in async context
from django.conf import settings
from django.shortcuts import redirect

class CheckoutView(View):
    async def get(self, request):
        user = await sync_to_async(_get_user)(request)
        if not user.is_authenticated:
            return redirect(settings.LOGIN_URL)
        ...
```

The `redirect()` function returns an `HttpResponseRedirect`, but because
it's returned directly from the async view (not awaited), Django handles
it correctly. The issue only arises when a **mixin's method** returns the
redirect and Django tries to await it.

---

### 3.2 The `SimpleLazyObject` Problem (`request.user`)

This is the most subtle and common async bug in Django.

**The setup:**

```python
# BROKEN — SynchronousOnlyOperation
class CheckoutView(View):
    async def get(self, request):
        if not request.user.is_authenticated:    # BOOM
            return redirect(settings.LOGIN_URL)
```

**What's happening behind the scenes:**

1. `request.user` is a `SimpleLazyObject` — a wrapper that **defers** the
   database lookup until you access an attribute.
2. When you write `request.user`, **no database query happens yet**. You
   just get the lazy wrapper.
3. When you access `.is_authenticated`, the lazy object calls `_setup()`,
   which queries the database for the user.
4. That database query is synchronous. Django detects you're in an async
   context and raises:

```
SynchronousOnlyOperation: You cannot call this from an async context -
use a thread or sync_to_async.
```

**First attempt (still broken):**

```python
# STILL BROKEN — returns the lazy object WITHOUT resolving it
user = await sync_to_async(lambda: request.user)()
if not user.is_authenticated:    # BOOM — resolution happens HERE, in async
    ...
```

The lambda returns the `SimpleLazyObject` but never touches any attribute,
so `_setup()` never fires inside the thread. The lazy object is returned
to the async context, and the first attribute access triggers the DB query
there.

**Correct fix — force resolution inside the thread:**

```python
# CORRECT — touch an attribute inside sync_to_async
def _get_user(request):
    """Resolve request.user fully inside a sync thread."""
    user = request.user
    _ = user.is_authenticated     # forces _setup() → DB query runs in thread
    return user                   # returned user is fully resolved

# In the async view:
user = await sync_to_async(_get_user)(request)
if not user.is_authenticated:     # now safe — already resolved, no DB hit
    return redirect(settings.LOGIN_URL)
```

**Why this works:** By accessing `.is_authenticated` **inside** the
`sync_to_async` thread, the database lookup happens in that thread. The
returned `user` object is a fully-resolved `User` instance, not a lazy
wrapper. Accessing attributes on it in the async context is safe because
no further database queries are needed.

> **Rule of thumb:** Any time you need `request.user` in an async view,
> always use the `_get_user` helper. Never access `request.user` directly.

---

### 3.3 Template Rendering Is Synchronous

Django's template engine (`DjangoTemplates` backend) is fully synchronous.
`render()` does three things, all synchronous:

1. Loads the template file from disk
2. Renders the template with context (iterating tags, filters, etc.)
3. Wraps the result in an `HttpResponse`

```python
# BROKEN — render() blocks the event loop
async def get(self, request):
    return render(request, 'payments/checkout.html', {'form': form})
```

**Fix — wrap in `sync_to_async`:**

```python
# CORRECT
async def get(self, request):
    return await sync_to_async(render)(
        request, 'payments/checkout.html', {'form': form}
    )
```

Or use a private helper method (cleaner for repeated calls):

```python
class CheckoutView(View):
    template_name = 'payments/checkout.html'

    async def get(self, request):
        form = PaymentForm()
        return await sync_to_async(self._render)(request, form, PLAN_PRICES)

    def _render(self, request, form, plan_prices):
        from django.shortcuts import render
        return render(request, self.template_name, {
            'form': form,
            'plan_prices': plan_prices,
        })
```

> **Note:** `render_to_string()` (used in email templates) IS safe to call
> directly in async context because Django internally wraps it. However,
> `render()` (which builds an `HttpResponse`) is NOT — always wrap it.

---

## Part 4 — Async ORM Operations

### 4.1 Database Reads

Django's ORM is synchronous. Every `.get()`, `.filter()`, `.first()`,
`.all()` call opens a database connection and blocks until the query
returns.

**Pattern 1 — Single object lookup with `.get()`:**

```python
# Sync version:
payment = Payment.objects.get(id=payment_id, user=user)

# Async version:
payment = await sync_to_async(Payment.objects.get)(
    id=payment_id, user=user
)
```

`sync_to_async(Payment.objects.get)` wraps the **bound method**. When you
`await` it, Django runs `.get(id=..., user=...)` in a thread pool.

**Pattern 2 — Filtered query with `.first()`:**

```python
# Sync version:
existing = Payment.objects.filter(user=user, status='completed').first()

# Async version — use a lambda to capture the full expression:
existing = await sync_to_async(
    lambda: Payment.objects.filter(
        user=user, status='completed'
    ).first()
)()
```

> **Why a lambda?** `sync_to_async` wraps a callable. If you wrote
> `sync_to_async(Payment.objects.filter(...).first)` you'd execute the
> `.filter()` call immediately (in the async context) before passing it.
> The lambda defers the entire expression into the thread.

**Pattern 3 — Queryset iteration:**

```python
# Sync version:
payments = Payment.objects.filter(user=user)
for p in payments:
    print(p.amount)

# Async version — materialize the queryset inside the thread:
def get_user_payments(user):
    return list(Payment.objects.filter(user=user))

payments = await sync_to_async(get_user_payments)(user)
for p in payments:           # safe — already a list, no DB access
    print(p.amount)
```

---

### 4.2 Database Writes

All write operations — `.save()`, `.create()`, `.update()`, `.delete()` —
are synchronous and must be wrapped.

**Creating a record:**

```python
# Sync version:
payment = Payment.objects.create(
    user=user,
    plan='basic',
    amount=9.99,
    status='completed',
    card_last4='1234',
    transaction_id='TXN-ABC123',
)

# Async version:
payment = await sync_to_async(Payment.objects.create)(
    user=user,
    plan='basic',
    amount=9.99,
    status='completed',
    card_last4='1234',
    transaction_id='TXN-ABC123',
)
```

**Saving an existing record:**

```python
# Sync version:
user.is_active = True
user.save()

# Async version:
user.is_active = True
await sync_to_async(user.save)()
```

**Bulk update:**

```python
# Sync version:
Payment.objects.filter(user=user).update(status='completed')

# Async version:
await sync_to_async(
    lambda: Payment.objects.filter(user=user).update(status='completed')
)()
```

---

### 4.3 Why NOT to Use `afirst()` / `aget()` in Django 6.0

Django 4.0+ introduced async queryset methods: `.afirst()`, `.aget()`,
`.acreate()`, etc. In theory, these are the "proper" async way to query
the ORM.

**In practice (Django 6.0), they can break with `TypeError`:**

```python
# MAY CRASH in Django 6.0
existing = await Payment.objects.filter(
    user=user, status='completed'
).afirst()
```

**The error:**

```
TypeError: object method can't be used in 'await' expression
```

**Why it happens:** When you chain `await QuerySet.filter(...).afirst()`,
Python's `await` precedence can cause it to try awaiting the intermediate
result of `.filter(...)` rather than the coroutine returned by `.afirst()`.
The exact behavior depends on how the expression is parsed.

**The safe pattern — always use `sync_to_async` with sync methods:**

```python
# ALWAYS WORKS
existing = await sync_to_async(
    lambda: Payment.objects.filter(
        user=user, status='completed'
    ).first()
)()

# ALWAYS WORKS for single-object lookups:
payment = await sync_to_async(Payment.objects.get)(
    id=payment_id, user=user
)
```

> **Recommendation:** Until the `afirst()`/`aget()` precedence issue is
> fully resolved, use `sync_to_async` with `.first()` and `.get()`
> exclusively. The performance difference is negligible — both approaches
> use a thread pool internally.

---

### 4.4 Form Validation

`form.is_valid()` runs all field validators, which may access the database
(for `ModelChoiceField`, unique checks, etc.). It's synchronous.

```python
# BROKEN — is_valid() may hit the DB synchronously
async def post(self, request):
    form = PaymentForm(request.POST)
    if not form.is_valid():       # SynchronousOnlyOperation
        ...

# CORRECT — wrap is_valid() in sync_to_async
async def post(self, request):
    form = PaymentForm(request.POST)
    if not await sync_to_async(form.is_valid)():
        return await sync_to_async(self._render)(request, form, PLAN_PRICES)
    ...
```

**Form construction** (`PaymentForm()` or `PaymentForm(request.POST)`) is
usually safe without wrapping — it doesn't hit the database. Only
`is_valid()` and `save()` need wrapping.

---

## Part 5 — The Payments App: Full Walkthrough

This section walks through every line of the actual `payments` app views,
explaining the async patterns used.

### 5.1 The Payment Model

```python
# payments/models.py
import uuid
from django.conf import settings
from django.db import models

class Payment(models.Model):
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
```

Key things to note for async:

- `user` is a `OneToOneField` — accessing `payment.user` triggers a lazy
  DB query. If you need it in async, fetch it eagerly or wrap the access.
- `UUIDField` primary key means URL kwargs use `<uuid:payment_id>`.
- `auto_now_add` and `auto_now` are set during `.save()` (sync), so they
  work fine inside `sync_to_async`.

---

### 5.2 The Payment Form

```python
# payments/forms.py
from django import forms
from .models import Payment

class PaymentForm(forms.Form):
    plan = forms.ChoiceField(choices=Payment.PLAN_CHOICES, ...)
    card_name = forms.CharField(max_length=100, ...)
    card_number = forms.CharField(max_length=16, min_length=16, ...)
    card_expiry = forms.CharField(max_length=5, min_length=5, ...)
    card_cvc = forms.CharField(max_length=4, min_length=3, ...)

    def clean_card_number(self):
        number = self.cleaned_data['card_number'].replace(' ', '')
        if not number.isdigit():
            raise forms.ValidationError('Card number must contain only digits.')
        return number

    def clean_card_expiry(self):
        ...
```

This is a plain `forms.Form` (not `ModelForm`), so construction is
database-free. The `clean_*` methods are pure Python. The only async
concern is `is_valid()` — wrap it in `sync_to_async` as a safety habit,
even though this particular form doesn't hit the DB.

---

### 5.3 The Async Email Function

```python
# payments/emails.py
from asgiref.sync import sync_to_async
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

async def send_payment_receipt(user, payment, site_url):
    """Send a payment receipt email asynchronously.

    - render_to_string() works natively in async (Django wraps it internally).
    - msg.send() opens a blocking SMTP connection — MUST be wrapped.
    """
    context = {
        "payment": payment,
        "site_url": site_url,
    }

    text_content = render_to_string(
        "payments/emails/payment_receipt.txt", context
    )
    html_content = render_to_string(
        "payments/emails/payment_receipt.html", context
    )

    msg = EmailMultiAlternatives(
        subject=f"Payment Receipt — {payment.get_plan_display()}",
        body=text_content,
        from_email=None,
        to=[user.email],
    )
    msg.attach_alternative(html_content, "text/html")

    # send() opens a blocking SMTP connection — run it off the event loop
    await sync_to_async(msg.send)()
```

**Why this is `async def` (not just sync wrapped in sync_to_async):**

1. `render_to_string()` is safe in async — Django handles it internally.
   Making the function `async` lets us call it directly without wrapping.
2. `msg.send()` is the only truly blocking call — we wrap just that part.
3. The view can `await send_payment_receipt(...)` directly, which is
   cleaner than `await sync_to_async(send_payment_receipt_sync)(...)`.

**The SMTP connection is the slowest part** — it can take 1-5 seconds
depending on the mail server. By wrapping only `msg.send()`, the template
rendering happens on the event loop (fast), and only the network I/O is
offloaded to a thread.

---

### 5.4 `CheckoutView` — GET Handler (Line by Line)

```python
# payments/views.py — CheckoutView.get()

async def get(self, request):
```

The view is `async def` — Django routes it through the ASGI handler.

#### Step 1: Resolve the user

```python
    user = await sync_to_async(_get_user)(request)
```

**What happens:**

1. `sync_to_async(_get_user)` creates a coroutine wrapper around the
   sync `_get_user` function.
2. `await` suspends the view coroutine and submits `_get_user(request)`
   to the thread pool.
3. Inside the thread, `_get_user` accesses `request.user` (gets the lazy
   wrapper), then touches `.is_authenticated` to force the DB lookup.
4. The fully-resolved `User` object is returned to the async context.

**Why not `sync_to_async(lambda: request.user)()`?** Because that returns
the `SimpleLazyObject` without resolving it. The DB query would fire later
(in the async context) when you access `.is_authenticated`, raising
`SynchronousOnlyOperation`. See [§3.2](#32-the-simplelazyobject-problem-requestuser).

#### Step 2: Auth check

```python
    if not user.is_authenticated:
        return redirect(settings.LOGIN_URL)
```

`user.is_authenticated` is now safe — the user is fully resolved. `redirect()`
returns an `HttpResponseRedirect` synchronously. This is fine because we're
**returning** it, not **awaiting** it.

#### Step 3: Check for existing payment

```python
    existing = await sync_to_async(
        lambda: Payment.objects.filter(
            user=user, status='completed'
        ).first()
    )()
```

**Why a lambda?** The expression `Payment.objects.filter(...).first()` is a
chain of method calls. If we wrote `sync_to_async(Payment.objects.filter(...).first)`,
the `.filter()` call would execute immediately in the async context (before
the thread is spawned). The lambda defers the entire expression into the
thread.

**Why `.first()` not `.afirst()`?** See [§4.3](#43-why-not-to-use-afirst--aget-in-django-60) —
`afirst()` can cause `TypeError` in Django 6.0 due to `await` precedence.

#### Step 4: Redirect if already paid

```python
    if existing:
        return redirect('payments:success', payment_id=existing.id)
```

`existing.id` is safe — the `Payment` object was fully materialized inside
the thread (`.first()` returned a model instance, not a lazy queryset).

#### Step 5: Render the form

```python
    form = PaymentForm()
    return await sync_to_async(self._render)(
        request, form, PLAN_PRICES
    )
```

`PaymentForm()` is constructed directly (no DB access — safe). The template
rendering is wrapped in `sync_to_async` because `render()` is synchronous.

**Full GET handler:**

```python
    async def get(self, request):
        user = await sync_to_async(_get_user)(request)
        if not user.is_authenticated:
            return redirect(settings.LOGIN_URL)

        existing = await sync_to_async(
            lambda: Payment.objects.filter(
                user=user, status='completed'
            ).first()
        )()
        if existing:
            return redirect('payments:success', payment_id=existing.id)

        form = PaymentForm()
        return await sync_to_async(self._render)(
            request, form, PLAN_PRICES
        )
```

**Total `await` calls in GET: 3** (user resolution, payment lookup, render)

---

### 5.5 `CheckoutView` — POST Handler (Line by Line)

```python
# payments/views.py — CheckoutView.post()

async def post(self, request):
```

#### Step 1: Resolve user (same as GET)

```python
    user = await sync_to_async(_get_user)(request)
    if not user.is_authenticated:
        return redirect(settings.LOGIN_URL)
```

#### Step 2: Validate form

```python
    form = PaymentForm(request.POST)

    if not await sync_to_async(form.is_valid)():
        return await sync_to_async(self._render)(
            request, form, PLAN_PRICES
        )
```

`PaymentForm(request.POST)` constructs the form with POST data — no DB
access, safe in async. `form.is_valid()` runs all validators and `clean_*`
methods — wrap it in `sync_to_async` as a safety habit.

If validation fails, re-render the checkout page with errors.

#### Step 3: Extract cleaned data

```python
    plan = form.cleaned_data['plan']
    amount = PLAN_PRICES[plan]
    card_number = form.cleaned_data['card_number']
```

`cleaned_data` is a plain dict — no DB access, safe in async.

#### Step 4: Create payment record (DB write)

```python
    payment = await sync_to_async(Payment.objects.create)(
        user=user,
        plan=plan,
        amount=amount,
        status='completed',
        card_last4=card_number[-4:],
        transaction_id=f'TXN-{uuid.uuid4().hex[:12].upper()}',
    )
```

`Payment.objects.create` is a bound method on the manager. Wrapping it with
`sync_to_async` runs the INSERT in a thread. `uuid.uuid4()` is pure Python
(no I/O) — safe to call in the argument expression.

#### Step 5: Activate user account (DB write)

```python
    user.is_active = True
    await sync_to_async(user.save)()
```

Setting `user.is_active = True` is just attribute assignment — no I/O. The
`.save()` call writes to the database, so it's wrapped.

> **Note:** We don't need to re-fetch the user. The `user` object was fully
> resolved by `_get_user` in Step 1. We're modifying an in-memory attribute
> and saving it — the ORM sends only the changed fields (or all fields,
> depending on configuration).

#### Step 6: Send receipt email (async I/O)

```python
    site_url = request.build_absolute_uri("/polls/")
    await send_payment_receipt(user, payment, site_url)
```

`request.build_absolute_uri()` is pure string manipulation — no DB, safe.
`send_payment_receipt` is already `async def`, so we `await` it directly
(no `sync_to_async` wrapper needed).

This is the key benefit of async: the SMTP connection (potentially 1-5
seconds) runs in a thread via `sync_to_async(msg.send)()` inside the email
function. The event loop is free to handle other requests.

#### Step 7: Re-login user (session write)

```python
    await sync_to_async(login)(request, user)
```

`django.contrib.auth.login()` writes to the session backend, which writes
to the database (or cache, depending on `SESSION_ENGINE`). It's synchronous
and must be wrapped.

> **Why re-login?** The user's `is_active` flag was just changed. Some
> authentication backends cache the user object. Calling `login()` refreshes
> the session with the updated user.

#### Step 8: Redirect to success page

```python
    return redirect('payments:success', payment_id=payment.id)
```

`redirect()` returns an `HttpResponseRedirect`. We return it (not await it),
so Django handles it correctly.

**Full POST handler:**

```python
    async def post(self, request):
        user = await sync_to_async(_get_user)(request)
        if not user.is_authenticated:
            return redirect(settings.LOGIN_URL)

        form = PaymentForm(request.POST)

        if not await sync_to_async(form.is_valid)():
            return await sync_to_async(self._render)(
                request, form, PLAN_PRICES
            )

        plan = form.cleaned_data['plan']
        amount = PLAN_PRICES[plan]
        card_number = form.cleaned_data['card_number']

        # Create payment record (DB write → sync_to_async)
        payment = await sync_to_async(Payment.objects.create)(
            user=user,
            plan=plan,
            amount=amount,
            status='completed',
            card_last4=card_number[-4:],
            transaction_id=f'TXN-{uuid.uuid4().hex[:12].upper()}',
        )

        # Activate the user account (DB write → sync_to_async)
        user.is_active = True
        await sync_to_async(user.save)()

        # Send receipt email asynchronously
        site_url = request.build_absolute_uri("/polls/")
        await send_payment_receipt(user, payment, site_url)

        # Re-login the user (session write → sync_to_async)
        await sync_to_async(login)(request, user)

        return redirect('payments:success', payment_id=payment.id)
```

**Total `await` calls in POST: 6**
(user, is_valid, render-if-invalid, create, save, email, login = 7 if invalid,
6 if valid)

#### Async flow diagram for POST

```
Event Loop
  │
  ├─ await _get_user(request)          → thread pool → DB query → return User
  │    (event loop free during DB wait)
  │
  ├─ await form.is_valid()             → thread pool → run validators → return bool
  │    (event loop free during validation)
  │
  ├─ await Payment.objects.create(...)  → thread pool → INSERT → return Payment
  │    (event loop free during INSERT)
  │
  ├─ await user.save()                 → thread pool → UPDATE → return None
  │    (event loop free during UPDATE)
  │
  ├─ await send_payment_receipt(...)   → render_to_string (on loop, fast)
  │    └─ await msg.send()             → thread pool → SMTP → return None
  │    (event loop free during SMTP — this is the biggest win: 1-5 seconds)
  │
  ├─ await login(request, user)        → thread pool → session write → return None
  │    (event loop free during session write)
  │
  └─ return redirect(...)              → sync, no await needed
```

---

### 5.6 `PaymentSuccessView` — Read-Only Async

A simpler view that only reads from the database:

```python
class PaymentSuccessView(View):
    template_name = 'payments/success.html'

    async def get(self, request, payment_id):
        # Step 1: Resolve user (same pattern as CheckoutView)
        user = await sync_to_async(_get_user)(request)
        if not user.is_authenticated:
            return redirect(settings.LOGIN_URL)

        # Step 2: Fetch payment (DB read → sync_to_async)
        from django.http import Http404
        try:
            payment = await sync_to_async(Payment.objects.get)(
                id=payment_id, user=user
            )
        except Payment.DoesNotExist:
            raise Http404("Payment not found")

        # Step 3: Render template (sync → sync_to_async)
        return await sync_to_async(self._render)(request, payment)

    def _render(self, request, payment):
        from django.shortcuts import render
        return render(request, self.template_name, {'payment': payment})
```

**`await` calls: 3** (user, DB read, render)

**Why `sync_to_async(Payment.objects.get)` works without a lambda:**
`.get()` is a bound method on the manager. It doesn't chain — you call it
once with keyword arguments. `sync_to_async` wraps the method, and the
arguments are passed when you call the wrapper. No intermediate queryset
is created in the async context.

**Why `Http404` doesn't need wrapping:** `Http404` is an exception class.
Raising an exception is pure Python — no I/O. Django's middleware catches
it and renders the 404 page. This happens outside your view's coroutine.

---

### 5.7 `PaymentFailureView` — Minimal Async

The simplest view in the payments app:

```python
class PaymentFailureView(View):
    template_name = 'payments/failure.html'

    async def get(self, request):
        from django.shortcuts import render
        return await sync_to_async(render)(
            request, self.template_name
        )
```

**`await` calls: 1** (render only)

No auth check (informational page), no database, no forms, no email. The
only async concern is wrapping `render()`.

> **Note:** Even though this view doesn't strictly *need* to be async
> (there's no I/O benefit), making it `async def` is consistent with the
> rest of the app and avoids a sync-to-async context switch if Django
> routes through the ASGI handler.

---

### 5.8 URL Configuration

```python
# payments/urls.py
from django.urls import path
from . import views

app_name = "payments"

urlpatterns = [
    path("checkout/", views.CheckoutView.as_view(), name="checkout"),
    path("success/<uuid:payment_id>/", views.PaymentSuccessView.as_view(), name="success"),
    path("failure/", views.PaymentFailureView.as_view(), name="failure"),
]
```

No changes from sync URL configuration. `.as_view()` works for both sync
and async CBVs. Django internally checks `asyncio.iscoroutinefunction()`
on the returned callable and dispatches accordingly.

The `<uuid:payment_id>` path converter matches the `UUIDField` primary key
on the `Payment` model. The converted `uuid.UUID` object is passed as
`payment_id` to `PaymentSuccessView.get(self, request, payment_id)`.

---

## Part 6 — Quick Reference

### 6.1 Decision Table: Wrap or Not?

| Operation | Sync or Async? | Wrap in `sync_to_async`? | Example |
|-----------|---------------|--------------------------|---------|
| `request.user` (direct access) | Sync (lazy DB) | **Yes** — use `_get_user` helper | `await sync_to_async(_get_user)(request)` |
| `Model.objects.get(...)` | Sync (DB) | **Yes** | `await sync_to_async(Payment.objects.get)(id=pk)` |
| `Model.objects.filter(...).first()` | Sync (DB) | **Yes** — use lambda | `await sync_to_async(lambda: ...first())()` |
| `Model.objects.create(...)` | Sync (DB) | **Yes** | `await sync_to_async(Payment.objects.create)(...)` |
| `instance.save()` | Sync (DB) | **Yes** | `await sync_to_async(user.save)()` |
| `QuerySet.update(...)` | Sync (DB) | **Yes** — use lambda | `await sync_to_async(lambda: ...update())()` |
| `form.is_valid()` | Sync (may hit DB) | **Yes** | `await sync_to_async(form.is_valid)()` |
| `render(request, ...)` | Sync (file I/O + CPU) | **Yes** | `await sync_to_async(render)(request, ...)` |
| `render_to_string(...)` | Sync (but Django wraps) | **No** — safe in async | `render_to_string("template.html", ctx)` |
| `login(request, user)` | Sync (session DB write) | **Yes** | `await sync_to_async(login)(request, user)` |
| `msg.send()` (email) | Sync (SMTP) | **Yes** | `await sync_to_async(msg.send)()` |
| `redirect(...)` | Sync (returns response) | **No** — just return it | `return redirect('payments:success', ...)` |
| `HttpResponse(...)` | Sync (pure Python) | **No** — just return it | `return HttpResponse("ok")` |
| `Form()` construction | Sync (no DB) | **No** | `form = PaymentForm()` |
| `form.cleaned_data` | Dict (no I/O) | **No** | `plan = form.cleaned_data['plan']` |
| `request.build_absolute_uri()` | Sync (string ops) | **No** | `url = request.build_absolute_uri("/")` |
| `uuid.uuid4()` | Sync (pure Python) | **No** | `tx = f"TXN-{uuid.uuid4().hex[:12]}"` |
| `async def` function | Already async | **No** — `await` directly | `await send_payment_receipt(user, payment, url)` |

---

### 6.2 Common Errors and Fixes

#### Error 1: `TypeError: object HttpResponseRedirect can't be used in 'await' expression`

**Cause:** `LoginRequiredMixin` returns a sync `HttpResponseRedirect` which
Django tries to `await`.

**Fix:** Remove `LoginRequiredMixin`. Do manual auth checks:

```python
user = await sync_to_async(_get_user)(request)
if not user.is_authenticated:
    return redirect(settings.LOGIN_URL)
```

---

#### Error 2: `SynchronousOnlyOperation: You cannot call this from an async context`

**Cause:** Accessing `request.user` (a `SimpleLazyObject`) triggers a
synchronous DB query in the async context.

**Fix:** You're returning the lazy object without resolving it. `lambda: request.user` does NOT trigger
resolution. You must touch an attribute inside the thread:

```python
def _get_user(request):
    user = request.user
    _ = user.is_authenticated   # force resolution inside the thread
    return user

user = await sync_to_async(_get_user)(request)
```

**For any other ORM call:** Wrap the sync call in
`sync_to_async`:

```python
payment = await sync_to_async(Payment.objects.get)(id=pk)
```

---

#### Error 3: `TypeError: object method can't be used in 'await' expression`

**Cause:** Using `afirst()` or `aget()` in Django 6.0 — `await` precedence
issues with chained queryset methods.

**Fix:** Replace with `sync_to_async` + sync methods:

```python
# Broken:
existing = await Payment.objects.filter(user=user).afirst()

# Fixed:
existing = await sync_to_async(
    lambda: Payment.objects.filter(user=user).first()
)()
```

---

#### Error 4: `ConnectionResetError: [WinError 10054]`

**Cause:** Windows `ProactorEventLoop` emits noisy connection-reset logs
when connections are closed. This is a Windows-specific logging artifact,
not a real error.

**Fix:** Suppress the log noise in your logging configuration:

```python
# settings.py
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'loggers': {
        'asyncio': {
            'level': 'WARNING',
            'handlers': ['console'],
            'propagate': False,
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
    },
}
```

---

### 6.3 The `_get_user` Helper — Why It Exists

```python
def _get_user(request):
    """Resolve request.user inside a sync thread.

    request.user is a SimpleLazyObject — the DB lookup only fires when
    an attribute is accessed. Returning it from a lambda does NOT trigger
    resolution, so the first attribute access (e.g. is_authenticated)
    would still happen in the async context and raise
    SynchronousOnlyOperation.

    Touching .is_authenticated here forces _setup() to run inside the
    thread, so the returned user is fully resolved and safe to use async.
    """
    user = request.user
    _ = user.is_authenticated  # forces _setup() → DB query runs in thread
    return user
```

**Timeline of the bug that led to this helper:**

1. **First attempt:** `await sync_to_async(lambda: request.user)()` —
   returned the lazy wrapper without resolving. `is_authenticated` was
   accessed in async context → `SynchronousOnlyOperation`.

2. **Second attempt:** Added `_ = user.is_authenticated` inside a proper
   function (not lambda) — forces `_setup()` inside the thread. User is
   fully resolved before returning. Safe to use in async context.

**The `_` variable convention:** `_` is Python's traditional "throwaway"
variable name. It signals "I don't care about this value, I just need the
side effect of accessing it." Here, the side effect is forcing the lazy
object to resolve via `_setup()`.

---

## Appendix: Complete `payments/views.py`

The full file as it exists in the project, with all async patterns applied:

```python
import uuid

from asgiref.sync import sync_to_async
from django.conf import settings
from django.contrib.auth import login
from django.shortcuts import redirect
from django.views import View

from .emails import send_payment_receipt
from .forms import PaymentForm
from .models import Payment

# Plan pricing lookup
PLAN_PRICES = {
    'basic': 9.99,
    'pro': 19.99,
    'premium': 29.99,
}


def _get_user(request):
    """Resolve request.user inside a sync thread."""
    user = request.user
    _ = user.is_authenticated  # force lazy resolution inside the thread
    return user


class CheckoutView(View):
    template_name = 'payments/checkout.html'

    async def get(self, request):
        user = await sync_to_async(_get_user)(request)
        if not user.is_authenticated:
            return redirect(settings.LOGIN_URL)

        existing = await sync_to_async(
            lambda: Payment.objects.filter(
                user=user, status='completed'
            ).first()
        )()
        if existing:
            return redirect('payments:success', payment_id=existing.id)

        form = PaymentForm()
        return await sync_to_async(self._render)(
            request, form, PLAN_PRICES
        )

    async def post(self, request):
        user = await sync_to_async(_get_user)(request)
        if not user.is_authenticated:
            return redirect(settings.LOGIN_URL)

        form = PaymentForm(request.POST)

        if not await sync_to_async(form.is_valid)():
            return await sync_to_async(self._render)(
                request, form, PLAN_PRICES
            )

        plan = form.cleaned_data['plan']
        amount = PLAN_PRICES[plan]
        card_number = form.cleaned_data['card_number']

        payment = await sync_to_async(Payment.objects.create)(
            user=user,
            plan=plan,
            amount=amount,
            status='completed',
            card_last4=card_number[-4:],
            transaction_id=f'TXN-{uuid.uuid4().hex[:12].upper()}',
        )

        user.is_active = True
        await sync_to_async(user.save)()

        site_url = request.build_absolute_uri("/polls/")
        await send_payment_receipt(user, payment, site_url)

        await sync_to_async(login)(request, user)

        return redirect('payments:success', payment_id=payment.id)

    def _render(self, request, form, plan_prices):
        from django.shortcuts import render
        return render(request, self.template_name, {
            'form': form,
            'plan_prices': plan_prices,
        })


class PaymentSuccessView(View):
    template_name = 'payments/success.html'

    async def get(self, request, payment_id):
        user = await sync_to_async(_get_user)(request)
        if not user.is_authenticated:
            return redirect(settings.LOGIN_URL)

        from django.http import Http404
        try:
            payment = await sync_to_async(Payment.objects.get)(
                id=payment_id, user=user
            )
        except Payment.DoesNotExist:
            raise Http404("Payment not found")

        return await sync_to_async(self._render)(request, payment)

    def _render(self, request, payment):
        from django.shortcuts import render
        return render(request, self.template_name, {'payment': payment})


class PaymentFailureView(View):
    template_name = 'payments/failure.html'

    async def get(self, request):
        from django.shortcuts import render
        return await sync_to_async(render)(
            request, self.template_name
        )
```
