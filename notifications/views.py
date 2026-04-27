from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.core.paginator import Paginator
from .models import Notification, NotificationTemplate, Reminder, EmailLog


@login_required
def notification_list(request):
    """通知列表"""
    notifications = Notification.objects.filter(recipient=request.user).order_by('-created_at')
    
    unread_count = notifications.filter(is_read=False).count()
    
    paginator = Paginator(notifications, 20)
    page = request.GET.get('page')
    notifications = paginator.get_page(page)
    
    context = {
        'notifications': notifications,
        'unread_count': unread_count,
    }
    return render(request, 'notifications/notification_list.html', context)


@login_required
def notification_detail(request, pk):
    """通知详情"""
    notification = get_object_or_404(Notification, pk=pk, recipient=request.user)
    
    if not notification.is_read:
        notification.is_read = True
        from datetime import datetime
        notification.read_at = datetime.now()
        notification.save()
    
    context = {
        'notification': notification,
    }
    return render(request, 'notifications/notification_detail.html', context)


@login_required
def mark_as_read(request, pk):
    """标记为已读"""
    notification = get_object_or_404(Notification, pk=pk, recipient=request.user)
    
    if not notification.is_read:
        notification.is_read = True
        from datetime import datetime
        notification.read_at = datetime.now()
        notification.save()
        messages.success(request, _('已标记为已读'))
    
    return redirect('notifications:notification_detail', pk=pk)


@login_required
def mark_all_as_read(request):
    """标记所有为已读"""
    from datetime import datetime
    Notification.objects.filter(
        recipient=request.user,
        is_read=False
    ).update(is_read=True, read_at=datetime.now())
    
    messages.success(request, _('所有通知已标记为已读'))
    return redirect('notifications:notification_list')


@login_required
def template_list(request):
    """通知模板列表"""
    templates = NotificationTemplate.objects.all().order_by('name')
    
    paginator = Paginator(templates, 20)
    page = request.GET.get('page')
    templates = paginator.get_page(page)
    
    context = {
        'templates': templates,
    }
    return render(request, 'notifications/template_list.html', context)


@login_required
def template_detail(request, pk):
    """通知模板详情"""
    template = get_object_or_404(NotificationTemplate, pk=pk)
    context = {
        'template': template,
    }
    return render(request, 'notifications/template_detail.html', context)


@login_required
def reminder_list(request):
    """待办提醒列表"""
    reminders = Reminder.objects.filter(assignee=request.user).order_by('-due_date', '-created_at')
    
    paginator = Paginator(reminders, 20)
    page = request.GET.get('page')
    reminders = paginator.get_page(page)
    
    context = {
        'reminders': reminders,
    }
    return render(request, 'notifications/reminder_list.html', context)


@login_required
def reminder_detail(request, pk):
    """待办提醒详情"""
    reminder = get_object_or_404(Reminder, pk=pk)
    context = {
        'reminder': reminder,
    }
    return render(request, 'notifications/reminder_detail.html', context)


@login_required
def reminder_create(request):
    """创建待办提醒"""
    if request.method == 'POST':
        pass
    return render(request, 'notifications/reminder_form.html')


@login_required
def reminder_complete(request, pk):
    """完成待办提醒"""
    reminder = get_object_or_404(Reminder, pk=pk, assignee=request.user)
    
    if request.method == 'POST':
        from datetime import datetime
        reminder.status = Reminder.Status.COMPLETED
        reminder.completed_at = datetime.now()
        reminder.completed_by = request.user
        reminder.completion_notes = request.POST.get('notes', '')
        reminder.save()
        messages.success(request, _('待办已完成'))
        return redirect('notifications:reminder_detail', pk=pk)
    
    context = {
        'reminder': reminder,
    }
    return render(request, 'notifications/reminder_complete.html', context)


@login_required
def email_log_list(request):
    """邮件日志列表"""
    logs = EmailLog.objects.all().order_by('-created_at')
    
    paginator = Paginator(logs, 20)
    page = request.GET.get('page')
    logs = paginator.get_page(page)
    
    context = {
        'logs': logs,
    }
    return render(request, 'notifications/email_log_list.html', context)


@login_required
def email_log_detail(request, pk):
    """邮件日志详情"""
    log = get_object_or_404(EmailLog, pk=pk)
    context = {
        'log': log,
    }
    return render(request, 'notifications/email_log_detail.html', context)
