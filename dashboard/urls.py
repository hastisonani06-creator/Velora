from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.dashboard_home, name='home'),

    # Product URLs
    path('products/', views.admin_product_list, name='products'),
    path('products/add/', views.admin_product_add, name='product_add'),
    path('products/edit/<int:pk>/', views.admin_product_edit, name='product_edit'),
    path('products/delete/<int:pk>/', views.admin_product_delete, name='product_delete'),
    path('products/stock/<int:pk>/', views.admin_stock_update, name='stock_update'),

    # Category URLs
    path('categories/', views.admin_category_list, name='categories'),
    path('categories/add/', views.admin_category_add, name='category_add'),
    path('categories/edit/<int:pk>/', views.admin_category_edit, name='category_edit'),
    path('categories/delete/<int:pk>/', views.admin_category_delete, name='category_delete'),

    # Order URLs
    path('orders/', views.admin_order_list, name='orders'),
    path('orders/detail/<str:order_number>/', views.admin_order_detail, name='order_detail'),

    # Customer URLs
    path('customers/', views.admin_customer_list, name='customers'),
    path('customers/toggle/<int:pk>/', views.admin_customer_toggle_active, name='customer_toggle'),

    # Review URLs
    path('reviews/', views.admin_review_list, name='reviews'),
    path('reviews/delete/<int:pk>/', views.admin_review_delete, name='review_delete'),
]
