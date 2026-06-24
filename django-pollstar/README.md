# django-polls

A Django app to conduct web-based polls. For each question, visitors can
choose between a fixed number of answers. Includes email notifications,
order management, and Unfold-styled admin.

## Features

- Create poll questions with multiple choices
- Web-based voting interface
- Results page with vote tallies
- Admin alerts when new polls are created (email)
- Order management with status notifications
- Unfold-styled admin with custom actions and displays
- Fully tested with Django's test framework

## Installation

```bash
pip install django-polls
```

For the styled admin (optional):

```bash
pip install "django-polls[admin]"
```

## Quick start

1. Add `"polls"` to your `INSTALLED_APPS` setting:

```python
INSTALLED_APPS = [
    # ...
    "polls",
]
```

If using the Unfold admin styling, also add `"unfold"` **before**
`django.contrib.admin`:

```python
INSTALLED_APPS = [
    "unfold",
    "polls",
    "django.contrib.admin",
    # ...
]
```

2. Include the polls URLconf in your project `urls.py`:

```python
from django.urls import include, path

urlpatterns = [
    path("polls/", include("polls.urls")),
]
```

3. Run migrations to create the database tables:

```bash
python manage.py migrate
```

4. Start the development server and visit the admin to create a poll:

```bash
python manage.py runserver
```

5. Visit `/polls/` to participate in the poll.

## Configuration

### Email settings

The app sends two types of emails:

- **Admin alerts** — sent when a new poll question is created (uses the
  `ADMINS` setting).
- **Order notifications** — sent when an order status changes.

Configure your email backend in `settings.py`:

```python
# Console (development)
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# SMTP (production)
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = "smtp.gmail.com"
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = "your-email@gmail.com"
EMAIL_HOST_PASSWORD = "your-app-password"

DEFAULT_FROM_EMAIL = "Pollster <noreply@polls.com>"
ADMINS = [("Admin", "admin@polls.com")]
```

## Running tests

```bash
python -m pytest
# or
python manage.py test polls
```

## License

BSD-3-Clause
