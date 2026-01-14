from django.contrib.auth.models import User
from django.db import models
from django.core.validators import FileExtensionValidator, MinValueValidator
from django.core.exceptions import ValidationError
from django.conf import settings
from django.utils import timezone
from decimal import Decimal


def validate_image_size(image):
    """Validate that uploaded image doesn't exceed max size."""
    max_size = getattr(settings, 'MAX_UPLOAD_SIZE', 5 * 1024 * 1024)  # 5MB default
    if image.size > max_size:
        raise ValidationError(f'Image file too large. Maximum size is {max_size // (1024 * 1024)}MB.')


def validate_image_type(image):
    """Validate that uploaded image is an allowed type."""
    allowed_types = getattr(settings, 'ALLOWED_IMAGE_TYPES', ['image/jpeg', 'image/png', 'image/gif', 'image/webp'])
    if hasattr(image, 'content_type') and image.content_type not in allowed_types:
        raise ValidationError(f'Invalid image type. Allowed types: {", ".join(allowed_types)}')


class Category(models.Model):
    name = models.CharField(max_length=225)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='category_images', blank=True, null=True)
    
    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Categories'
        
    def __str__(self):
        return self.name 
    

class Item(models.Model):
    """Livestock item listing."""
    
    class ItemStatus(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        ACTIVE = 'active', 'Active'
        SOLD = 'sold', 'Sold'
        EXPIRED = 'expired', 'Expired'
        ARCHIVED = 'archived', 'Archived'
    
    category = models.ForeignKey(Category, related_name='items', on_delete=models.CASCADE)
    name = models.CharField(max_length=255, db_index=True)
    description = models.TextField(blank=True, null=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    original_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)  # For price drop tracking
    image = models.ImageField(
        upload_to='items_images', 
        blank=True, 
        null=True,
        validators=[
            FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png', 'gif', 'webp']),
            validate_image_size,
            validate_image_type,
        ]
    )
    
    # Item attributes for livestock
    breed = models.CharField(max_length=100, blank=True)
    age = models.CharField(max_length=50, blank=True)  # e.g., "2 years", "6 months"
    weight = models.CharField(max_length=50, blank=True)  # e.g., "500 lbs", "200 kg"
    gender = models.CharField(max_length=20, blank=True)
    health_status = models.CharField(max_length=100, blank=True)
    vaccination_status = models.CharField(max_length=255, blank=True)
    registration_number = models.CharField(max_length=100, blank=True)
    
    # Location
    location = models.CharField(max_length=255, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    
    # Status
    status = models.CharField(max_length=20, choices=ItemStatus.choices, default=ItemStatus.ACTIVE)
    is_sold = models.BooleanField(default=False, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)
    is_featured = models.BooleanField(default=False)
    is_negotiable = models.BooleanField(default=True)
    
    # Analytics
    view_count = models.PositiveIntegerField(default=0)
    
    # Expiry
    expires_at = models.DateTimeField(null=True, blank=True)
    
    created_by = models.ForeignKey(User, related_name='items', on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['is_sold', 'is_active']),
            models.Index(fields=['category', 'is_sold', 'is_active']),
            models.Index(fields=['created_by', 'is_active']),
            models.Index(fields=['status', 'is_active']),
            models.Index(fields=['location']),
            models.Index(fields=['is_featured', 'is_active']),
        ]
    
    def __str__(self):
        return self.name
    
    def soft_delete(self):
        """Soft delete the item instead of removing from database."""
        self.is_active = False
        self.status = self.ItemStatus.ARCHIVED
        self.save(update_fields=['is_active', 'status', 'updated_at'])
    
    def restore(self):
        """Restore a soft-deleted item."""
        self.is_active = True
        self.status = self.ItemStatus.ACTIVE
        self.save(update_fields=['is_active', 'status', 'updated_at'])
    
    def mark_sold(self):
        """Mark item as sold."""
        self.is_sold = True
        self.status = self.ItemStatus.SOLD
        self.save(update_fields=['is_sold', 'status', 'updated_at'])
    
    def increment_view(self):
        """Increment view counter."""
        self.view_count += 1
        self.save(update_fields=['view_count'])
    
    def update_price(self, new_price):
        """Update price and track original for price drop notifications."""
        if self.original_price is None:
            self.original_price = self.price
        self.price = new_price
        self.save(update_fields=['price', 'original_price', 'updated_at'])
    
    @property
    def is_expired(self):
        """Check if item listing has expired."""
        if self.expires_at:
            return timezone.now() > self.expires_at
        return False
    
    @property
    def price_dropped(self):
        """Check if price has dropped from original."""
        if self.original_price:
            return self.price < self.original_price
        return False


class ItemImage(models.Model):
    """Additional images for an item."""
    item = models.ForeignKey(Item, related_name='images', on_delete=models.CASCADE)
    image = models.ImageField(
        upload_to='items_images',
        validators=[
            FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png', 'gif', 'webp']),
            validate_image_size,
            validate_image_type,
        ]
    )
    caption = models.CharField(max_length=255, blank=True)
    is_primary = models.BooleanField(default=False)
    order = models.PositiveSmallIntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['order', '-uploaded_at']
    
    def __str__(self):
        return f"Image for {self.item.name}"


class ItemView(models.Model):
    """Track individual item views for analytics."""
    item = models.ForeignKey(Item, related_name='views', on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=500, blank=True)
    referrer = models.URLField(blank=True)
    viewed_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-viewed_at']
    
    def __str__(self):
        return f"View of {self.item.name} at {self.viewed_at}"    