from rest_framework import viewsets, status, permissions, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.pagination import PageNumberPagination
from django.contrib.auth.models import User
from django.db.models import Q

from item.models import Category, Item
from farmer.models import Profile, Follow, Review
from orders.models import Offer, Order, Wishlist
from conversation.models import Conversation, Message
from notifications.models import Notification
from .serializers import (
    UserSerializer, ProfileSerializer, CategorySerializer,
    ItemListSerializer, ItemDetailSerializer, ItemCreateSerializer,
    UserRegistrationSerializer, OfferSerializer, OrderSerializer,
    WishlistSerializer, FollowSerializer, ReviewSerializer,
    ConversationSerializer, ConversationListSerializer, MessageSerializer,
    NotificationSerializer
)


class StandardResultsSetPagination(PageNumberPagination):
    """Standard pagination for API results."""
    page_size = 12
    page_size_query_param = 'page_size'
    max_page_size = 100


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """API endpoint for categories (read-only)."""
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [permissions.AllowAny]


class ItemViewSet(viewsets.ModelViewSet):
    """API endpoint for items."""
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'description']
    ordering_fields = ['price', 'created_at', 'name']
    ordering = ['-created_at']
    
    def get_queryset(self):
        queryset = Item.objects.filter(is_active=True)
        
        # Filter by sold status
        is_sold = self.request.query_params.get('is_sold')
        if is_sold is not None:
            queryset = queryset.filter(is_sold=is_sold.lower() == 'true')
        else:
            # Default to showing only unsold items
            queryset = queryset.filter(is_sold=False)
        
        # Filter by category
        category_id = self.request.query_params.get('category')
        if category_id:
            queryset = queryset.filter(category_id=category_id)
        
        # Filter by price range
        min_price = self.request.query_params.get('min_price')
        max_price = self.request.query_params.get('max_price')
        if min_price:
            queryset = queryset.filter(price__gte=min_price)
        if max_price:
            queryset = queryset.filter(price__lte=max_price)
        
        return queryset
    
    def get_serializer_class(self):
        if self.action == 'list':
            return ItemListSerializer
        elif self.action == 'create':
            return ItemCreateSerializer
        return ItemDetailSerializer
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated()]
    
    def perform_destroy(self, instance):
        """Soft delete instead of hard delete."""
        instance.soft_delete()
    
    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def my_items(self, request):
        """Get current user's items."""
        queryset = Item.objects.filter(
            created_by=request.user, 
            is_active=True
        ).order_by('-created_at')
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = ItemListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = ItemListSerializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def mark_sold(self, request, pk=None):
        """Mark an item as sold."""
        item = self.get_object()
        if item.created_by != request.user:
            return Response(
                {'error': 'You can only mark your own items as sold.'},
                status=status.HTTP_403_FORBIDDEN
            )
        item.is_sold = True
        item.save()
        return Response({'status': 'Item marked as sold.'})
    
    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def restore(self, request, pk=None):
        """Restore a soft-deleted item."""
        item = Item.objects.filter(pk=pk, created_by=request.user, is_active=False).first()
        if not item:
            return Response(
                {'error': 'Item not found or not deleted.'},
                status=status.HTTP_404_NOT_FOUND
            )
        item.restore()
        return Response({'status': 'Item restored.'})


class ProfileViewSet(viewsets.ModelViewSet):
    """API endpoint for user profiles."""
    serializer_class = ProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return Profile.objects.filter(user=self.request.user)
    
    @action(detail=False, methods=['get', 'put', 'patch'])
    def me(self, request):
        """Get or update current user's profile."""
        profile = request.user.profile
        
        if request.method == 'GET':
            serializer = ProfileSerializer(profile)
            return Response(serializer.data)
        
        serializer = ProfileSerializer(profile, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class RegisterView(APIView):
    """API endpoint for user registration."""
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response(
                UserSerializer(user).data,
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CurrentUserView(APIView):
    """API endpoint to get current authenticated user."""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)


# ============== OFFER/ORDER VIEWSETS ==============

class OfferViewSet(viewsets.ModelViewSet):
    """API endpoint for offers."""
    serializer_class = OfferSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = StandardResultsSetPagination
    
    def get_queryset(self):
        user = self.request.user
        return Offer.objects.filter(
            Q(buyer=user) | Q(seller=user)
        ).order_by('-created_at')
    
    @action(detail=True, methods=['post'])
    def accept(self, request, pk=None):
        """Accept an offer."""
        offer = self.get_object()
        if offer.seller != request.user:
            return Response(
                {'error': 'Only the seller can accept offers.'},
                status=status.HTTP_403_FORBIDDEN
            )
        if offer.status not in ['pending', 'countered']:
            return Response(
                {'error': 'This offer cannot be accepted.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        offer.status = 'accepted'
        offer.save()
        
        # Create order
        Order.objects.create(
            buyer=offer.buyer,
            seller=offer.seller,
            item=offer.item,
            offer=offer,
            total_amount=offer.counter_amount or offer.amount
        )
        
        # Mark item as sold
        offer.item.status = 'sold'
        offer.item.is_active = False
        offer.item.save()
        
        return Response({'status': 'Offer accepted, order created.'})
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Reject an offer."""
        offer = self.get_object()
        if offer.seller != request.user:
            return Response(
                {'error': 'Only the seller can reject offers.'},
                status=status.HTTP_403_FORBIDDEN
            )
        offer.status = 'rejected'
        offer.save()
        return Response({'status': 'Offer rejected.'})
    
    @action(detail=True, methods=['post'])
    def counter(self, request, pk=None):
        """Make a counter offer."""
        offer = self.get_object()
        if offer.seller != request.user:
            return Response(
                {'error': 'Only the seller can counter offers.'},
                status=status.HTTP_403_FORBIDDEN
            )
        counter_amount = request.data.get('counter_amount')
        if not counter_amount:
            return Response(
                {'error': 'Counter amount is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        offer.counter_amount = counter_amount
        offer.status = 'countered'
        offer.save()
        return Response(OfferSerializer(offer).data)


class OrderViewSet(viewsets.ReadOnlyModelViewSet):
    """API endpoint for orders (read-only, created via offer acceptance)."""
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = StandardResultsSetPagination
    
    def get_queryset(self):
        user = self.request.user
        return Order.objects.filter(
            Q(buyer=user) | Q(seller=user)
        ).order_by('-created_at')
    
    @action(detail=True, methods=['post'])
    def update_status(self, request, pk=None):
        """Update order status (seller only)."""
        order = self.get_object()
        if order.seller != request.user:
            return Response(
                {'error': 'Only the seller can update order status.'},
                status=status.HTTP_403_FORBIDDEN
            )
        new_status = request.data.get('status')
        if new_status not in ['confirmed', 'shipped', 'delivered', 'cancelled']:
            return Response(
                {'error': 'Invalid status.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        order.status = new_status
        order.save()
        return Response(OrderSerializer(order).data)


class WishlistViewSet(viewsets.ModelViewSet):
    """API endpoint for wishlists."""
    serializer_class = WishlistSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return Wishlist.objects.filter(user=self.request.user)
    
    def get_serializer_context(self):
        return {'request': self.request}


# ============== MESSAGING VIEWSETS ==============

class ConversationViewSet(viewsets.ReadOnlyModelViewSet):
    """API endpoint for conversations."""
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = StandardResultsSetPagination
    
    def get_queryset(self):
        return Conversation.objects.filter(
            members=self.request.user
        ).order_by('-modified_at')
    
    def get_serializer_class(self):
        if self.action == 'list':
            return ConversationListSerializer
        return ConversationSerializer
    
    @action(detail=True, methods=['post'])
    def send_message(self, request, pk=None):
        """Send a message in a conversation."""
        conversation = self.get_object()
        content = request.data.get('content')
        if not content:
            return Response(
                {'error': 'Message content is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        message = Message.objects.create(
            conversation=conversation,
            sender=request.user,
            content=content
        )
        conversation.save()  # Update modified_at
        
        return Response(MessageSerializer(message).data, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        """Mark all messages as read."""
        conversation = self.get_object()
        conversation.messages.filter(
            is_read=False
        ).exclude(sender=request.user).update(is_read=True)
        return Response({'status': 'Messages marked as read.'})


# ============== FOLLOW/REVIEW VIEWSETS ==============

class FollowViewSet(viewsets.ModelViewSet):
    """API endpoint for following users."""
    serializer_class = FollowSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return Follow.objects.filter(follower=self.request.user)
    
    @action(detail=False, methods=['post'])
    def follow(self, request):
        """Follow a user."""
        username = request.data.get('username')
        if not username:
            return Response(
                {'error': 'Username is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            user_to_follow = User.objects.get(username=username)
        except User.DoesNotExist:
            return Response(
                {'error': 'User not found.'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        if user_to_follow == request.user:
            return Response(
                {'error': "You can't follow yourself."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        follow, created = Follow.objects.get_or_create(
            follower=request.user,
            following=user_to_follow
        )
        
        if created:
            return Response(
                {'status': f'Now following {username}.'},
                status=status.HTTP_201_CREATED
            )
        return Response({'status': f'Already following {username}.'})
    
    @action(detail=False, methods=['post'])
    def unfollow(self, request):
        """Unfollow a user."""
        username = request.data.get('username')
        if not username:
            return Response(
                {'error': 'Username is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            user_to_unfollow = User.objects.get(username=username)
        except User.DoesNotExist:
            return Response(
                {'error': 'User not found.'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        Follow.objects.filter(
            follower=request.user,
            following=user_to_unfollow
        ).delete()
        
        return Response({'status': f'Unfollowed {username}.'})
    
    @action(detail=False, methods=['get'])
    def followers(self, request):
        """Get current user's followers."""
        followers = Follow.objects.filter(following=request.user)
        serializer = FollowSerializer(followers, many=True)
        return Response(serializer.data)


class ReviewViewSet(viewsets.ModelViewSet):
    """API endpoint for reviews."""
    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = StandardResultsSetPagination
    
    def get_queryset(self):
        username = self.request.query_params.get('seller')
        if username:
            return Review.objects.filter(seller__username=username)
        return Review.objects.filter(
            Q(reviewer=self.request.user) | Q(seller=self.request.user)
        )


# ============== NOTIFICATION VIEWSET ==============

class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    """API endpoint for notifications."""
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = StandardResultsSetPagination
    
    def get_queryset(self):
        return Notification.objects.filter(
            user=self.request.user
        ).order_by('-created_at')
    
    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        """Mark a notification as read."""
        notification = self.get_object()
        notification.is_read = True
        notification.save()
        return Response({'status': 'Notification marked as read.'})
    
    @action(detail=False, methods=['post'])
    def mark_all_read(self, request):
        """Mark all notifications as read."""
        self.get_queryset().filter(is_read=False).update(is_read=True)
        return Response({'status': 'All notifications marked as read.'})
    
    @action(detail=False, methods=['get'])
    def unread_count(self, request):
        """Get unread notification count."""
        count = self.get_queryset().filter(is_read=False).count()
        return Response({'unread_count': count})
