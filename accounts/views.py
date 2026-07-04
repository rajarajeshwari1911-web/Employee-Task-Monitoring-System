from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from .models import CustomUser
from .forms import EmployeeCreationForm, EmployeeEditForm, ProfileForm, EmployeeRegistrationForm
from tasks.models import Task, Notification


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            messages.success(request, f'Welcome back, {user.first_name or user.username}!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password.')
    return render(request, 'accounts/login.html')


def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('login')


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = EmployeeRegistrationForm(request.POST or None)
    if form.is_valid():
        user = form.save(commit=False)
        user.role = 'employee'  # Force role to employee
        user.save()
        messages.success(request, 'Registration successful! You can now log in.')
        return redirect('login')
    return render(request, 'accounts/register.html', {'form': form})


@login_required
def dashboard_view(request):
    user = request.user
    if user.is_admin_user:
        return redirect('admin_dashboard')
    return redirect('employee_dashboard')


@login_required
def admin_dashboard(request):
    if not request.user.is_admin_user:
        return redirect('employee_dashboard')
    tasks = Task.objects.all()
    total = tasks.count()
    pending = tasks.filter(status='pending').count()
    in_progress = tasks.filter(status='in_progress').count()
    completed = tasks.filter(status='completed').count()
    overdue = sum(1 for t in tasks if t.is_overdue)
    employees = CustomUser.objects.filter(role='employee', is_active=True)
    recent_tasks = tasks[:8]
    import json
    emp_labels = json.dumps([emp.get_full_name() or emp.username for emp in employees])
    emp_totals = json.dumps([tasks.filter(assigned_to=emp).count() for emp in employees])
    emp_completed = json.dumps([tasks.filter(assigned_to=emp, status='completed').count() for emp in employees])
    return render(request, 'dashboard/admin_dashboard.html', {
        'total': total, 'pending': pending, 'in_progress': in_progress,
        'completed': completed, 'overdue': overdue,
        'employees': employees, 'recent_tasks': recent_tasks,
        'employee_count': employees.count(),
        'emp_labels': emp_labels,
        'emp_totals': emp_totals,
        'emp_completed': emp_completed,
    })


@login_required
def employee_dashboard(request):
    tasks = Task.objects.filter(assigned_to=request.user)
    total = tasks.count()
    pending = tasks.filter(status='pending').count()
    in_progress = tasks.filter(status='in_progress').count()
    completed = tasks.filter(status='completed').count()
    overdue = sum(1 for t in tasks if t.is_overdue)
    recent_tasks = tasks[:5]
    return render(request, 'dashboard/employee_dashboard.html', {
        'total': total, 'pending': pending, 'in_progress': in_progress,
        'completed': completed, 'overdue': overdue,
        'recent_tasks': recent_tasks,
    })


# ─── Employee Management (Admin Only) ─────────────────────────────────────────

@login_required
def employee_list(request):
    if not request.user.is_admin_user:
        return redirect('employee_dashboard')
    query = request.GET.get('q', '')
    employees = CustomUser.objects.filter(role='employee')
    if query:
        employees = employees.filter(
            Q(username__icontains=query) | Q(first_name__icontains=query) |
            Q(last_name__icontains=query) | Q(department__icontains=query)
        )
    return render(request, 'accounts/employee_list.html', {'employees': employees, 'query': query})


@login_required
def employee_add(request):
    if not request.user.is_admin_user:
        return redirect('employee_dashboard')
    form = EmployeeCreationForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        emp = form.save()
        messages.success(request, f'Employee {emp.get_full_name() or emp.username} added successfully!')
        return redirect('employee_list')
    return render(request, 'accounts/employee_form.html', {'form': form, 'title': 'Add Employee'})


@login_required
def employee_edit(request, pk):
    if not request.user.is_admin_user:
        return redirect('employee_dashboard')
    employee = get_object_or_404(CustomUser, pk=pk)
    form = EmployeeEditForm(request.POST or None, request.FILES or None, instance=employee)
    if form.is_valid():
        form.save()
        messages.success(request, 'Employee updated successfully!')
        return redirect('employee_list')
    return render(request, 'accounts/employee_form.html', {'form': form, 'title': 'Edit Employee', 'employee': employee})


@login_required
def employee_delete(request, pk):
    if not request.user.is_admin_user:
        return redirect('employee_dashboard')
    employee = get_object_or_404(CustomUser, pk=pk)
    if request.method == 'POST':
        name = employee.get_full_name() or employee.username
        employee.delete()
        messages.success(request, f'Employee {name} deleted.')
        return redirect('employee_list')
    return render(request, 'accounts/employee_confirm_delete.html', {'employee': employee})


@login_required
def employee_detail(request, pk):
    employee = get_object_or_404(CustomUser, pk=pk, role='employee')
    tasks = Task.objects.filter(assigned_to=employee)
    
    if request.method == 'POST' and request.user.is_admin_user:
        if 'reset_password' in request.POST:
            new_pass = request.POST.get('new_password')
            if new_pass:
                employee.set_password(new_pass)
                employee.save()
                messages.success(request, f"Password updated for {employee.username}.")
                return redirect('employee_detail', pk=pk)

    return render(request, 'accounts/employee_detail.html', {'employee': employee, 'tasks': tasks})


@login_required
def profile_view(request):
    form = ProfileForm(request.POST or None, request.FILES or None, instance=request.user)
    
    if request.method == 'POST':
        if 'update_profile' in request.POST:
            if form.is_valid():
                form.save()
                messages.success(request, 'Profile updated!')
                return redirect('profile')
        elif 'update_password' in request.POST:
            new_pass = request.POST.get('new_password')
            if new_pass:
                request.user.set_password(new_pass)
                request.user.save()
                # Keep user logged in after password change
                from django.contrib.auth import update_session_auth_hash
                update_session_auth_hash(request, request.user)
                messages.success(request, 'Password updated successfully!')
                return redirect('profile')
                
    return render(request, 'accounts/profile.html', {'form': form})


# ─── Notifications ─────────────────────────────────────────────────────────────

@login_required
def notifications_view(request):
    notifs = Notification.objects.filter(user=request.user)
    notifs.filter(is_read=False).update(is_read=True)
    return render(request, 'notifications/notifications.html', {'notifications': notifs})


@login_required
def notifications_count(request):
    from django.http import JsonResponse
    count = Notification.objects.filter(user=request.user, is_read=False).count()
    return JsonResponse({'count': count})


@login_required
def mark_notification_read(request, pk):
    notif = get_object_or_404(Notification, pk=pk, user=request.user)
    notif.is_read = True
    notif.save()
    return redirect(notif.link or 'notifications')
