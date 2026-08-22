from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('admin-login/', views.admin_login_view, name='admin_login'),
    path('logout/', views.logout_view, name='logout'),
    path('admin-logout/', views.admin_logout_view, name='admin_logout'),
    path('verify-email/<str:uidb64>/<str:token>/', views.verify_email_confirm_view, name='verify_email'),
    path('reject-email/<str:uidb64>/<str:token>/', views.reject_email_confirm_view, name='reject_email'),
    path('dev-verify-email/<int:user_id>/', views.dev_verify_email_view, name='dev_verify_email'),
    path('api/check-verification-status/', views.check_verification_status_api, name='check_verification_status'),
    path('resend-verification/', views.resend_verification_email_view, name='resend_verification'),
    path('forgot-password/', views.forgot_password_view, name='forgot_password'),
    path('verify-reset-otp/', views.verify_reset_otp_view, name='verify_reset_otp'),
    path('reset-password/', views.reset_password_view, name='reset_password'),
    path('access-denied/', views.access_denied_view, name='access_denied'),
    path('profile/', views.profile_view, name='profile'),
    path('change-password/', views.change_password_view, name='change_password'),
    path('address/add/', views.address_add_view, name='address_add'),
    path('address/delete/<int:pk>/', views.address_delete_view, name='address_delete'),
]
