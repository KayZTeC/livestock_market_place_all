from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from django.contrib.contenttypes.models import ContentType

from .models import Notification, NotificationPreference


@receiver(post_save, sender=User)
def create_notification_preferences(sender, instance, created, **kwargs):
    """Create notification preferences when a new user is created."""
    if created:
        NotificationPreference.objects.get_or_create(user=instance)


def create_notification(recipient, notification_type, title, message, sender=None, content_object=None):
    """
    Helper function to create a notification.
    
    Args:
        recipient: User to receive the notification
        notification_type: Type from Notification.NotificationType
        title: Notification title
        message: Notification message
        sender: User who triggered the notification (optional)
        content_object: Related object (Item, Offer, etc.) (optional)
    
    Returns:
        Notification instance
    """
    notification_data = {
        'recipient': recipient,
        'sender': sender,
        'notification_type': notification_type,
        'title': title,
        'message': message,
    }
    
    if content_object:
        notification_data['content_type'] = ContentType.objects.get_for_model(content_object)
        notification_data['object_id'] = content_object.pk
    
    return Notification.objects.create(**notification_data)
