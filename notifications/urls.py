from django.urls import path
from . import views

app_name = 'notifications'

urlpatterns = [
    path('', views.notification_list, name='notification_list'),
    path('<int:pk>/', views.notification_detail, name='notification_detail'),
    path('<int:pk>/mark-read/', views.mark_as_read, name='mark_as_read'),
    path('mark-all-read/', views.mark_all_as_read, name='mark_all_as_read'),
    
    path('templates/', views.template_list, name='template_list'),
    path('templates/<int:pk>/', views.template_detail, name='template_detail'),
    
    path('reminders/', views.reminder_list, name='reminder_list'),
    path('reminders/<int:pk>/', views.reminder_detail, name='reminder_detail'),
    path('reminders/create/', views.reminder_create, name='reminder_create'),
    path('reminders/<int:pk>/complete/', views.reminder_complete, name='reminder_complete'),
    
    path('email-log/', views.email_log_list, name='email_log_list'),
    path('email-log/<int:pk>/', views.email_log_detail, name='email_log_detail'),
]
