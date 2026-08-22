from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    path('checkout/', views.checkout_view, name='checkout'),
    path('place-order/', views.place_order_view, name='place_order'),
    path('success/<str:order_number>/', views.order_success_view, name='success'),
    path('history/', views.order_history_view, name='history'),
    path('detail/<str:order_number>/', views.order_detail_view, name='detail'),
    path('cancel/<str:order_number>/', views.order_cancel_view, name='cancel'),
]
