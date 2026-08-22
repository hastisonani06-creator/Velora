import random
import time
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.contrib import messages
from django.core.mail import send_mail, EmailMultiAlternatives
from django.http import JsonResponse
from django.urls import reverse
from django.conf import settings

from .models import CustomUser, Address
from .decorators import add_no_cache_headers


def check_verification_status_api(request):
    """
    API endpoint to check if an email has been verified.
    Auto-logs in user if verified and returns redirect URL.
    """
    email = request.GET.get('email', '').strip().lower()
    if not email:
        return JsonResponse({'verified': False, 'error': 'Email required'})

    try:
        user = CustomUser.objects.get(email=email, is_active=True)
        if user.email_verified:
            if not request.user.is_authenticated:
                login(request, user)
            return JsonResponse({
                'verified': True,
                'redirect_url': reverse('products:home')
            })
    except CustomUser.DoesNotExist:
        pass

    return JsonResponse({'verified': False})



def send_verification_email(request, user):
    """Generates and sends an HTML email with Accept and Reject buttons to the registered user."""
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)

    verify_url = request.build_absolute_uri(
        f"/accounts/verify-email/{uid}/{token}/"
    )
    reject_url = request.build_absolute_uri(
        f"/accounts/reject-email/{uid}/{token}/"
    )

    subject = "Account Verification Request - Velora Store"
    text_content = (
        f"Hello {user.first_name or user.username},\n\n"
        f"Thank you for registering at Velora Store!\n"
        f"To Accept & Verify your account: {verify_url}\n\n"
        f"To Reject & Cancel this request: {reject_url}\n\n"
        f"Regards,\nVelora Store Team"
    )

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <style>
            body {{ font-family: 'Segoe UI', Arial, sans-serif; background-color: #f4f6f9; margin: 0; padding: 20px; }}
            .container {{ max-width: 580px; margin: 0 auto; background: #ffffff; border-radius: 12px; padding: 30px; border: 1px solid #e1e8ed; box-shadow: 0 4px 12px rgba(0,0,0,0.05); }}
            .header {{ text-align: center; padding-bottom: 20px; border-bottom: 2px solid #4f46e5; }}
            .header h1 {{ color: #1e293b; margin: 0; font-size: 24px; }}
            .content {{ padding: 25px 0; text-align: center; color: #334155; line-height: 1.6; }}
            .btn-group {{ margin: 30px 0; text-align: center; }}
            .btn-accept {{ display: inline-block; background-color: #10b981; color: #ffffff !important; padding: 14px 28px; text-decoration: none; font-weight: bold; border-radius: 50px; font-size: 15px; margin: 8px; box-shadow: 0 3px 6px rgba(16,185,129,0.3); }}
            .btn-reject {{ display: inline-block; background-color: #ef4444; color: #ffffff !important; padding: 14px 28px; text-decoration: none; font-weight: bold; border-radius: 50px; font-size: 15px; margin: 8px; box-shadow: 0 3px 6px rgba(239,68,68,0.3); }}
            .footer {{ text-align: center; font-size: 12px; color: #94a3b8; margin-top: 25px; border-top: 1px solid #f1f5f9; padding-top: 15px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>💎 Velora Store</h1>
            </div>
            <div class="content">
                <h2>Account Registration Request</h2>
                <p>Hello <strong>{user.first_name or user.username}</strong>,</p>
                <p>Thank you for signing up at Velora Store! Please respond to your account request below:</p>
                
                <div class="btn-group">
                    <a href="{verify_url}" class="btn-accept">✓ Accept & Verify Account</a>
                    <a href="{reject_url}" class="btn-reject">✕ Reject & Decline Request</a>
                </div>

                <p style="font-size: 13px; color: #64748b;">If you did not register for this account, click <strong>Reject</strong> above to cancel the request.</p>
            </div>
            <div class="footer">
                &copy; Velora Store. All rights reserved.
            </div>
        </div>
    </body>
    </html>
    """

    try:
        msg = EmailMultiAlternatives(
            subject,
            text_content,
            getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@velorastore.com'),
            [user.email]
        )
        msg.attach_alternative(html_content, "text/html")
        msg.send(fail_silently=True)
    except Exception as e:
        print("HTML email sending error:", e)


def reject_email_confirm_view(request, uidb64, token):
    """
    Email rejection handler. Cancels registration request and deletes unverified user.
    """
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = CustomUser.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, CustomUser.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        if not user.email_verified:
            user_email = user.email
            user.delete()
            messages.info(request, f"Registration request for '{user_email}' has been rejected and cancelled.")
        else:
            messages.warning(request, "This account is already verified.")
        return redirect('products:home')
    else:
        messages.error(request, "The rejection link is invalid or has expired.")
        return redirect('products:home')



def register_view(request):
    """
    Client registration view. Creates account with email_verified=False
    and sends email verification link.
    """
    if request.user.is_authenticated:
        return redirect('products:home')

    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        email = request.POST.get('email', '').strip().lower()
        mobile = request.POST.get('mobile_number', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not full_name or not email or not password:
            messages.error(request, "Please fill in all required fields.")
            return render(request, 'accounts/register.html')

        if password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return render(request, 'accounts/register.html')

        if len(password) < 6:
            messages.error(request, "Password must be at least 6 characters long.")
            return render(request, 'accounts/register.html')

        if CustomUser.objects.filter(email=email).exists():
            messages.error(request, "An account with this email already exists.")
            return render(request, 'accounts/register.html')

        name_parts = full_name.split(' ', 1)
        first_name = name_parts[0]
        last_name = name_parts[1] if len(name_parts) > 1 else ''

        username = email.split('@')[0]
        base_username = username
        counter = 1
        while CustomUser.objects.filter(username=username).exists():
            username = f"{base_username}{counter}"
            counter += 1

        # Strictly enforce user_type='customer' and email_verified=False
        user = CustomUser.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            mobile_number=mobile,
            user_type='customer',
            email_verified=False
        )

        send_verification_email(request, user)

        return render(request, 'accounts/verify_email_notice.html', {'email': email, 'unverified_user_id': user.pk})

    return render(request, 'accounts/register.html')


def dev_verify_email_view(request, user_id):
    """
    Direct instant email verification endpoint for development & testing.
    """
    user = get_object_or_404(CustomUser, pk=user_id)
    user.email_verified = True
    user.save()
    messages.success(request, f"Email address '{user.email}' verified successfully! You can now log in.")
    return redirect('accounts:login')


def verify_email_confirm_view(request, uidb64, token):
    """
    Email Verification link confirmation handler. Sets email_verified=True and auto-logs in user.
    """
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = CustomUser.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, CustomUser.DoesNotExist):
        user = None

    if user is not None:
        if user.email_verified:
            messages.info(request, "Your email address is already verified! Please log in.")
            return redirect('accounts:login')

        if default_token_generator.check_token(user, token):
            user.email_verified = True
            user.save()
            login(request, user)
            messages.success(request, f"Welcome {user.first_name or user.username}! Your email address has been verified successfully.")
            return redirect('products:home')

    messages.error(request, "The verification link is invalid or has expired.")
    return redirect('accounts:login')


def resend_verification_email_view(request):
    """
    Resends email verification link to unverified client account.
    """
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        if not email:
            messages.error(request, "Please enter your email address.")
            return redirect('accounts:login')

        try:
            user = CustomUser.objects.get(email=email, is_active=True)
            if user.email_verified:
                messages.info(request, "Your email address is already verified. Please log in.")
                return redirect('accounts:login')

            send_verification_email(request, user)
            messages.success(request, f"A new verification link has been sent to {email}. Please check your inbox.")
        except CustomUser.DoesNotExist:
            messages.info(request, "If an unverified account exists with that email, a new verification link has been sent.")

        return redirect('accounts:login')

    return redirect('accounts:login')


def login_view(request):
    """
    Client Login view. Requires role='customer' and email_verified=True.
    Blocks login if email is unverified and provides Resend link option.
    """
    if request.user.is_authenticated:
        if request.user.is_admin_user:
            return redirect('dashboard:home')
        return redirect('products:home')

    next_url = request.GET.get('next', 'products:home')

    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '')

        if not email or not password:
            messages.error(request, "Please enter email and password.")
            return render(request, 'accounts/login.html')

        user = authenticate(request, username=email, password=password)

        if user is not None:
            # Check user role - Block Admin credentials on Client Login page
            if user.is_admin_user:
                messages.error(request, "Administrator accounts must log in via the Admin Login page.")
                return render(request, 'accounts/login.html')

            # Email Verification Guard for Client accounts
            if not user.email_verified:
                messages.error(request, "Please verify your email address before logging in.")
                return render(request, 'accounts/login.html', {'unverified_email': email, 'unverified_user_id': user.pk})

            if not user.is_active:
                messages.error(request, "Your account has been deactivated. Please contact support.")
                return render(request, 'accounts/login.html')

            login(request, user)
            messages.success(request, f"Welcome back, {user.first_name or user.username}!")
            return redirect(next_url)
        else:
            messages.error(request, "Invalid email or password.")
            return render(request, 'accounts/login.html')

    return render(request, 'accounts/login.html')


def admin_login_view(request):
    """
    Admin Login view. Allows ONLY users whose role is 'admin' or is_staff/is_superuser.
    Auto-verifies admin email and rejects client users.
    """
    if request.user.is_authenticated:
        if request.user.is_admin_user:
            response = redirect('dashboard:home')
            return add_no_cache_headers(response)
        else:
            logout(request)

    next_url = request.GET.get('next', 'dashboard:home')

    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '')

        if not email or not password:
            messages.error(request, "Please enter admin email and password.")
            response = render(request, 'accounts/admin_login.html')
            return add_no_cache_headers(response)

        user = authenticate(request, username=email, password=password)

        if user is not None:
            # Role Check: Must be admin
            if not user.is_admin_user:
                messages.error(request, "Invalid admin credentials.")
                response = render(request, 'accounts/admin_login.html')
                return add_no_cache_headers(response)

            if not user.is_active:
                messages.error(request, "Admin account is deactivated.")
                response = render(request, 'accounts/admin_login.html')
                return add_no_cache_headers(response)

            # Auto verify admin email if needed
            if not user.email_verified:
                user.email_verified = True
                user.save()

            login(request, user)
            messages.success(request, f"Admin Authentication Successful. Welcome, {user.first_name or user.username}!")
            response = redirect(next_url)
            return add_no_cache_headers(response)
        else:
            messages.error(request, "Invalid admin credentials.")
            response = render(request, 'accounts/admin_login.html')
            return add_no_cache_headers(response)

    response = render(request, 'accounts/admin_login.html')
    return add_no_cache_headers(response)


def logout_view(request):
    """Client Logout view."""
    logout(request)
    messages.info(request, "You have been logged out successfully.")
    response = redirect('products:home')
    return add_no_cache_headers(response)


def admin_logout_view(request):
    """Admin Logout view."""
    logout(request)
    messages.info(request, "Admin session closed successfully.")
    response = redirect('accounts:admin_login')
    return add_no_cache_headers(response)


def forgot_password_view(request):
    """Forgot Password view."""
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()

        if not email:
            messages.error(request, "Please enter your registered email address.")
            return render(request, 'accounts/forgot_password.html')

        try:
            user = CustomUser.objects.get(email=email, is_active=True)
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)

            reset_url = request.build_absolute_uri(
                f"/accounts/reset-password/{uid}/{token}/"
            )

            subject = "Password Reset Request - Velora Store"
            message = (
                f"Hello {user.first_name or user.username},\n\n"
                f"You requested a password reset for your Velora Store account.\n"
                f"Please click the link below to set a new password:\n\n"
                f"{reset_url}\n\n"
                f"If you did not request this change, please ignore this email.\n\n"
                f"Regards,\nVelora Store Team"
            )

            send_mail(
                subject,
                message,
                getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@velorastore.com'),
                [email],
                fail_silently=True
            )
        except CustomUser.DoesNotExist:
            pass

        messages.success(
            request,
            "Password reset instructions have been sent to your email address if an account exists."
        )
        return render(request, 'accounts/forgot_password.html')

    return render(request, 'accounts/forgot_password.html')


def reset_password_view(request, uidb64, token):
    """Reset Password view."""
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = CustomUser.objects.get(pk=uid, is_active=True)
    except (TypeError, ValueError, OverflowError, CustomUser.DoesNotExist):
        user = None

    if user is None or not default_token_generator.check_token(user, token):
        messages.error(request, "The password reset link is invalid or has expired.")
        return redirect('accounts:forgot_password')

    if request.method == 'POST':
        new_password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not new_password or not confirm_password:
            messages.error(request, "Please enter all required password fields.")
            return render(request, 'accounts/reset_password.html', {'uidb64': uidb64, 'token': token})

        if new_password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return render(request, 'accounts/reset_password.html', {'uidb64': uidb64, 'token': token})

        if len(new_password) < 6:
            messages.error(request, "Password must be at least 6 characters long.")
            return render(request, 'accounts/reset_password.html', {'uidb64': uidb64, 'token': token})

        user.set_password(new_password)
        user.save()
        messages.success(request, "Password reset successfully! You can now log in with your new password.")

        if user.is_admin_user:
            return redirect('accounts:admin_login')
        return redirect('accounts:login')

    return render(request, 'accounts/reset_password.html', {'uidb64': uidb64, 'token': token})


def access_denied_view(request):
    """Renders 403 Access Denied error page."""
    response = render(request, 'accounts/access_denied.html', status=403)
    return add_no_cache_headers(response)


@login_required
def profile_view(request):
    addresses = request.user.addresses.all()
    recent_orders = request.user.orders.all()[:5]

    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        mobile = request.POST.get('mobile_number', '').strip()

        request.user.first_name = first_name
        request.user.last_name = last_name
        request.user.mobile_number = mobile
        if 'profile_picture' in request.FILES:
            request.user.profile_picture = request.FILES['profile_picture']
        request.user.save()

        messages.success(request, "Profile updated successfully.")
        return redirect('accounts:profile')

    context = {
        'addresses': addresses,
        'recent_orders': recent_orders,
    }
    return render(request, 'accounts/profile.html', context)


@login_required
def change_password_view(request):
    if request.method == 'POST':
        old_password = request.POST.get('old_password', '')
        new_password = request.POST.get('new_password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not request.user.check_password(old_password):
            messages.error(request, "Current password is incorrect.")
            return redirect('accounts:profile')

        if new_password != confirm_password:
            messages.error(request, "New passwords do not match.")
            return redirect('accounts:profile')

        if len(new_password) < 6:
            messages.error(request, "New password must be at least 6 characters long.")
            return redirect('accounts:profile')

        request.user.set_password(new_password)
        request.user.save()
        update_session_auth_hash(request, request.user)
        messages.success(request, "Password changed successfully.")
        return redirect('accounts:profile')

    return redirect('accounts:profile')


@login_required
def address_add_view(request):
    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        mobile = request.POST.get('mobile', '').strip()
        email = request.POST.get('email', '').strip()
        address_line = request.POST.get('address_line', '').strip()
        city = request.POST.get('city', '').strip()
        state = request.POST.get('state', '').strip()
        pincode = request.POST.get('pincode', '').strip()
        is_default = request.POST.get('is_default') == 'on'

        Address.objects.create(
            user=request.user,
            full_name=full_name,
            mobile=mobile,
            email=email,
            address_line=address_line,
            city=city,
            state=state,
            pincode=pincode,
            is_default=is_default
        )
        messages.success(request, "Delivery address added successfully.")

        next_url = request.POST.get('next')
        if next_url:
            return redirect(next_url)
        return redirect('accounts:profile')

    return redirect('accounts:profile')


@login_required
def address_delete_view(request, pk):
    address = get_object_or_404(Address, pk=pk, user=request.user)
    address.delete()
    messages.success(request, "Address deleted.")
    return redirect('accounts:profile')


def forgot_password_view(request):
    """
    Forgot Password view. Generates a 6-digit OTP and emails it to the user.
    """
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        if not email:
            messages.error(request, "Please enter your registered email address.")
            return render(request, 'accounts/forgot_password.html')

        try:
            user = CustomUser.objects.get(email=email, is_active=True)
            otp_code = f"{random.randint(100000, 999999)}"

            request.session['reset_otp_email'] = email
            request.session['reset_otp_code'] = otp_code
            request.session['reset_otp_expiry'] = time.time() + 600  # 10 minutes
            request.session['reset_otp_verified'] = False

            subject = "Password Reset OTP Code - Velora Store"
            text_content = f"Hello {user.first_name or user.username},\n\nYour 6-digit OTP code to reset your password is: {otp_code}\n\nThis OTP is valid for 10 minutes.\n\nRegards,\nVelora Store Team"

            html_content = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="utf-8">
                <style>
                    body {{ font-family: 'Segoe UI', Arial, sans-serif; background-color: #f4f6f9; margin: 0; padding: 20px; }}
                    .container {{ max-width: 500px; margin: 0 auto; background: #ffffff; border-radius: 12px; padding: 30px; border: 1px solid #e1e8ed; text-align: center; }}
                    .otp-box {{ background: #f1f5f9; color: #4f46e5; font-size: 34px; font-weight: bold; letter-spacing: 8px; padding: 15px 30px; border-radius: 8px; display: inline-block; margin: 20px 0; border: 1px dashed #6366f1; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <h2>🔑 Password Reset Request</h2>
                    <p>Hello <strong>{user.first_name or user.username}</strong>,</p>
                    <p>Use the 6-digit OTP code below to reset your password:</p>
                    <div class="otp-box">{otp_code}</div>
                    <p style="font-size: 13px; color: #64748b;">This OTP code is valid for 10 minutes. If you did not request a password reset, please ignore this email.</p>
                </div>
            </body>
            </html>
            """

            try:
                msg = EmailMultiAlternatives(subject, text_content, getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@velorastore.com'), [email])
                msg.attach_alternative(html_content, "text/html")
                msg.send(fail_silently=True)
            except Exception as e:
                print("OTP Email send error:", e)

            messages.success(request, f"A 6-digit OTP code has been sent to '{email}'. Please enter it below.")
            return redirect('accounts:verify_reset_otp')

        except CustomUser.DoesNotExist:
            messages.info(request, "If an account exists with that email address, an OTP code has been sent.")
            return redirect('accounts:verify_reset_otp')

    return render(request, 'accounts/forgot_password.html')


def verify_reset_otp_view(request):
    """
    Verifies the 6-digit OTP code entered by the user.
    """
    session_email = request.session.get('reset_otp_email')
    session_otp = request.session.get('reset_otp_code')
    session_expiry = request.session.get('reset_otp_expiry', 0)

    if not session_email or not session_otp:
        messages.warning(request, "Please enter your email to request a password reset OTP.")
        return redirect('accounts:forgot_password')

    if request.method == 'POST':
        user_otp = request.POST.get('otp_code', '').strip()

        if time.time() > session_expiry:
            messages.error(request, "The OTP code has expired. Please request a new one.")
            return redirect('accounts:forgot_password')

        if user_otp == session_otp:
            request.session['reset_otp_verified'] = True
            messages.success(request, "OTP verified successfully! Please enter your new password below.")
            return redirect('accounts:reset_password')
        else:
            messages.error(request, "Invalid OTP code. Please check your email and try again.")
            return render(request, 'accounts/verify_reset_otp.html', {'email': session_email})

    return render(request, 'accounts/verify_reset_otp.html', {'email': session_email})


def reset_password_view(request):
    """
    Allows user to set a new password after OTP verification permission is granted.
    """
    if not request.session.get('reset_otp_verified') or not request.session.get('reset_otp_email'):
        messages.error(request, "OTP verification required to reset password.")
        return redirect('accounts:forgot_password')

    email = request.session.get('reset_otp_email')

    if request.method == 'POST':
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not password or not confirm_password:
            messages.error(request, "Please fill in all password fields.")
            return render(request, 'accounts/reset_password.html')

        if password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return render(request, 'accounts/reset_password.html')

        if len(password) < 6:
            messages.error(request, "Password must be at least 6 characters long.")
            return render(request, 'accounts/reset_password.html')

        try:
            user = CustomUser.objects.get(email=email, is_active=True)
            user.set_password(password)
            user.save()

            # Clear reset session
            request.session.pop('reset_otp_email', None)
            request.session.pop('reset_otp_code', None)
            request.session.pop('reset_otp_expiry', None)
            request.session.pop('reset_otp_verified', None)

            messages.success(request, "Your password has been reset successfully! Please log in with your new password.")
            return redirect('accounts:login')
        except CustomUser.DoesNotExist:
            messages.error(request, "User account not found.")
            return redirect('accounts:forgot_password')

    return render(request, 'accounts/reset_password.html')

