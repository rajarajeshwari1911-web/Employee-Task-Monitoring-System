from datetime import timedelta
import json
import csv
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from django.db.models import Q
from django.http import JsonResponse, HttpResponse
from .models import Task, TaskProgress, Notification
from .forms import TaskForm, TaskProgressForm, TaskStatusUpdateForm


def send_task_notification(task, message, link=''):
    """Create in-app notification and send email."""
    Notification.objects.create(
        user=task.assigned_to,
        message=message,
        link=link,
    )
    # Email notification
    try:
        send_mail(
            subject=f'Task Update: {task.title}',
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[task.assigned_to.email],
            fail_silently=True,
        )
    except Exception:
        pass


# ─── Admin Task Views ──────────────────────────────────────────────────────────

@login_required
def task_list(request):
    if request.user.is_admin_user:
        tasks = Task.objects.select_related('assigned_to', 'created_by').all()
    else:
        tasks = Task.objects.select_related('assigned_to', 'created_by').filter(assigned_to=request.user)

    # Filters
    status_filter = request.GET.get('status', '')
    priority_filter = request.GET.get('priority', '')
    due_filter = request.GET.get('due', '')
    search = request.GET.get('q', '')
    view_mode = request.GET.get('view', 'list')

    if status_filter:
        tasks = tasks.filter(status=status_filter)
    if priority_filter:
        tasks = tasks.filter(priority=priority_filter)
    if search:
        tasks = tasks.filter(Q(title__icontains=search) | Q(description__icontains=search))
    now = timezone.now()
    if due_filter == 'today':
        today = timezone.localdate()
        tasks = tasks.filter(deadline__date=today)
    elif due_filter == 'week':
        week_end = now + timedelta(days=7)
        tasks = tasks.filter(deadline__gte=now, deadline__lte=week_end)
    elif due_filter == 'overdue':
        tasks = tasks.filter(deadline__lt=now).exclude(status='completed')

    tasks = tasks.order_by('deadline', 'priority', '-created_at')

    total_tasks = tasks.count()
    pending_count = tasks.filter(status='pending').count()
    in_progress_count = tasks.filter(status='in_progress').count()
    completed_count = tasks.filter(status='completed').count()
    overdue_count = tasks.filter(deadline__lt=now).exclude(status='completed').count()
    due_soon_count = tasks.filter(
        deadline__gte=now,
        deadline__lte=now + timedelta(days=2)
    ).exclude(status='completed').count()
    high_priority_count = tasks.filter(priority='high').count()
    completion_rate = int((completed_count / total_tasks) * 100) if total_tasks else 0

    board_columns = [
        {'key': 'pending', 'label': 'Pending', 'tasks': tasks.filter(status='pending')},
        {'key': 'in_progress', 'label': 'In Progress', 'tasks': tasks.filter(status='in_progress')},
        {'key': 'completed', 'label': 'Completed', 'tasks': tasks.filter(status='completed')},
    ]

    return render(request, 'tasks/task_list.html', {
        'tasks': tasks,
        'status_filter': status_filter,
        'priority_filter': priority_filter,
        'due_filter': due_filter,
        'search': search,
        'view_mode': view_mode if view_mode in {'list', 'board'} else 'list',
        'total_tasks': total_tasks,
        'pending_count': pending_count,
        'in_progress_count': in_progress_count,
        'completed_count': completed_count,
        'overdue_count': overdue_count,
        'due_soon_count': due_soon_count,
        'high_priority_count': high_priority_count,
        'completion_rate': completion_rate,
        'board_columns': board_columns,
    })


@login_required
def task_create(request):
    if not request.user.is_admin_user:
        messages.error(request, 'Only admins can create tasks.')
        return redirect('task_list')
    form = TaskForm(request.POST or None)
    if form.is_valid():
        task = form.save(commit=False)
        task.created_by = request.user
        task.save()
        send_task_notification(
            task,
            f'You have been assigned a new task: "{task.title}". Deadline: {task.deadline.strftime("%d %b %Y %H:%M")}',
            link=f'/tasks/{task.pk}/'
        )
        messages.success(request, f'Task "{task.title}" created and assigned successfully!')
        return redirect('task_list')
    return render(request, 'tasks/task_form.html', {'form': form, 'title': 'Create Task'})


@login_required
def task_edit(request, pk):
    if not request.user.is_admin_user:
        return redirect('task_list')
    task = get_object_or_404(Task, pk=pk)
    form = TaskForm(request.POST or None, instance=task)
    if form.is_valid():
        form.save()
        messages.success(request, 'Task updated!')
        return redirect('task_detail', pk=pk)
    return render(request, 'tasks/task_form.html', {'form': form, 'title': 'Edit Task', 'task': task})


@login_required
def task_delete(request, pk):
    if not request.user.is_admin_user:
        return redirect('task_list')
    task = get_object_or_404(Task, pk=pk)
    if request.method == 'POST':
        task.delete()
        messages.success(request, 'Task deleted.')
        return redirect('task_list')
    return render(request, 'tasks/task_confirm_delete.html', {'task': task})


@login_required
def task_detail(request, pk):
    task = get_object_or_404(Task, pk=pk)
    if not request.user.is_admin_user and task.assigned_to != request.user:
        messages.error(request, 'Access denied.')
        return redirect('task_list')

    progress_form = TaskProgressForm()
    status_form = TaskStatusUpdateForm(instance=task)

    if request.method == 'POST':
        if 'add_progress' in request.POST:
            progress_form = TaskProgressForm(request.POST)
            if progress_form.is_valid():
                prog = progress_form.save(commit=False)
                prog.task = task
                prog.updated_by = request.user
                prog.save()
                messages.success(request, 'Progress note added!')
                return redirect('task_detail', pk=pk)
        elif 'update_status' in request.POST:
            status_form = TaskStatusUpdateForm(request.POST, instance=task)
            if status_form.is_valid():
                status_form.save()
                # Notify admin
                Notification.objects.create(
                    user=task.created_by,
                    message=f'{request.user.get_full_name() or request.user.username} updated task "{task.title}" to {task.get_status_display()}.',
                    link=f'/tasks/{task.pk}/',
                )
                messages.success(request, 'Task status updated!')
                return redirect('task_detail', pk=pk)

    progress_notes = task.progress_notes.all()
    return render(request, 'tasks/task_detail.html', {
        'task': task,
        'progress_notes': progress_notes,
        'progress_form': progress_form,
        'status_form': status_form,
    })


@login_required
def analytics(request):
    if not request.user.is_admin_user:
        return redirect('employee_dashboard')
    from accounts.models import CustomUser

    period = request.GET.get('period', 'all')
    now = timezone.now()

    tasks = Task.objects.select_related('assigned_to', 'created_by').all()
    if period == 'today':
        tasks = tasks.filter(created_at__date=timezone.localdate())
    elif period == 'week':
        tasks = tasks.filter(created_at__gte=now - timedelta(days=7))
    elif period == 'month':
        tasks = tasks.filter(created_at__gte=now - timedelta(days=30))

    employees = CustomUser.objects.filter(role='employee', is_active=True)

    total = tasks.count()
    pending = tasks.filter(status='pending').count()
    in_progress = tasks.filter(status='in_progress').count()
    completed = tasks.filter(status='completed').count()
    high_priority = tasks.filter(priority='high').count()
    overdue = tasks.filter(deadline__lt=now).exclude(status='completed').count()
    due_today = tasks.filter(deadline__date=timezone.localdate()).exclude(status='completed').count()
    due_this_week = tasks.filter(
        deadline__gte=now,
        deadline__lte=now + timedelta(days=7)
    ).exclude(status='completed').count()
    completion_rate = int((completed / total) * 100) if total else 0
    active_with_tasks = tasks.values('assigned_to').distinct().count()

    emp_data = []
    for emp in employees:
        emp_tasks = tasks.filter(assigned_to=emp)
        emp_total = emp_tasks.count()
        emp_completed = emp_tasks.filter(status='completed').count()
        emp_pending = emp_tasks.filter(status='pending').count()
        emp_in_progress = emp_tasks.filter(status='in_progress').count()
        emp_overdue = emp_tasks.filter(deadline__lt=now).exclude(status='completed').count()
        completion_pct = int((emp_completed / emp_total) * 100) if emp_total else 0
        emp_data.append({
            'name': emp.get_full_name() or emp.username,
            'department': emp.department or 'Unassigned',
            'total': emp_total,
            'completed': emp_completed,
            'pending': emp_pending,
            'in_progress': emp_in_progress,
            'overdue': emp_overdue,
            'completion_pct': completion_pct,
        })

    top_performers = sorted(
        [emp for emp in emp_data if emp['total'] > 0],
        key=lambda item: (item['completion_pct'], item['completed'], -item['overdue']),
        reverse=True,
    )[:5]
    overloaded_employees = sorted(
        [emp for emp in emp_data if emp['total'] > 0],
        key=lambda item: (item['overdue'], item['total'], item['pending']),
        reverse=True,
    )[:5]

    dept_rows = []
    departments = sorted({emp.department.strip() for emp in employees if emp.department.strip()}) if employees else []
    for dept in departments:
        dept_employees = employees.filter(department=dept)
        dept_tasks = tasks.filter(assigned_to__in=dept_employees)
        dept_total = dept_tasks.count()
        dept_completed = dept_tasks.filter(status='completed').count()
        dept_rows.append({
            'name': dept,
            'employees': dept_employees.count(),
            'tasks': dept_total,
            'completed': dept_completed,
            'completion_pct': int((dept_completed / dept_total) * 100) if dept_total else 0,
        })

    priority_data = [
        tasks.filter(priority='high').count(),
        tasks.filter(priority='medium').count(),
        tasks.filter(priority='low').count(),
    ]
    status_summary = [
        {'label': 'Pending', 'value': pending, 'class': 'pending'},
        {'label': 'In Progress', 'value': in_progress, 'class': 'in_progress'},
        {'label': 'Completed', 'value': completed, 'class': 'completed'},
    ]

    return render(request, 'tasks/analytics.html', {
        'period': period,
        'total': total, 'pending': pending, 'in_progress': in_progress,
        'completed': completed, 'high_priority': high_priority, 'overdue': overdue,
        'due_today': due_today,
        'due_this_week': due_this_week,
        'completion_rate': completion_rate,
        'employee_count': employees.count(),
        'active_with_tasks': active_with_tasks,
        'status_summary': status_summary,
        'emp_data': emp_data,
        'emp_data_json': json.dumps(emp_data),
        'top_performers': top_performers,
        'overloaded_employees': overloaded_employees,
        'dept_rows': dept_rows,
        'dept_rows_json': json.dumps(dept_rows),
        'priority_data_json': json.dumps(priority_data),
    })

@login_required
def analytics_export_csv(request):
    if not request.user.is_admin_user:
        return redirect('employee_dashboard')
    
    from accounts.models import CustomUser
    employees = CustomUser.objects.filter(role='employee', is_active=True)
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="analytics_report.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Employee', 'Total Tasks', 'Completed', 'Pending'])
    
    for emp in employees:
        emp_tasks = Task.objects.filter(assigned_to=emp)
        writer.writerow([
            emp.get_full_name() or emp.username,
            emp_tasks.count(),
            emp_tasks.filter(status='completed').count(),
            emp_tasks.filter(status='pending').count(),
        ])
    return response

@login_required
def task_export_csv(request):
    if request.user.is_admin_user:
        tasks = Task.objects.all()
    else:
        tasks = Task.objects.filter(assigned_to=request.user)

    status_filter = request.GET.get('status', '')
    priority_filter = request.GET.get('priority', '')
    search = request.GET.get('q', '')

    if status_filter:
        tasks = tasks.filter(status=status_filter)
    if priority_filter:
        tasks = tasks.filter(priority=priority_filter)
    if search:
        tasks = tasks.filter(Q(title__icontains=search) | Q(description__icontains=search))
        
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="tasks_report.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Task Title', 'Assigned To', 'Status', 'Priority', 'Deadline'])
    
    for t in tasks:
        writer.writerow([
            t.title,
            t.assigned_to.get_full_name() or t.assigned_to.username,
            t.get_status_display(),
            t.get_priority_display(),
            t.deadline.strftime('%Y-%m-%d %H:%M') if t.deadline else 'N/A'
        ])
    return response


# ─── Chat Views ──────────────────────────────────────────────────────────────

@login_required
def group_chat(request):
    """Render the main chat interface."""
    from .models import ChatMessage
    if request.method == 'POST':
        content = request.POST.get('content', '').strip()
        if content:
            ChatMessage.objects.create(sender=request.user, content=content)
    # Not fetching all messages here since JS will handle it, but fallback just in case
    messages = ChatMessage.objects.all()[max(0, ChatMessage.objects.count() - 50):]
    return render(request, 'chat/group_chat.html', {'messages': messages})


@login_required
def chat_api(request):
    """JSON endpoint for JS polling and sending messages."""
    from .models import ChatMessage
    import json
    
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            content = data.get('content', '').strip()
            if content:
                ChatMessage.objects.create(sender=request.user, content=content)
                return JsonResponse({'status': 'ok'})
            return JsonResponse({'status': 'error', 'message': 'Empty message.'}, status=400)
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)

    # GET request: fetch latest messages
    last_id = int(request.GET.get('last_id', 0))
    messages_qs = ChatMessage.objects.filter(id__gt=last_id).order_by('timestamp')
    
    data = []
    for msg in messages_qs:
        data.append({
            'id': msg.id,
            'sender_id': msg.sender.id,
            'sender_name': msg.sender.get_full_name() or msg.sender.username,
            'content': msg.content,
            'timestamp': msg.timestamp.strftime('%I:%M %p'),
            'is_me': msg.sender.id == request.user.id
        })
    
    return JsonResponse({'messages': data})
