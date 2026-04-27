from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import (
    NotificationTemplate, Notification, NotificationRead,
    Reminder, ReminderHistory, EmailLog
)


class NotificationReadInline(admin.TabularInline):
    model = NotificationRead
    extra = 0
    readonly_fields = ['user', 'read_at', 'device_info', 'ip_address']
    fields = ['user', 'read_at', 'device_info', 'ip_address']


class ReminderHistoryInline(admin.TabularInline):
    model = ReminderHistory
    extra = 0
    readonly_fields = ['operator', 'action', 'from_status', 'to_status', 'remarks', 'created_at']
    fields = ['operator', 'action', 'from_status', 'to_status', 'remarks', 'created_at']


@admin.register(NotificationTemplate)
class NotificationTemplateAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'type', 'channel', 'subject', 'is_active',
        'auto_send', 'advance_days', 'repeat_count'
    ]
    list_filter = ['type', 'channel', 'is_active', 'auto_send']
    search_fields = ['name', 'subject', 'content', 'description']
    ordering = ['name']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = (
        (_('基本信息'), {
            'fields': ('name', 'type', 'channel', 'is_active', 'description')
        }),
        (_('内容设置'), {
            'fields': ('subject', 'content', 'is_html')
        }),
        (_('发送设置'), {
            'fields': (
                'auto_send', 'advance_days', 'repeat_count', 'repeat_interval_days'
            )
        }),
        (_('系统信息'), {
            'fields': ('created_at', 'updated_at')
        }),
    )


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = [
        'type', 'priority', 'status', 'recipient', 'subject',
        'is_read', 'is_archived', 'sent_at', 'created_at'
    ]
    list_filter = [
        'type', 'priority', 'status', 'is_read', 'is_archived',
        'recipient_department'
    ]
    search_fields = [
        'subject', 'content', 'summary', 'recipient__username',
        'vehicle__plate_number'
    ]
    ordering = ['-created_at']
    readonly_fields = ['created_at', 'updated_at', 'summary']
    inlines = [NotificationReadInline]
    date_hierarchy = 'created_at'
    fieldsets = (
        (_('基本信息'), {
            'fields': ('type', 'priority', 'status', 'template')
        }),
        (_('发送信息'), {
            'fields': ('sender', 'recipient', 'recipient_department')
        }),
        (_('内容信息'), {
            'fields': ('subject', 'content', 'summary')
        }),
        (_('关联信息'), {
            'fields': (
                'vehicle', 'maintenance', 'reference_type', 'reference_id',
                'action_url', 'action_text'
            )
        }),
        (_('状态信息'), {
            'fields': (
                'is_read', 'read_at', 'is_archived', 'archived_at',
                'sent_at', 'scheduled_at', 'expires_at'
            )
        }),
        (_('错误信息'), {
            'fields': ('error_message',)
        }),
        (_('系统信息'), {
            'fields': ('created_at', 'updated_at')
        }),
    )
    actions = ['mark_as_read', 'mark_as_archived', 'mark_as_sent']

    def mark_as_read(self, request, queryset):
        from datetime import datetime
        queryset.update(is_read=True, read_at=datetime.now())
    mark_as_read.short_description = _('标记为已读')

    def mark_as_archived(self, request, queryset):
        from datetime import datetime
        queryset.update(is_archived=True, archived_at=datetime.now())
    mark_as_archived.short_description = _('标记为已归档')

    def mark_as_sent(self, request, queryset):
        from datetime import datetime
        queryset.update(status=Notification.Status.SENT, sent_at=datetime.now())
    mark_as_sent.short_description = _('标记为已发送')


@admin.register(NotificationRead)
class NotificationReadAdmin(admin.ModelAdmin):
    list_display = ['notification', 'user', 'read_at', 'ip_address']
    list_filter = ['read_at']
    search_fields = ['user__username', 'notification__subject']
    ordering = ['-read_at']
    readonly_fields = ['read_at']
    date_hierarchy = 'read_at'


@admin.register(Reminder)
class ReminderAdmin(admin.ModelAdmin):
    list_display = [
        'title', 'assignee', 'creator', 'status', 'priority',
        'due_date', 'due_time', 'completed_at', 'created_at'
    ]
    list_filter = ['status', 'priority', 'reminder_type']
    search_fields = ['title', 'description', 'assignee__username', 'vehicle__plate_number']
    ordering = ['-created_at']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [ReminderHistoryInline]
    date_hierarchy = 'due_date'
    fieldsets = (
        (_('基本信息'), {
            'fields': ('title', 'description')
        }),
        (_('人员信息'), {
            'fields': ('assignee', 'creator')
        }),
        (_('状态信息'), {
            'fields': ('status', 'priority', 'reminder_type')
        }),
        (_('时间信息'), {
            'fields': ('due_date', 'due_time')
        }),
        (_('关联信息'), {
            'fields': ('vehicle', 'reference_type', 'reference_id', 'action_url')
        }),
        (_('完成信息'), {
            'fields': ('completed_at', 'completed_by', 'completion_notes')
        }),
        (_('系统信息'), {
            'fields': ('created_at', 'updated_at')
        }),
    )
    actions = ['mark_as_completed', 'mark_as_pending']

    def mark_as_completed(self, request, queryset):
        from datetime import datetime
        for reminder in queryset:
            reminder.status = Reminder.Status.COMPLETED
            reminder.completed_at = datetime.now()
            reminder.completed_by = request.user
            reminder.save()
    mark_as_completed.short_description = _('标记为已完成')

    def mark_as_pending(self, request, queryset):
        queryset.update(status=Reminder.Status.PENDING)
    mark_as_pending.short_description = _('标记为待处理')


@admin.register(ReminderHistory)
class ReminderHistoryAdmin(admin.ModelAdmin):
    list_display = [
        'reminder', 'operator', 'action', 'from_status', 'to_status', 'created_at'
    ]
    list_filter = ['to_status']
    search_fields = ['reminder__title', 'action', 'remarks']
    ordering = ['-created_at']
    readonly_fields = ['created_at']
    date_hierarchy = 'created_at'


@admin.register(EmailLog)
class EmailLogAdmin(admin.ModelAdmin):
    list_display = [
        'notification', 'subject', 'from_email', 'to_email',
        'status', 'sent_at', 'created_at'
    ]
    list_filter = ['status', 'is_html']
    search_fields = ['subject', 'from_email', 'to_email', 'cc_email']
    ordering = ['-created_at']
    readonly_fields = ['created_at', 'sent_at']
    date_hierarchy = 'created_at'
    fieldsets = (
        (_('基本信息'), {
            'fields': ('notification',)
        }),
        (_('邮件信息'), {
            'fields': ('subject', 'from_email', 'to_email', 'cc_email')
        }),
        (_('内容信息'), {
            'fields': ('content', 'is_html')
        }),
        (_('状态信息'), {
            'fields': ('status', 'sent_at', 'error_message')
        }),
        (_('系统信息'), {
            'fields': ('created_at',)
        }),
    )
