from django_q.tasks import schedule
from django_q.models import Schedule
from datetime import time


def setup_schedules():
    """设置定时任务"""
    
    Schedule.objects.all().delete()
    
    schedule(
        'notifications.services.ScheduledNotificationService.daily_check',
        name='每日通知检查',
        schedule_type=Schedule.DAILY,
        next_run=time(hour=8, minute=0),
        repeats=-1
    )
    
    schedule(
        'notifications.services.ScheduledNotificationService.check_inspection_reminders',
        name='年检到期提醒',
        schedule_type=Schedule.DAILY,
        next_run=time(hour=9, minute=0),
        repeats=-1
    )
    
    schedule(
        'notifications.services.ScheduledNotificationService.check_insurance_reminders',
        name='保险到期提醒',
        schedule_type=Schedule.DAILY,
        next_run=time(hour=9, minute=30),
        repeats=-1
    )
    
    schedule(
        'notifications.services.ScheduledNotificationService.check_maintenance_reminders',
        name='保养提醒',
        schedule_type=Schedule.WEEKLY,
        next_run=time(hour=10, minute=0),
        repeats=-1
    )
    
    schedule(
        'notifications.services.ScheduledNotificationService.check_overdue_reminders',
        name='逾期待办检查',
        schedule_type=Schedule.DAILY,
        next_run=time(hour=10, minute=30),
        repeats=-1
    )
    
    return True
