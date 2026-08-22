from django.urls import path
from . import views

app_name = 'wishlist'

urlpatterns = [
    path('', views.wishlist_view, name='wishlist'),
    path('toggle/<int:product_id>/', views.wishlist_toggle_view, name='toggle'),
    path('move-to-cart/<int:item_id>/', views.wishlist_move_to_cart_view, name='move_to_cart'),
]
