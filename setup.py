"""
Setup Script for EMP Task Monitoring System
"""
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'emp_monitor.settings')

def run_migrations():
    """Run Django migrations."""
    import subprocess
    print("\n📦 Running migrations...")
    result = subprocess.run([sys.executable, 'manage.py', 'makemigrations'], capture_output=False)
    subprocess.run([sys.executable, 'manage.py', 'migrate'])
    print("✅ Migrations complete.")

def create_superuser():
    """Create the admin superuser."""
    django.setup()
    from accounts.models import CustomUser
    if not CustomUser.objects.filter(username='admin').exists():
        user = CustomUser.objects.create_superuser(
            username='admin',
            email='admin@empmonitor.com',
            password='admin123',
            first_name='Admin',
            last_name='User',
            role='admin',
        )
        print("\n✅ Admin user created:")
        print("   Username : admin")
        print("   Password : admin123")
        print("   ⚠️  Change the password after first login!")
    else:
        print("\n✅ Admin user already exists.")

def create_sample_employee():
    """Create a sample employee for testing."""
    django.setup()
    from accounts.models import CustomUser
    if not CustomUser.objects.filter(username='emp1').exists():
        CustomUser.objects.create_user(
            username='emp1',
            email='emp1@empmonitor.com',
            password='emp123',
            first_name='John',
            last_name='Doe',
            role='employee',
            department='Engineering',
        )
        print("\n✅ Sample employee created:")
        print("   Username : emp1")
        print("   Password : emp123")
    else:
        print("\n✅ Sample employee already exists.")

if __name__ == '__main__':
    print("=" * 55)
    print("  EMP Task Monitoring — Setup Script")
    print("=" * 55)
    
    run_migrations()
    create_superuser()
    create_sample_employee()
    print("\n" + "=" * 55)
    print("  ✅ Setup complete!")
    print("  Run: python manage.py runserver")
    print("  Open: http://127.0.0.1:8000")
    print("=" * 55)
