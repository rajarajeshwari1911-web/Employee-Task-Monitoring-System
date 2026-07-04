from django.contrib import admin
from .models import Task, TaskProgress, Notification


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ['title', 'assigned_to', 'status', 'priority', 'deadline', 'created_at']
    list_filter = ['status', 'priority']
    search_fields = ['title', 'assigned_to__username']


@admin.register(TaskProgress)
class TaskProgressAdmin(admin.ModelAdmin):
    list_display = ['task', 'updated_by', 'timestamp']


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['user', 'message', 'is_read', 'created_at']
    list_filter = ['is_read']
