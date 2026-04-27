from django.db import models
from django.utils.translation import gettext_lazy as _
from core.models import User, Department
from vehicles.models import Vehicle, MaintenanceRecord


class NotificationTemplate(models.Model):
    """通知模板模型"""
    
    class Type(models.TextChoices):
        INSPECTION = 'inspection', _('年检提醒')
        INSURANCE = 'insurance', _('保险到期提醒')
        MAINTENANCE = 'maintenance', _('保养提醒')
        VIOLATION = 'violation', _('违章待审核提醒')
        ACCIDENT = 'accident', _('事故待审核提醒')
        RESERVATION = 'reservation', _('预约提醒')
        BUDGET = 'budget', _('预算提醒')
        EXPENSE = 'expense', _('报销提醒')
        SCRAP = 'scrap', _('报废提醒')
        OTHER = 'other', _('其他通知')

    class Channel(models.TextChoices):
        IN_APP = 'in_app', _('站内信')
        EMAIL = 'email', _('邮件')
        SMS = 'sms', _('短信')
        ALL = 'all', _('全部渠道')

    name = models.CharField(_('模板名称'), max_length=100, unique=True)
    type = models.CharField(
        _('通知类型'),
        max_length=20,
        choices=Type.choices,
        default=Type.OTHER
    )
    channel = models.CharField(
        _('发送渠道'),
        max_length=20,
        choices=Channel.choices,
        default=Channel.IN_APP
    )
    
    subject = models.CharField(_('通知标题'), max_length=200)
    content = models.TextField(_('通知内容模板'))
    
    is_html = models.BooleanField(_('是否HTML格式'), default=False)
    is_active = models.BooleanField(_('是否启用'), default=True)
    auto_send = models.BooleanField(_('是否自动发送'), default=True)
    
    advance_days = models.IntegerField(_('提前提醒天数'), default=7, help_text=_('到期前多少天提醒'))
    repeat_count = models.IntegerField(_('重复提醒次数'), default=1, help_text=_('0表示无限重复'))
    repeat_interval_days = models.IntegerField(_('重复间隔天数'), default=3)
    
    description = models.TextField(_('模板描述'), blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('通知模板')
        verbose_name_plural = _('通知模板')
        ordering = ['name']

    def __str__(self):
        return self.name


class Notification(models.Model):
    """通知消息模型"""
    
    class Type(models.TextChoices):
        INSPECTION = 'inspection', _('年检提醒')
        INSURANCE = 'insurance', _('保险到期提醒')
        MAINTENANCE = 'maintenance', _('保养提醒')
        VIOLATION = 'violation', _('违章待审核')
        ACCIDENT = 'accident', _('事故待审核')
        RESERVATION = 'reservation', _('预约通知')
        BUDGET = 'budget', _('预算提醒')
        EXPENSE = 'expense', _('报销通知')
        SCRAP = 'scrap', _('报废通知')
        SYSTEM = 'system', _('系统通知')
        TODO = 'todo', _('待办事项')

    class Priority(models.TextChoices):
        LOW = 'low', _('低')
        MEDIUM = 'medium', _('中')
        HIGH = 'high', _('高')
        URGENT = 'urgent', _('紧急')

    class Status(models.TextChoices):
        PENDING = 'pending', _('待发送')
        SENT = 'sent', _('已发送')
        FAILED = 'failed', _('发送失败')
        CANCELLED = 'cancelled', _('已取消')

    type = models.CharField(
        _('通知类型'),
        max_length=20,
        choices=Type.choices,
        default=Type.SYSTEM
    )
    priority = models.CharField(
        _('优先级'),
        max_length=10,
        choices=Priority.choices,
        default=Priority.MEDIUM
    )
    status = models.CharField(
        _('发送状态'),
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    
    template = models.ForeignKey(
        NotificationTemplate,
        on_delete=models.SET_NULL,
        verbose_name=_('关联模板'),
        null=True,
        blank=True,
        related_name='notifications'
    )
    
    sender = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('发送人'),
        null=True,
        blank=True,
        related_name='sent_notifications'
    )
    
    recipient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        verbose_name=_('接收人'),
        related_name='received_notifications'
    )
    recipient_department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        verbose_name=_('接收部门'),
        null=True,
        blank=True,
        related_name='notifications'
    )
    
    subject = models.CharField(_('通知标题'), max_length=200)
    content = models.TextField(_('通知内容'))
    summary = models.CharField(_('内容摘要'), max_length=200, blank=True, null=True)
    
    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.SET_NULL,
        verbose_name=_('关联车辆'),
        null=True,
        blank=True,
        related_name='notifications'
    )
    maintenance = models.ForeignKey(
        MaintenanceRecord,
        on_delete=models.SET_NULL,
        verbose_name=_('关联维保记录'),
        null=True,
        blank=True,
        related_name='notifications'
    )
    
    reference_type = models.CharField(_('关联类型'), max_length=50, blank=True, null=True)
    reference_id = models.IntegerField(_('关联ID'), blank=True, null=True)
    
    action_url = models.URLField(_('跳转链接'), blank=True, null=True)
    action_text = models.CharField(_('按钮文字'), max_length=50, blank=True, null=True)
    
    is_read = models.BooleanField(_('是否已读'), default=False)
    read_at = models.DateTimeField(_('阅读时间'), blank=True, null=True)
    
    is_archived = models.BooleanField(_('是否已归档'), default=False)
    archived_at = models.DateTimeField(_('归档时间'), blank=True, null=True)
    
    sent_at = models.DateTimeField(_('发送时间'), blank=True, null=True)
    scheduled_at = models.DateTimeField(_('定时发送时间'), blank=True, null=True)
    
    expires_at = models.DateTimeField(_('过期时间'), blank=True, null=True)
    
    error_message = models.TextField(_('错误信息'), blank=True, null=True)
    
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('通知消息')
        verbose_name_plural = _('通知消息')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', 'is_read', 'created_at']),
            models.Index(fields=['type', 'status', 'created_at']),
        ]

    def __str__(self):
        return f'{self.get_type_display()} - {self.subject}'

    def save(self, *args, **kwargs):
        if not self.summary and self.content:
            self.summary = self.content[:180] + '...' if len(self.content) > 180 else self.content
        super().save(*args, **kwargs)

    def mark_as_read(self, user):
        if not self.is_read:
            from datetime import datetime
            self.is_read = True
            self.read_at = datetime.now()
            self.save()
            NotificationRead.objects.create(
                notification=self,
                user=user,
                read_at=datetime.now()
            )


class NotificationRead(models.Model):
    """通知阅读记录"""
    notification = models.ForeignKey(
        Notification,
        on_delete=models.CASCADE,
        verbose_name=_('通知'),
        related_name='read_records'
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        verbose_name=_('阅读人')
    )
    read_at = models.DateTimeField(_('阅读时间'))
    device_info = models.TextField(_('设备信息'), blank=True, null=True)
    ip_address = models.GenericIPAddressField(_('IP地址'), blank=True, null=True)
    
    class Meta:
        verbose_name = _('通知阅读记录')
        verbose_name_plural = _('通知阅读记录')
        ordering = ['-read_at']

    def __str__(self):
        return f'{self.user} 阅读了 {self.notification}'


class Reminder(models.Model):
    """待办提醒模型"""
    
    class Status(models.TextChoices):
        PENDING = 'pending', _('待处理')
        IN_PROGRESS = 'in_progress', _('处理中')
        COMPLETED = 'completed', _('已完成')
        CANCELLED = 'cancelled', _('已取消')
        OVERDUE = 'overdue', _('已逾期')

    class Priority(models.TextChoices):
        LOW = 'low', _('低')
        MEDIUM = 'medium', _('中')
        HIGH = 'high', _('高')
        URGENT = 'urgent', _('紧急')

    title = models.CharField(_('待办标题'), max_length=200)
    description = models.TextField(_('待办描述'), blank=True, null=True)
    
    assignee = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('负责人'),
        null=True,
        blank=True,
        related_name='reminders'
    )
    creator = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('创建人'),
        null=True,
        related_name='created_reminders'
    )
    
    status = models.CharField(
        _('状态'),
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    priority = models.CharField(
        _('优先级'),
        max_length=10,
        choices=Priority.choices,
        default=Priority.MEDIUM
    )
    
    due_date = models.DateField(_('截止日期'), blank=True, null=True)
    due_time = models.TimeField(_('截止时间'), blank=True, null=True)
    
    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.SET_NULL,
        verbose_name=_('关联车辆'),
        null=True,
        blank=True,
        related_name='reminders'
    )
    
    reference_type = models.CharField(_('关联类型'), max_length=50, blank=True, null=True)
    reference_id = models.IntegerField(_('关联ID'), blank=True, null=True)
    action_url = models.URLField(_('跳转链接'), blank=True, null=True)
    
    reminder_type = models.CharField(
        _('提醒类型'),
        max_length=50,
        choices=NotificationTemplate.Type.choices,
        blank=True,
        null=True
    )
    
    completed_at = models.DateTimeField(_('完成时间'), blank=True, null=True)
    completed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('完成人'),
        null=True,
        blank=True,
        related_name='completed_reminders'
    )
    completion_notes = models.TextField(_('完成备注'), blank=True, null=True)
    
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('待办提醒')
        verbose_name_plural = _('待办提醒')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['assignee', 'status', 'due_date']),
            models.Index(fields=['status', 'due_date']),
        ]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        from datetime import datetime, date
        
        if self.due_date and self.status == self.Status.PENDING:
            if self.due_date < date.today():
                self.status = self.Status.OVERDUE
        
        super().save(*args, **kwargs)


class ReminderHistory(models.Model):
    """待办提醒历史记录"""
    reminder = models.ForeignKey(
        Reminder,
        on_delete=models.CASCADE,
        verbose_name=_('待办'),
        related_name='history'
    )
    operator = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('操作人'),
        null=True
    )
    action = models.CharField(_('操作'), max_length=100)
    from_status = models.CharField(
        _('变更前状态'),
        max_length=20,
        choices=Reminder.Status.choices,
        blank=True,
        null=True
    )
    to_status = models.CharField(
        _('变更后状态'),
        max_length=20,
        choices=Reminder.Status.choices,
        blank=True,
        null=True
    )
    remarks = models.TextField(_('备注'), blank=True, null=True)
    created_at = models.DateTimeField(_('操作时间'), auto_now_add=True)

    class Meta:
        verbose_name = _('待办历史')
        verbose_name_plural = _('待办历史')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.reminder} - {self.action}'


class EmailLog(models.Model):
    """邮件发送日志"""
    notification = models.ForeignKey(
        Notification,
        on_delete=models.SET_NULL,
        verbose_name=_('关联通知'),
        null=True,
        blank=True,
        related_name='email_logs'
    )
    subject = models.CharField(_('邮件主题'), max_length=200)
    from_email = models.CharField(_('发件人'), max_length=100)
    to_email = models.CharField(_('收件人'), max_length=200)
    cc_email = models.TextField(_('抄送'), blank=True, null=True)
    
    content = models.TextField(_('邮件内容'))
    is_html = models.BooleanField(_('是否HTML'), default=False)
    
    status = models.CharField(
        _('发送状态'),
        max_length=20,
        choices=Notification.Status.choices,
        default=Notification.Status.PENDING
    )
    sent_at = models.DateTimeField(_('发送时间'), blank=True, null=True)
    error_message = models.TextField(_('错误信息'), blank=True, null=True)
    
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)

    class Meta:
        verbose_name = _('邮件日志')
        verbose_name_plural = _('邮件日志')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.subject} - {self.to_email}'
