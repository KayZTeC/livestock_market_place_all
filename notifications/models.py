from django.db import models
from django.contrib.auth.models import User
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType


class Notification(models.Model):
    """User notification for various events."""
    
    class NotificationType(models.TextChoices):
        MESSAGE = 'message', 'New Message'
        OFFER = 'offer', 'New Offer'
        OFFER_ACCEPTED = 'offer_accepted', 'Offer Accepted'
        OFFER_REJECTED = 'offer_rejected', 'Offer Rejected'
        ITEM_SOLD = 'item_sold', 'Item Sold'
        NEW_FOLLOWER = 'new_follower', 'New Follower'
        NEW_LISTING = 'new_listing', 'New Listing from Followed Seller'
        REVIEW = 'review', 'New Review'
        PRICE_DROP = 'price_drop', 'Price Drop on Wishlist Item'
        SAVED_SEARCH = 'saved_search', 'New Item Matching Saved Search'
    
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_notifications', null=True, blank=True)
    notification_type = models.CharField(max_length=20, choices=NotificationType.choices)
    title = models.CharField(max_length=255)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    is_email_sent = models.BooleanField(default=False)
    
    # Generic relation to link to any model (Item, Offer, Message, etc.)
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, null=True, blank=True)
    object_id = models.PositiveIntegerField(null=True, blank=True)
    content_object = GenericForeignKey('content_type', 'object_id')
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', 'is_read']),
            models.Index(fields=['recipient', 'notification_type']),
        ]
    
    def __str__(self):
        return f"{self.notification_type} for {self.recipient.username}"
    
    def mark_as_read(self):
        if not self.is_read:
            self.is_read = True
            self.save(update_fields=['is_read'])


class NotificationPreference(models.Model):
    """User preferences for notifications."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='notification_preferences')
    
    # Email preferences
    email_messages = models.BooleanField(default=True)
    email_offers = models.BooleanField(default=True)
    email_reviews = models.BooleanField(default=True)
    email_followers = models.BooleanField(default=False)
    email_new_listings = models.BooleanField(default=True)
    email_price_drops = models.BooleanField(default=True)
    email_saved_searches = models.BooleanField(default=True)
    
    # In-app preferences (all default to True)
    app_messages = models.BooleanField(default=True)
    app_offers = models.BooleanField(default=True)
    app_reviews = models.BooleanField(default=True)
    app_followers = models.BooleanField(default=True)
    app_new_listings = models.BooleanField(default=True)
    app_price_drops = models.BooleanField(default=True)
    app_saved_searches = models.BooleanField(default=True)
    
    def __str__(self):
        return f"Notification preferences for {self.user.username}"
