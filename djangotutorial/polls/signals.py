"""Django signals for the polls app.

Automatically triggers email notifications when certain model
events occur (e.g., a new Question is created).
"""
from django.db.models.signals import post_save
from django.dispatch import receiver

from .emails import send_new_poll_admin_alert
from .models import Question


@receiver(post_save, sender=Question)
def notify_admins_on_new_poll(sender, instance, created, **kwargs):
    """Send an admin alert email when a new Question is created."""
    if created:
        send_new_poll_admin_alert(instance)
