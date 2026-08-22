from django.urls import path
from . import views

app_name = 'products'

urlpatterns = [
    path('', views.home_view, name='home'),
    path('shop/', views.product_list_view, name='shop'),
    path('product/<slug:slug>/', views.product_detail_view, name='detail'),
]
