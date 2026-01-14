from rest_framework import serializers
from django.contrib.auth.models import User

from item.models import Category, Item
from farmer.models import Profile, Follow, Review
from orders.models import Offer, Order, Wishlist
from conversation.models import Conversation, Message
from notifications.models import Notification


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model."""
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'date_joined']
        read_only_fields = ['date_joined']


class ProfileSerializer(serializers.ModelSerializer):
    """Serializer for Profile model."""
    user = UserSerializer(read_only=True)
    full_address = serializers.ReadOnlyField()
    rating = serializers.ReadOnlyField()
    total_reviews = serializers.ReadOnlyField()
    follower_count = serializers.ReadOnlyField()
    following_count = serializers.ReadOnlyField()
    
    class Meta:
        model = Profile
        fields = [
            'id', 'user', 'phone', 'address', 'city', 'state', 'country', 'zip_code',
            'bio', 'avatar', 'business_name', 'website', 'is_verified',
            'full_address', 'rating', 'total_reviews', 'follower_count', 'following_count',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at', 'is_verified']


class CategorySerializer(serializers.ModelSerializer):
    """Serializer for Category model."""
    items_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Category
        fields = ['id', 'name', 'description', 'image', 'items_count']
    
    def get_items_count(self, obj):
        return obj.items.filter(is_sold=False, is_active=True).count()


class ItemListSerializer(serializers.ModelSerializer):
    """Serializer for Item list view (minimal data)."""
    category_name = serializers.CharField(source='category.name', read_only=True)
    seller_name = serializers.CharField(source='created_by.username', read_only=True)
    
    class Meta:
        model = Item
        fields = [
            'id', 'name', 'price', 'image', 'category', 'category_name', 
            'seller_name', 'status', 'is_sold', 'is_featured', 'location', 'created_at'
        ]


class ItemDetailSerializer(serializers.ModelSerializer):
    """Serializer for Item detail view (full data)."""
    category = CategorySerializer(read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), 
        source='category', 
        write_only=True
    )
    created_by = UserSerializer(read_only=True)
    
    class Meta:
        model = Item
        fields = [
            'id', 'name', 'description', 'price', 'original_price', 'image', 
            'category', 'category_id', 'status', 'is_sold', 'is_active', 'is_featured',
            'breed', 'age', 'weight', 'gender', 'health_status', 'vaccination_status',
            'registration_number', 'location', 'latitude', 'longitude',
            'is_negotiable', 'view_count', 'expires_at',
            'created_by', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_by', 'created_at', 'updated_at', 'is_active', 'view_count']


class ItemCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating new items."""
    
    class Meta:
        model = Item
        fields = [
            'id', 'name', 'description', 'price', 'image', 'category',
            'breed', 'age', 'weight', 'gender', 'health_status', 'vaccination_status',
            'registration_number', 'location', 'is_negotiable'
        ]
    
    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for user registration."""
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True)
    
    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'password_confirm', 'first_name', 'last_name']
    
    def validate(self, data):
        if data['password'] != data['password_confirm']:
            raise serializers.ValidationError({'password_confirm': 'Passwords do not match.'})
        return data
    
    def create(self, validated_data):
        validated_data.pop('password_confirm')
        user = User.objects.create_user(**validated_data)
        return user


# ============== OFFER/ORDER SERIALIZERS ==============

class OfferSerializer(serializers.ModelSerializer):
    """Serializer for Offer model."""
    item = ItemListSerializer(read_only=True)
    item_id = serializers.PrimaryKeyRelatedField(
        queryset=Item.objects.filter(is_active=True),
        source='item',
        write_only=True
    )
    buyer = UserSerializer(read_only=True)
    seller = UserSerializer(read_only=True)
    
    class Meta:
        model = Offer
        fields = [
            'id', 'item', 'item_id', 'buyer', 'seller',
            'amount', 'counter_amount', 'message', 'status',
            'expires_at', 'created_at', 'updated_at'
        ]
        read_only_fields = ['buyer', 'seller', 'created_at', 'updated_at']
    
    def create(self, validated_data):
        item = validated_data['item']
        validated_data['buyer'] = self.context['request'].user
        validated_data['seller'] = item.created_by
        return super().create(validated_data)


class OrderSerializer(serializers.ModelSerializer):
    """Serializer for Order model."""
    item = ItemListSerializer(read_only=True)
    buyer = UserSerializer(read_only=True)
    seller = UserSerializer(read_only=True)
    
    class Meta:
        model = Order
        fields = [
            'id', 'order_number', 'item', 'buyer', 'seller',
            'offer', 'status', 'total_amount',
            'shipping_address', 'shipping_city', 'shipping_state',
            'shipping_zip', 'shipping_country', 'notes',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['order_number', 'created_at', 'updated_at']


# ============== WISHLIST SERIALIZER ==============

class WishlistSerializer(serializers.ModelSerializer):
    """Serializer for Wishlist model."""
    item = ItemListSerializer(read_only=True)
    item_id = serializers.PrimaryKeyRelatedField(
        queryset=Item.objects.filter(is_active=True),
        source='item',
        write_only=True
    )
    price_dropped = serializers.SerializerMethodField()
    
    class Meta:
        model = Wishlist
        fields = ['id', 'item', 'item_id', 'price_when_added', 'price_dropped', 'notify_on_price_drop', 'added_at']
        read_only_fields = ['price_when_added', 'added_at']
    
    def get_price_dropped(self, obj):
        return obj.item.price < obj.price_when_added
    
    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        validated_data['price_when_added'] = validated_data['item'].price
        return super().create(validated_data)


# ============== FOLLOW/REVIEW SERIALIZERS ==============

class FollowSerializer(serializers.ModelSerializer):
    """Serializer for Follow model."""
    follower = UserSerializer(read_only=True)
    following = UserSerializer(read_only=True)
    
    class Meta:
        model = Follow
        fields = ['id', 'follower', 'following', 'created_at']


class ReviewSerializer(serializers.ModelSerializer):
    """Serializer for Review model."""
    reviewer = UserSerializer(read_only=True)
    seller = UserSerializer(read_only=True)
    
    class Meta:
        model = Review
        fields = [
            'id', 'reviewer', 'seller', 'order', 'rating', 
            'title', 'comment', 'seller_response', 'seller_responded_at',
            'is_verified_purchase', 'created_at'
        ]
        read_only_fields = ['reviewer', 'is_verified_purchase', 'created_at']


# ============== MESSAGING SERIALIZERS ==============

class MessageSerializer(serializers.ModelSerializer):
    """Serializer for Message model."""
    sender = UserSerializer(read_only=True)
    
    class Meta:
        model = Message
        fields = ['id', 'sender', 'content', 'is_read', 'created_at']
        read_only_fields = ['sender', 'is_read', 'created_at']


class ConversationSerializer(serializers.ModelSerializer):
    """Serializer for Conversation model."""
    members = UserSerializer(many=True, read_only=True)
    item = ItemListSerializer(read_only=True)
    messages = MessageSerializer(many=True, read_only=True)
    unread_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Conversation
        fields = ['id', 'item', 'members', 'messages', 'unread_count', 'created_at', 'modified_at']
    
    def get_unread_count(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.messages.filter(is_read=False).exclude(sender=request.user).count()
        return 0


class ConversationListSerializer(serializers.ModelSerializer):
    """Minimal serializer for Conversation list view."""
    item = ItemListSerializer(read_only=True)
    last_message = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Conversation
        fields = ['id', 'item', 'last_message', 'unread_count', 'modified_at']
    
    def get_last_message(self, obj):
        last_msg = obj.messages.last()
        if last_msg:
            return {
                'content': last_msg.content[:50],
                'sender': last_msg.sender.username,
                'created_at': last_msg.created_at
            }
        return None
    
    def get_unread_count(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.messages.filter(is_read=False).exclude(sender=request.user).count()
        return 0


# ============== NOTIFICATION SERIALIZER ==============

class NotificationSerializer(serializers.ModelSerializer):
    """Serializer for Notification model."""
    
    class Meta:
        model = Notification
        fields = ['id', 'notification_type', 'title', 'message', 'link', 'is_read', 'created_at']
        read_only_fields = ['notification_type', 'title', 'message', 'link', 'created_at']
