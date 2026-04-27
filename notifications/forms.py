from django import forms
from django.utils.translation import gettext_lazy as _
from .models import (
    NotificationTemplate, Notification,
    Reminder
)
from core.models import User, Department
from vehicles.models import Vehicle, MaintenanceRecord


class NotificationTemplateForm(forms.ModelForm):
    """通知模板表单"""
    
    class Meta:
        model = NotificationTemplate
        fields = [
            'name', 'type', 'channel', 'subject', 'content',
            'is_html', 'is_active', 'auto_send', 'advance_days',
            'repeat_count', 'repeat_interval_days', 'description'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入模板名称')}),
            'type': forms.Select(attrs={'class': 'form-select'}),
            'channel': forms.Select(attrs={'class': 'form-select'}),
            'subject': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入通知标题')}),
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 8, 'placeholder': _('请输入通知内容')}),
            'is_html': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'auto_send': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'advance_days': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('提前提醒天数')}),
            'repeat_count': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('重复提醒次数（0表示无限）')}),
            'repeat_interval_days': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('重复间隔天数')}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': _('请输入模板描述')}),
        }


class NotificationForm(forms.ModelForm):
    """通知表单"""
    
    class Meta:
        model = Notification
        fields = [
            'type', 'priority', 'recipient', 'subject', 'content',
            'vehicle', 'maintenance', 'reference_type', 'reference_id',
            'action_url', 'action_text', 'scheduled_at'
        ]
        widgets = {
            'type': forms.Select(attrs={'class': 'form-select'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
            'recipient': forms.Select(attrs={'class': 'form-select'}),
            'subject': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入通知标题')}),
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 6, 'placeholder': _('请输入通知内容')}),
            'vehicle': forms.Select(attrs={'class': 'form-select'}),
            'maintenance': forms.Select(attrs={'class': 'form-select'}),
            'reference_type': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('关联类型')}),
            'reference_id': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('关联ID')}),
            'action_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': _('跳转链接')}),
            'action_text': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('按钮文字')}),
            'scheduled_at': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in ['vehicle', 'maintenance', 'reference_type', 'reference_id',
                          'action_url', 'action_text', 'scheduled_at']:
            self.fields[field_name].required = False


class ReminderForm(forms.ModelForm):
    """待办提醒表单"""
    
    class Meta:
        model = Reminder
        fields = [
            'title', 'description', 'assignee', 'due_date', 'due_time',
            'priority', 'vehicle', 'reference_type', 'reference_id',
            'action_url', 'reminder_type'
        ]
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入待办标题')}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': _('请输入待办描述')}),
            'assignee': forms.Select(attrs={'class': 'form-select'}),
            'due_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'due_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
            'vehicle': forms.Select(attrs={'class': 'form-select'}),
            'reference_type': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('关联类型')}),
            'reference_id': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('关联ID')}),
            'action_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': _('跳转链接')}),
            'reminder_type': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in ['due_time', 'vehicle', 'reference_type', 'reference_id',
                          'action_url', 'reminder_type']:
            self.fields[field_name].required = False


class ReminderCompleteForm(forms.Form):
    """完成待办表单"""
    completion_notes = forms.CharField(
        label=_('完成备注'),
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': _('请输入完成备注')})
    )


class BulkNotificationForm(forms.Form):
    """批量发送通知表单"""
    recipients = forms.ModelMultipleChoiceField(
        label=_('接收人'),
        queryset=User.objects.filter(is_active=True),
        widget=forms.SelectMultiple(attrs={'class': 'form-select'})
    )
    subject = forms.CharField(
        label=_('通知标题'),
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入通知标题')})
    )
    content = forms.CharField(
        label=_('通知内容'),
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 6, 'placeholder': _('请输入通知内容')})
    )
    priority = forms.ChoiceField(
        label=_('优先级'),
        choices=Notification.Priority.choices,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    notification_type = forms.ChoiceField(
        label=_('通知类型'),
        choices=Notification.Type.choices,
        widget=forms.Select(attrs={'class': 'form-select'})
    )


class NotificationFilterForm(forms.Form):
    """通知筛选表单"""
    notification_type = forms.ChoiceField(
        label=_('通知类型'),
        required=False,
        choices=[('', _('全部'))] + list(Notification.Type.choices),
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    is_read = forms.ChoiceField(
        label=_('阅读状态'),
        required=False,
        choices=[
            ('', _('全部')),
            ('unread', _('未读')),
            ('read', _('已读'))
        ],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    priority = forms.ChoiceField(
        label=_('优先级'),
        required=False,
        choices=[('', _('全部'))] + list(Notification.Priority.choices),
        widget=forms.Select(attrs={'class': 'form-select'})
    )


class ReminderFilterForm(forms.Form):
    """待办筛选表单"""
    status = forms.ChoiceField(
        label=_('状态'),
        required=False,
        choices=[('', _('全部'))] + list(Reminder.Status.choices),
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    priority = forms.ChoiceField(
        label=_('优先级'),
        required=False,
        choices=[('', _('全部'))] + list(Reminder.Priority.choices),
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    reminder_type = forms.ChoiceField(
        label=_('提醒类型'),
        required=False,
        choices=[('', _('全部'))] + list(Reminder.reminder_type.field.choices),
        widget=forms.Select(attrs={'class': 'form-select'})
    )
