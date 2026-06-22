# Django Unfold Admin — Complete Tutorial & Integration Guide

> **Source**: [https://unfoldadmin.com/docs/](https://unfoldadmin.com/docs/)
> **Package**: `django-unfold`
> **Django version**: 6.0+

This guide covers every major Unfold feature, shows how it maps to this
project's three apps (`accounts`, `payments`, `polls`), and includes the actual
code applied to this codebase.

---

## Table of Contents

1. [Installation](#1-installation)
2. [Settings Configuration](#2-settings-configuration)
3. [ModelAdmin Inheritance](#3-modeladmin-inheritance)
4. [The `@display` Decorator](#4-the-display-decorator)
5. [Actions (Global, Row, Detail, Submit Line)](#5-actions)
6. [Inlines (Stacked & Tabular)](#6-inlines)
7. [Filters](#7-filters)
8. [Sections (Expandable Changelist Rows)](#8-sections)
9. [Sidebar Navigation](#9-sidebar-navigation)
10. [Custom Tabs](#10-custom-tabs)
11. [Dashboard Customization](#11-dashboard-customization)
12. [Theming & Colors](#12-theming--colors)
13. [Login Page Customization](#13-login-page-customization)
14. [User Model Registration](#14-user-model-registration)
15. [Environment Labels](#15-environment-labels)
16. [Custom Styles & Scripts](#16-custom-styles--scripts)
17. [Favicons & Site Icons](#17-favicons--site-icons)
18. [Integrations (Third-Party Packages)](#18-integrations)
19. [Applied Changes Summary](#19-applied-changes-summary)
20. [Common Pitfalls & FAQ](#20-common-pitfalls--faq)

---

## 1. Installation

### pip

```powershell
pip install django-unfold
```

### uv

```powershell
uv add django-unfold
```

### poetry

```powershell
poetry add django-unfold
```

### INSTALLED_APPS

Unfold **must** be placed **before** `django.contrib.admin` in
`INSTALLED_APPS`. Optional contrib packages go right after `unfold`:

```python
# settings.py

INSTALLED_APPS = [
    "unfold",                       # before django.contrib.admin
    "unfold.contrib.filters",       # enhanced filters with input fields
    "unfold.contrib.forms",         # special form elements
    "unfold.contrib.inlines",       # special inline styles
    # "unfold.contrib.import_export",  # if django-import-export is used
    # "unfold.contrib.guardian",        # if django-guardian is used
    # "unfold.contrib.simple_history",  # if django-simple-history is used
    # "unfold.contrib.hijack",          # if django-hijack is used
    "django.contrib.admin",
    # ... rest of your apps
]
```

> **Key rule**: Every `admin.ModelAdmin` in your project must be changed to
> `unfold.admin.ModelAdmin`. Using the default Django `ModelAdmin` will result
> in unstyled forms and missing functionality.

---

## 2. Settings Configuration

All Unfold customization goes into a single `UNFOLD` dictionary in
`settings.py`. The admin works with **zero** configuration — every key is
optional.

```python
# settings.py

from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _

UNFOLD = {
    # ---- Site branding ----
    "SITE_TITLE": "Pollster Admin",          # <title> tag suffix
    "SITE_HEADER": "Pollster",               # sidebar top text
    "SITE_SUBHEADER": "Management Console",  # under SITE_HEADER
    "SITE_URL": "/",
    "SITE_SYMBOL": "speed",                  # Google Material icon name

    # ---- Behavior toggles ----
    "SHOW_HISTORY": True,           # History button on change form
    "SHOW_VIEW_ON_SITE": True,      # "View on site" button
    "SHOW_BACK_BUTTON": False,      # Back button in header
    "SHOW_UI_WARNINGS": False,      # UI mismatch warnings

    # ---- Theme ----
    # "THEME": "dark",  # Force theme; removes switcher

    # ---- Login ----
    "LOGIN": {
        # "image": lambda request: static("login-bg.jpg"),
        "redirect_after": lambda request: reverse_lazy("admin:index"),
    },

    # ---- Sidebar ----
    "SIDEBAR": {
        "show_search": True,
        "command_search": False,
        "show_all_applications": False,
        "navigation": [
            {
                "title": _("Navigation"),
                "separator": True,
                "collapsible": True,
                "items": [
                    {
                        "title": _("Dashboard"),
                        "icon": "dashboard",
                        "link": reverse_lazy("admin:index"),
                    },
                    {
                        "title": _("Users"),
                        "icon": "people",
                        "link": reverse_lazy("admin:auth_user_changelist"),
                    },
                ],
            },
        ],
    },
}
```

### Full list of top-level keys

| Key | Type | Description |
|-----|------|-------------|
| `SITE_TITLE` | `str` | Suffix in browser `<title>` tag |
| `SITE_HEADER` | `str` | Text at top of sidebar |
| `SITE_SUBHEADER` | `str` | Text under `SITE_HEADER` |
| `SITE_URL` | `str` | Link when clicking the header |
| `SITE_ICON` | `callable` / `dict` | Favicon-sized icon (light/dark) |
| `SITE_LOGO` | `callable` / `dict` | Logo image (light/dark) |
| `SITE_SYMBOL` | `str` | Google Material Symbols icon name |
| `SITE_FAVICONS` | `list[dict]` | Multiple favicon definitions |
| `SITE_DROPDOWN` | `list[dict]` | Dropdown menu under site header |
| `SHOW_HISTORY` | `bool` | Show/hide History button |
| `SHOW_VIEW_ON_SITE` | `bool` | Show/hide View on site button |
| `SHOW_BACK_BUTTON` | `bool` | Show/hide Back button |
| `SHOW_UI_WARNINGS` | `bool` | Show/hide UI warnings |
| `ENVIRONMENT` | `str` | Dotted path to environment callback |
| `ENVIRONMENT_TITLE_PREFIX` | `str` | Dotted path to title prefix callback |
| `DASHBOARD_CALLBACK` | `str` | Dotted path to dashboard context callback |
| `THEME` | `str` | `"dark"` or `"light"` (removes switcher) |
| `LOGIN` | `dict` | Login page customization |
| `STYLES` | `list[callable]` | Extra CSS files |
| `SCRIPTS` | `list[callable]` | Extra JS files |
| `BORDER_RADIUS` | `str` | CSS border-radius value (e.g. `"6px"`) |
| `COLORS` | `dict` | Custom color palette (see Theming) |
| `SIDEBAR` | `dict` | Sidebar navigation configuration |
| `TABS` | `list[dict]` | Custom tabs above changelist |
| `EXTENSIONS` | `dict` | Third-party extension config |

---

## 3. ModelAdmin Inheritance

Every admin class **must** inherit from `unfold.admin.ModelAdmin` instead of
`django.contrib.admin.ModelAdmin`:

```python
# Before (Django default)
from django.contrib import admin

class MyAdmin(admin.ModelAdmin):
    pass

# After (Unfold)
from unfold.admin import ModelAdmin

class MyAdmin(ModelAdmin):
    pass
```

### What you get automatically

- Styled forms, widgets, and changelist
- Dark/light theme toggle
- Responsive layout
- Enhanced date/time pickers
- Better navigation

### What stays the same

All standard Django `ModelAdmin` attributes work unchanged:

```python
class MyAdmin(ModelAdmin):
    list_display = ("name", "email", "status")
    list_filter = ("status",)
    search_fields = ("name", "email")
    readonly_fields = ("created_at", "updated_at")
    fieldsets = [
        ("Main", {"fields": ("name", "email")}),
        ("Meta", {"fields": ("status",), "classes": ("collapse",)}),
    ]
    ordering = ("-created_at",)
    list_per_page = 25
```

---

## 4. The `@display` Decorator

Unfold's `@display` decorator replaces Django's `@admin.display` with extra
features: **labels** (colored badges), **headers** (two-line cells), and
**dropdowns**.

### Import

```python
from unfold.decorators import display
```

### Basic usage (same as Django)

```python
@display(description=_("Full name"))
def full_name(self, obj):
    return f"{obj.first_name} {obj.last_name}"
```

### Label — colored status badges

```python
@display(
    description=_("Status"),
    ordering="status",
    label={
        "pending": "warning",    # orange
        "completed": "success",  # green
        "failed": "danger",      # red
    },
)
def status_label(self, obj):
    return obj.status
```

Supported color variants: `success`, `info`, `warning`, `danger`.

Using `label=True` auto-colors based on truthiness:

```python
@display(description=_("Active"), boolean=True, label=True)
def is_active(self, obj):
    return obj.is_active
```

### Header — two-line cell with avatar

```python
@display(header=True, description=_("Customer"))
def customer_info(self, obj):
    return [
        obj.user.get_full_name(),          # main line
        obj.user.email,                     # sub line
        obj.user.username[:2].upper(),      # initials in circle
        # OR use an image dict instead of initials:
        # {
        #     "path": obj.user.profile.image.url,
        #     "squared": True,
        #     "borderless": True,
        #     "width": 64,
        #     "height": 64,
        # }
    ]
```

### Dropdown — clickable dropdown in changelist

```python
@display(description=_("Details"), dropdown=True)
def details_dropdown(self, obj):
    return {
        "title": "View details",
        "striped": True,
        "items": [
            {"title": f"Payment: {obj.amount}", "link": "/admin/payments/payment/"},
            {"title": f"User: {obj.user.username}", "link": "/admin/auth/user/"},
        ],
    }
```

You can also render custom HTML inside the dropdown:

```python
@display(description=_("Preview"), dropdown=True)
def preview_dropdown(self, obj):
    return {
        "title": "Preview",
        "content": f"<div class='p-4'><strong>{obj.question_text}</strong></div>",
    }
```

---

## 5. Actions

Unfold extends Django's actions with icons, color variants, and four
placement types.

### Import

```python
from unfold.decorators import action
from unfold.enums import ActionVariant
```

### Action types

| Type | Attribute | Location | Trigger |
|------|-----------|----------|---------|
| Global | `actions_list` | Changelist top | All instances |
| Row | `actions_row` | Changelist each row | Single instance |
| Detail | `actions_detail` | Changeform top | Single instance |
| Submit line | `actions_submit_line` | Save button row | During save |

### Basic action with icon and variant

```python
class OrderAdmin(ModelAdmin):
    actions_list = ["mark_shipped"]

    @action(
        description=_("Mark as shipped"),
        icon="local_shipping",
        variant=ActionVariant.SUCCESS,
    )
    def mark_shipped(self, request, queryset):
        queryset.update(status="shipped")
```

### Action variants

```python
ActionVariant.DEFAULT   # gray
ActionVariant.PRIMARY   # blue
ActionVariant.SUCCESS   # green
ActionVariant.INFO      # light blue
ActionVariant.WARNING   # orange
ActionVariant.DANGER    # red
```

### Row action (single instance from changelist)

```python
class OrderAdmin(ModelAdmin):
    actions_row = ["duplicate_order"]

    @action(description=_("Duplicate"), icon="content_copy")
    def duplicate_order(self, request, object_id):
        from django.shortcuts import redirect
        original = Order.objects.get(pk=object_id)
        Order.objects.create(
            user=original.user,
            status="pending",
            created_at=timezone.now(),
            updated_at=timezone.now(),
        )
        return redirect(request.META.get("HTTP_REFERER", "/admin/"))
```

### Detail action (on the change form)

```python
class OrderAdmin(ModelAdmin):
    actions_detail = ["send_notification"]

    @action(description=_("Notify user"), icon="mail")
    def send_notification(self, request, object_id):
        order = Order.objects.get(pk=object_id)
        send_order_notification(order, "updated")
        self.message_user(request, "Notification sent.")
```

### Permissions on actions

```python
class OrderAdmin(ModelAdmin):
    actions_list = ["mark_shipped"]

    @action(
        description=_("Mark as shipped"),
        permissions=["mark_shipped"],  # triggers has_mark_shipped_permission
    )
    def mark_shipped(self, request, queryset):
        queryset.update(status="shipped")

    def has_mark_shipped_permission(self, request, obj=None):
        return request.user.is_superuser
```

### Hide default actions

```python
class OrderAdmin(ModelAdmin):
    actions_list = ["my_custom_action"]
    actions_list_hide_default = True      # hides delete_selected etc.
    actions_detail_hide_default = True    # hides history etc.
```

---

## 6. Inlines

Unfold provides styled `StackedInline` and `TabularInline` classes. Always use
these instead of Django's defaults.

```python
from unfold.admin import ModelAdmin, StackedInline, TabularInline

class ChoiceInline(StackedInline):
    model = Choice
    extra = 3

class QuestionAdmin(ModelAdmin):
    inlines = [ChoiceInline]
```

For tabular (compact) layout:

```python
class ChoiceInline(TabularInline):
    model = Choice
    extra = 3
```

### `unfold.contrib.inlines`

Add `"unfold.contrib.inlines"` to `INSTALLED_APPS` for additional inline
features like collapsible inlines.

---

## 7. Filters

### Basic filters (Django-style, still work)

```python
class PaymentAdmin(ModelAdmin):
    list_filter = ("status", "plan")
```

### Unfold enhanced filters

Add `"unfold.contrib.filters"` to `INSTALLED_APPS` to get dropdown filters,
date-range filters, and text-search filters.

```python
from unfold.contrib.filters import admin as unfold_filters

class PaymentAdmin(ModelAdmin):
    list_filter = (
        "status",
        "plan",
        ("created_at", unfold_filters.RangeDateFilter),
        ("amount", unfold_filters.RangeNumericFilter),
    )
    list_filter_submit = True  # shows a submit button for input filters
```

### Filter options

Customize filter labels and layout:

```python
class PaymentAdmin(ModelAdmin):
    list_filter = ("status", "plan")
    list_filter_options = {
        "status": {
            "label": _("Payment Status"),
            "horizontal": True,  # horizontal layout instead of vertical
        },
    }
```

---

## 8. Sections (Expandable Changelist Rows)

Sections add expandable rows to the changelist, revealing related data without
navigating away.

```python
from unfold.sections import TableSection, TemplateSection

class ChoiceTableSection(TableSection):
    verbose_name = _("Choices")
    related_name = "choice_set"
    fields = ["pk", "choice_text", "votes"]

class QuestionAdmin(ModelAdmin):
    list_sections = [ChoiceTableSection]
```

### Template-based section

```python
class QuestionPreviewSection(TemplateSection):
    template_name = "polls/admin/question_preview.html"
```

### Query optimization

When using `TableSection`, use `prefetch_related` to avoid N+1 queries:

```python
class QuestionAdmin(ModelAdmin):
    list_sections = [ChoiceTableSection]
    list_per_page = 20

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .prefetch_related("choice_set")
        )
```

---

## 9. Sidebar Navigation

Customize the sidebar with grouped links, icons, and badges.

```python
UNFOLD = {
    "SIDEBAR": {
        "show_search": True,              # search apps/models
        "command_search": False,          # replace search with command palette
        "show_all_applications": False,   # dropdown for all apps
        "navigation": [
            {
                "title": _("Polls"),
                "separator": True,        # top border
                "collapsible": True,      # collapsible group
                "items": [
                    {
                        "title": _("Questions"),
                        "icon": "poll",   # Google Material Symbols
                        "link": reverse_lazy("admin:polls_question_changelist"),
                        "badge": "polls.views.question_count_callback",
                        "badge_variant": "info",
                        "badge_style": "solid",
                        "permission": lambda request: request.user.is_staff,
                    },
                    {
                        "title": _("Orders"),
                        "icon": "shopping_cart",
                        "link": reverse_lazy("admin:polls_order_changelist"),
                    },
                ],
            },
            {
                "title": _("Payments"),
                "items": [
                    {
                        "title": _("Transactions"),
                        "icon": "credit_card",
                        "link": reverse_lazy("admin:payments_payment_changelist"),
                    },
                ],
            },
        ],
    },
}
```

### Badge callback

```python
# In a views.py or utils.py
def question_count_callback(request):
    from polls.models import Question
    return Question.objects.count()
```

### Permission callback

```python
def permission_callback(request):
    return request.user.has_perm("polls.change_question")
```

---

## 10. Custom Tabs

Tabs appear above the changelist, linking related models together.

```python
UNFOLD = {
    "TABS": [
        {
            "models": ["polls.question"],
            "items": [
                {
                    "title": _("Questions"),
                    "link": reverse_lazy("admin:polls_question_changelist"),
                },
                {
                    "title": _("Choices"),
                    "link": reverse_lazy("admin:polls_choice_changelist"),
                },
            ],
        },
        {
            "models": ["payments.payment"],
            "items": [
                {
                    "title": _("Payments"),
                    "link": reverse_lazy("admin:payments_payment_changelist"),
                },
                {
                    "title": _("Orders"),
                    "link": reverse_lazy("admin:polls_order_changelist"),
                    "permission": "polls.views.order_tab_permission",
                },
            ],
        },
    ],
}
```

---

## 11. Dashboard Customization

### Step 1: Add template directory

```python
# settings.py
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        # ...
    },
]
```

### Step 2: Create `templates/admin/index.html`

```html
{% extends 'admin/base.html' %}
{% load i18n %}

{% block title %}
  {% if subtitle %}{{ subtitle }} |{% endif %}
  {{ title }} | {{ site_title|default:_('Django site admin') }}
{% endblock %}

{% block branding %}
  {% include "unfold/helpers/site_branding.html" %}
{% endblock %}

{% block content %}
  <div class="grid grid-cols-1 gap-4 md:grid-cols-3">
    <!-- Custom dashboard widgets go here -->
    <div class="rounded-lg border p-6">
      <h2 class="text-lg font-semibold mb-2">Total Questions</h2>
      <p class="text-3xl font-bold">{{ total_questions }}</p>
    </div>
    <div class="rounded-lg border p-6">
      <h2 class="text-lg font-semibold mb-2">Total Payments</h2>
      <p class="text-3xl font-bold">{{ total_payments }}</p>
    </div>
    <div class="rounded-lg border p-6">
      <h2 class="text-lg font-semibold mb-2">Active Users</h2>
      <p class="text-3xl font-bold">{{ active_users }}</p>
    </div>
  </div>
{% endblock %}
```

### Step 3: Provide data via callback

```python
# mysite/dashboard.py

def dashboard_callback(request, context):
    from polls.models import Question
    from payments.models import Payment
    from django.contrib.auth.models import User

    context.update({
        "total_questions": Question.objects.count(),
        "total_payments": Payment.objects.count(),
        "active_users": User.objects.filter(is_active=True).count(),
    })
    return context
```

```python
# settings.py
UNFOLD = {
    "DASHBOARD_CALLBACK": "mysite.dashboard.dashboard_callback",
}
```

> **Note**: Custom CSS in the dashboard template requires Tailwind CSS
> compilation. See the Unfold docs on "Project Level Tailwind Stylesheet" for
> instructions. Alternatively, write plain CSS.

---

## 12. Theming & Colors

### Force a theme

```python
UNFOLD = {
    "THEME": "dark",  # or "light" — removes the theme switcher
}
```

### Custom color palette

Unfold uses `oklch()` color values with 11 shades (50–950) per color:

```python
UNFOLD = {
    "BORDER_RADIUS": "8px",
    "COLORS": {
        "base": {
            "50": "oklch(98.5% .002 247.839)",
            "100": "oklch(96.7% .003 264.542)",
            # ... 200-950
        },
        "primary": {
            "50": "oklch(97.7% .014 308.299)",
            "100": "oklch(94.6% .033 307.174)",
            # ... 200-950
        },
        "font": {
            "subtle-light": "var(--color-base-500)",
            "subtle-dark": "var(--color-base-400)",
            "default-light": "var(--color-base-600)",
            "default-dark": "var(--color-base-300)",
            "important-light": "var(--color-base-900)",
            "important-dark": "var(--color-base-100)",
        },
    },
}
```

### Border radius

```python
UNFOLD = {
    "BORDER_RADIUS": "6px",  # default
}
```

---

## 13. Login Page Customization

```python
from django.templatetags.static import static

UNFOLD = {
    "LOGIN": {
        # Background image
        "image": lambda request: static("images/login-bg.jpg"),
        # Redirect after login (default: admin:index)
        "redirect_after": lambda request: reverse_lazy("admin:index"),
        # Custom authentication form
        "form": "accounts.forms.CustomLoginForm",
    },
}
```

The form must inherit from `unfold.forms.AuthenticationForm`:

```python
# accounts/forms.py
from unfold.forms import AuthenticationForm

class CustomLoginForm(AuthenticationForm):
    pass  # add custom fields/validation
```

---

## 14. User Model Registration

Django's built-in `User` admin uses the default `ModelAdmin`. To style it with
Unfold, unregister and re-register:

```python
# accounts/admin.py
from django.contrib import admin
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from unfold.admin import ModelAdmin
from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm

admin.site.unregister(User)

@admin.register(User)
class UserAdmin(BaseUserAdmin, ModelAdmin):
    form = UserChangeForm
    add_form = UserCreationForm
    change_password_form = AdminPasswordChangeForm

    list_display = ("username", "email", "first_name", "last_name", "is_staff", "is_active")
    list_filter = ("is_staff", "is_superuser", "is_active")
    search_fields = ("username", "email", "first_name", "last_name")
```

This ensures:
- Styled user creation/edit forms
- Styled password change form
- Proper field rendering for all user fields

---

## 15. Environment Labels

Show a colored label in the top-right corner to distinguish environments:

```python
# settings.py
UNFOLD = {
    "ENVIRONMENT": "mysite.environment.environment_callback",
}

# mysite/environment.py
def environment_callback(request):
    """Return [label, color_variant]."""
    return ["Development", "warning"]  # info, danger, warning, success

def environment_title_prefix_callback(request):
    """Prefix added to the <title> tag."""
    return "[DEV]"
```

---

## 16. Custom Styles & Scripts

Inject custom CSS/JS into every admin page:

```python
from django.templatetags.static import static

UNFOLD = {
    "STYLES": [
        lambda request: static("css/admin-custom.css"),
    ],
    "SCRIPTS": [
        lambda request: static("js/admin-custom.js"),
    ],
}
```

> Files must be in `STATICFILES_DIRS` or collected via `collectstatic`.

---

## 17. Favicons & Site Icons

### Simple icon (single mode)

```python
UNFOLD = {
    "SITE_ICON": lambda request: static("icon.svg"),
}
```

### Light/dark mode icons

```python
UNFOLD = {
    "SITE_ICON": {
        "light": lambda request: static("icon-light.svg"),
        "dark": lambda request: static("icon-dark.svg"),
    },
}
```

### Favicons

```python
UNFOLD = {
    "SITE_FAVICONS": [
        {
            "rel": "icon",
            "sizes": "32x32",
            "type": "image/svg+xml",
            "href": lambda request: static("favicon.svg"),
        },
        {
            "rel": "apple-touch-icon",
            "sizes": "180x180",
            "type": "image/png",
            "href": lambda request: static("apple-touch-icon.png"),
        },
    ],
}
```

### Logo

```python
UNFOLD = {
    "SITE_LOGO": {
        "light": lambda request: static("logo-light.svg"),
        "dark": lambda request: static("logo-dark.svg"),
    },
}
```

### Symbol (Material icon)

```python
UNFOLD = {
    "SITE_SYMBOL": "speed",  # https://fonts.google.com/icons
}
```

### Site dropdown

```python
UNFOLD = {
    "SITE_DROPDOWN": [
        {
            "icon": "diamond",
            "title": _("My site"),
            "link": "https://example.com",
        },
        {
            "icon": "logout",
            "title": _("Logout"),
            "link": "/admin/logout/",
        },
    ],
}
```

---

## 18. Integrations

Unfold provides optional integration modules for popular third-party packages:

| Package | INSTALLED_APPS entry | Docs page |
|---------|----------------------|-----------|
| django-import-export | `unfold.contrib.import_export` | Integrations |
| django-guardian | `unfold.contrib.guardian` | Integrations |
| django-simple-history | `unfold.contrib.simple_history` | Integrations |
| django-hijack | `unfold.contrib.hijack` | Integrations |
| django-location-field | `unfold.contrib.location_field` | Integrations |
| django-constance | `unfold.contrib.constance` | Integrations |
| django-celery-beat | Manual override (see below) | Integrations |
| django-modeltranslation | Configured via `EXTENSIONS` | Integrations |

### django-celery-beat example

The built-in admin classes don't inherit from Unfold's `ModelAdmin`. You need
to unregister and re-register:

```python
from django_celery_beat.models import PeriodicTask
from django_celery_beat.admin import PeriodicTaskAdmin as BasePeriodicTaskAdmin
from unfold.admin import ModelAdmin

admin.site.unregister(PeriodicTask)

@admin.register(PeriodicTask)
class PeriodicTaskAdmin(BasePeriodicTaskAdmin, ModelAdmin):
    pass
```

### django-modeltranslation flags

```python
UNFOLD = {
    "EXTENSIONS": {
        "modeltranslation": {
            "flags": {
                "en": "🇬🇧",
                "fr": "🇫🇷",
            },
        },
    },
}
```

---

## 19. Applied Changes Summary

The following changes have been applied to this project:

### `settings.py`

- Added `"unfold"` and `"unfold.contrib.filters"` to `INSTALLED_APPS`
  (before `django.contrib.admin`)
- Added `UNFOLD` dictionary with site branding, sidebar navigation,
  environment label, and dashboard callback
- Added `"templates"` to `TEMPLATES DIRS` for dashboard customization
- Added `DASHBOARD_CALLBACK` and `ENVIRONMENT` dotted paths

### `polls/admin.py`

- `QuestionAdmin` → inherits `unfold.admin.ModelAdmin`
- Added `ChoiceInline` (TabularInline) to `QuestionAdmin`
- `list_display` with `@display` decorator for `was_published_recently`
- `OrderAdmin` → inherits `ModelAdmin`
- Custom `@action` decorators with icons and variants
- `list_display`, `list_filter`, `search_fields` on `OrderAdmin`
- `@display(label=...)` for order status badges

### `payments/admin.py`

- `PaymentAdmin` → inherits `ModelAdmin`
- `@display(label=...)` for payment status badges
- `@display(header=True)` for user info
- Enhanced filters with `unfold.contrib.filters`
- `list_filter_submit = True`

### `accounts/admin.py`

- Unregistered default `User` admin
- Registered `User` with `UserAdmin(BaseUserAdmin, ModelAdmin)`
- Unfold forms: `UserChangeForm`, `UserCreationForm`,
  `AdminPasswordChangeForm`

### New files

- `mysite/dashboard.py` — dashboard callback with stats
- `mysite/environment.py` — environment label callback
- `templates/admin/index.html` — custom dashboard template

---

## 20. Common Pitfalls & FAQ

### Forms are unstyled

**Cause**: Model admin still inherits from `django.contrib.admin.ModelAdmin`.

**Fix**: Change to `from unfold.admin import ModelAdmin` and inherit from it.

---

### User forms look wrong

**Cause**: Django's default `UserAdmin` doesn't use Unfold's forms.

**Fix**: Unregister `User`, register with `UserAdmin(BaseUserAdmin, ModelAdmin)`
and set `form = UserChangeForm`, `add_form = UserCreationForm`,
`change_password_form = AdminPasswordChangeForm`.

---

### Site completely unstyled

**Cause**: `collectstatic` not run, or `unfold` not before
`django.contrib.admin` in `INSTALLED_APPS`.

**Fix**:
```powershell
python manage.py collectstatic --noinput
```
And verify `INSTALLED_APPS` ordering.

---

### Third-party package unstyled

**Cause**: Third-party admin classes use Django's `ModelAdmin`, not Unfold's.

**Fix**: Unregister the third-party model and re-register with
`unfold.admin.ModelAdmin` (see django-celery-beat example above).

---

### Custom Tailwind 3 CSS breaks layout

**Cause**: Unfold 0.56.0+ uses Tailwind 4. Custom Tailwind 3 CSS is
incompatible.

**Fix**: Remove custom Tailwind 3 CSS, or upgrade to Tailwind 4 with the
Unfold Tailwind config.

---

### Filters with input fields have no submit button

**Cause**: By default, Unfold doesn't add a submit button to filter forms.

**Fix**: Set `list_filter_submit = True` on your `ModelAdmin` class.
