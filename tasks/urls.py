from django.urls import path
from . import views

urlpatterns = [
    path('', views.task_list, name='task_list'),
    path('create/', views.task_create, name='task_create'),
    path('analytics/', views.analytics, name='analytics'),
    path('analytics/export/', views.analytics_export_csv, name='analytics_export_csv'),
    path('export/', views.task_export_csv, name='task_export_csv'),
    path('chat/', views.group_chat, name='group_chat'),
    path('chat/api/', views.chat_api, name='chat_api'),
    path('<int:pk>/', views.task_detail, name='task_detail'),
    path('<int:pk>/edit/', views.task_edit, name='task_edit'),
    path('<int:pk>/delete/', views.task_delete, name='task_delete'),
]
