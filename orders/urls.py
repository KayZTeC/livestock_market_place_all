from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    # Offers
    path('offers/', views.my_offers, name='my_offers'),
    path('offers/make/<int:item_pk>/', views.make_offer, name='make_offer'),
    path('offers/<int:pk>/', views.offer_detail, name='offer_detail'),
    path('offers/<int:pk>/respond/', views.respond_to_offer, name='respond_offer'),
    path('offers/<int:pk>/accept-counter/', views.accept_counter_offer, name='accept_counter'),
    
    # Orders
    path('', views.my_orders, name='my_orders'),
    path('<int:pk>/', views.order_detail, name='order_detail'),
    path('<int:pk>/status/', views.update_order_status, name='update_status'),
    
    # Wishlist
    path('wishlist/', views.wishlist, name='wishlist'),
    path('wishlist/add/<int:item_pk>/', views.add_to_wishlist, name='add_wishlist'),
    path('wishlist/remove/<int:item_pk>/', views.remove_from_wishlist, name='remove_wishlist'),
    
    # Saved Searches
    path('searches/', views.saved_searches, name='saved_searches'),
    path('searches/save/', views.save_search, name='save_search'),
    path('searches/<int:pk>/delete/', views.delete_saved_search, name='delete_search'),
    
    # Reviews
    path('<int:order_pk>/review/', views.leave_review, name='leave_review'),
]
