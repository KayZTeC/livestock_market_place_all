import uuid
from decimal import Decimal

from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator

from item.models import Item


class Offer(models.Model):
    """An offer/bid on an item."""
    
    class OfferStatus(models.TextChoices):
        PENDING = 'pending', 'Pending'
        ACCEPTED = 'accepted', 'Accepted'
        REJECTED = 'rejected', 'Rejected'
        COUNTERED = 'countered', 'Countered'
        EXPIRED = 'expired', 'Expired'
        WITHDRAWN = 'withdrawn', 'Withdrawn'
    
    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name='offers')
    buyer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='offers_made')
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    message = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=OfferStatus.choices, default=OfferStatus.PENDING)
    
    # For counter offers
    counter_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    counter_message = models.TextField(blank=True)
    
    expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['item', 'status']),
            models.Index(fields=['buyer', 'status']),
        ]
    
    def __str__(self):
        return f"${self.amount} offer on {self.item.name} by {self.buyer.username}"
    
    def accept(self):
        self.status = self.OfferStatus.ACCEPTED
        self.save(update_fields=['status', 'updated_at'])
    
    def reject(self):
        self.status = self.OfferStatus.REJECTED
        self.save(update_fields=['status', 'updated_at'])
    
    def counter(self, amount, message=''):
        self.status = self.OfferStatus.COUNTERED
        self.counter_amount = amount
        self.counter_message = message
        self.save(update_fields=['status', 'counter_amount', 'counter_message', 'updated_at'])
    
    def withdraw(self):
        self.status = self.OfferStatus.WITHDRAWN
        self.save(update_fields=['status', 'updated_at'])


class Order(models.Model):
    """A completed transaction/order."""
    
    class OrderStatus(models.TextChoices):
        PENDING_PAYMENT = 'pending_payment', 'Pending Payment'
        PAID = 'paid', 'Paid'
        PROCESSING = 'processing', 'Processing'
        SHIPPED = 'shipped', 'Shipped'
        DELIVERED = 'delivered', 'Delivered'
        COMPLETED = 'completed', 'Completed'
        CANCELLED = 'cancelled', 'Cancelled'
        REFUNDED = 'refunded', 'Refunded'
        DISPUTED = 'disputed', 'Disputed'
    
    class PaymentMethod(models.TextChoices):
        STRIPE = 'stripe', 'Credit/Debit Card (Stripe)'
        PAYPAL = 'paypal', 'PayPal'
        BANK_TRANSFER = 'bank_transfer', 'Bank Transfer'
        CASH = 'cash', 'Cash on Pickup'
    
    order_number = models.CharField(max_length=32, unique=True, editable=False)
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name='orders')
    buyer = models.ForeignKey(User, on_delete=models.PROTECT, related_name='purchases')
    seller = models.ForeignKey(User, on_delete=models.PROTECT, related_name='sales')
    offer = models.OneToOneField(Offer, on_delete=models.SET_NULL, null=True, blank=True, related_name='order')
    
    # Pricing
    item_price = models.DecimalField(max_digits=10, decimal_places=2)
    final_price = models.DecimalField(max_digits=10, decimal_places=2)  # After negotiation
    platform_fee = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    
    # Status and payment
    status = models.CharField(max_length=20, choices=OrderStatus.choices, default=OrderStatus.PENDING_PAYMENT)
    payment_method = models.CharField(max_length=20, choices=PaymentMethod.choices, null=True, blank=True)
    payment_id = models.CharField(max_length=255, blank=True)  # External payment reference
    
    # Shipping/Pickup
    shipping_address = models.TextField(blank=True)
    shipping_notes = models.TextField(blank=True)
    tracking_number = models.CharField(max_length=100, blank=True)
    
    # Timestamps
    paid_at = models.DateTimeField(null=True, blank=True)
    shipped_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['buyer', 'status']),
            models.Index(fields=['seller', 'status']),
            models.Index(fields=['order_number']),
        ]
    
    def __str__(self):
        return f"Order {self.order_number}"
    
    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = self._generate_order_number()
        super().save(*args, **kwargs)
    
    def _generate_order_number(self):
        return f"ORD-{uuid.uuid4().hex[:8].upper()}"


class CartItem(models.Model):
    """Shopping cart item."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='cart_items')
    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name='cart_entries')
    added_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['user', 'item']
        ordering = ['-added_at']
    
    def __str__(self):
        return f"{self.item.name} in {self.user.username}'s cart"


class Wishlist(models.Model):
    """User's wishlist/favorites."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='wishlist_items')
    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name='wishlisted_by')
    notify_price_drop = models.BooleanField(default=True)
    price_when_added = models.DecimalField(max_digits=10, decimal_places=2)
    added_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['user', 'item']
        ordering = ['-added_at']
    
    def __str__(self):
        return f"{self.item.name} in {self.user.username}'s wishlist"


class SavedSearch(models.Model):
    """Saved search for notifications when matching items are posted."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='saved_searches')
    name = models.CharField(max_length=100)
    query = models.CharField(max_length=255, blank=True)
    category = models.ForeignKey('item.Category', on_delete=models.SET_NULL, null=True, blank=True)
    min_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    max_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    location = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)
    last_notified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name_plural = 'Saved searches'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} by {self.user.username}"
