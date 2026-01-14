from django.contrib import admin
from .models import Offer, Order, CartItem, Wishlist, SavedSearch


@admin.register(Offer)
class OfferAdmin(admin.ModelAdmin):
    list_display = ['id', 'item', 'buyer', 'amount', 'status', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['item__name', 'buyer__username']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'item', 'buyer', 'seller', 'final_price', 'status', 'created_at']
    list_filter = ['status', 'payment_method', 'created_at']
    search_fields = ['order_number', 'item__name', 'buyer__username', 'seller__username']
    readonly_fields = ['order_number', 'created_at', 'updated_at']


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ['user', 'item', 'added_at']
    search_fields = ['user__username', 'item__name']


@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    list_display = ['user', 'item', 'notify_price_drop', 'added_at']
    list_filter = ['notify_price_drop', 'added_at']
    search_fields = ['user__username', 'item__name']


@admin.register(SavedSearch)
class SavedSearchAdmin(admin.ModelAdmin):
    list_display = ['name', 'user', 'query', 'category', 'is_active', 'created_at']
    list_filter = ['is_active', 'category', 'created_at']
    search_fields = ['name', 'user__username', 'query']
