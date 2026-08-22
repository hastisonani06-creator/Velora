import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from accounts.models import CustomUser

email = "hastisonani@gmail.com"
password = "hasti@12345"
username = "hastisonani"

try:
    user = CustomUser.objects.filter(email=email).first()
    if not user:
        user = CustomUser.objects.filter(username=username).first()

    if user:
        user.email = email
        user.username = username
        user.set_password(password)
        user.user_type = 'admin'
        user.is_staff = True
        user.is_superuser = True
        user.email_verified = True
        user.is_active = True
        user.save()
        print(f"SUCCESS: Existing user updated as Admin! Email: {email}")
    else:
        user = CustomUser.objects.create_superuser(
            username=username,
            email=email,
            password=password,
            first_name='Hasti',
            last_name='Sonani'
        )
        user.user_type = 'admin'
        user.email_verified = True
        user.is_active = True
        user.save()
        print(f"SUCCESS: New Admin user created! Email: {email}")

except Exception as e:
    print(f"ERROR: {e}")
