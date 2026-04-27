from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from datetime import date, timedelta
from .models import (
    NotificationTemplate, Notification, NotificationRead,
    Reminder, ReminderHistory, EmailLog
)
from core.models import User, Department
from vehicles.models import Vehicle, MaintenanceRecord
from vehicles.services import VehicleService


class NotificationService:
    """通知服务"""

    @staticmethod
    def get_template(template_type):
        """获取通知模板"""
        return NotificationTemplate.objects.filter(
            type=template_type,
            is_active=True
        ).first()

    @staticmethod
    @transaction.atomic
    def create_notification(recipient, template_type, subject, content,
                             sender=None, vehicle=None, maintenance=None,
                             reference_type=None, reference_id=None,
                             action_url=None, action_text=None,
                             priority=Notification.Priority.MEDIUM):
        """创建通知"""
        template = NotificationService.get_template(template_type)
        
        notification = Notification.objects.create(
            type=template_type,
            priority=priority,
            status=Notification.Status.PENDING,
            template=template,
            sender=sender,
            recipient=recipient,
            recipient_department=recipient.department if hasattr(recipient, 'department') else None,
            subject=subject,
            content=content,
            vehicle=vehicle,
            maintenance=maintenance,
            reference_type=reference_type,
            reference_id=reference_id,
            action_url=action_url,
            action_text=action_text
        )
        
        return notification

    @staticmethod
    @transaction.atomic
    def send_notification(notification):
        """发送通知"""
        if notification.status != Notification.Status.PENDING:
            raise ValueError(_('只能发送待发送状态的通知'))
        
        notification.status = Notification.Status.SENT
        notification.sent_at = timezone.now()
        notification.save()
        
        if notification.template and notification.template.channel in [
            NotificationTemplate.Channel.EMAIL,
            NotificationTemplate.Channel.ALL
        ]:
            NotificationService.send_email(notification)
        
        return notification

    @staticmethod
    def send_email(notification):
        """发送邮件（占位方法，实际项目中需要配置邮件服务器）"""
        try:
            EmailLog.objects.create(
                notification=notification,
                subject=notification.subject,
                from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@example.com'),
                to_email=notification.recipient.email,
                content=notification.content,
                is_html=False,
                status=Notification.Status.SENT,
                sent_at=timezone.now()
            )
            return True
        except Exception as e:
            EmailLog.objects.create(
                notification=notification,
                subject=notification.subject,
                from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@example.com'),
                to_email=notification.recipient.email,
                content=notification.content,
                is_html=False,
                status=Notification.Status.FAILED,
                error_message=str(e)
            )
            return False

    @staticmethod
    def mark_as_read(notification, user):
        """标记通知为已读"""
        if notification.is_read:
            return notification
        
        notification.is_read = True
        notification.read_at = timezone.now()
        notification.save()
        
        NotificationRead.objects.create(
            notification=notification,
            user=user,
            read_at=timezone.now()
        )
        
        return notification

    @staticmethod
    def get_unread_notifications(user):
        """获取用户未读通知"""
        return Notification.objects.filter(
            recipient=user,
            is_read=False,
            is_archived=False
        ).order_by('-created_at')

    @staticmethod
    def get_recent_notifications(user, limit=10):
        """获取用户最近通知"""
        return Notification.objects.filter(
            recipient=user,
            is_archived=False
        ).order_by('-created_at')[:limit]

    @staticmethod
    @transaction.atomic
    def create_inspection_reminder(vehicle, days_remaining):
        """创建年检到期提醒"""
        template = NotificationService.get_template(NotificationTemplate.Type.INSPECTION)
        if not template:
            return None
        
        vehicle_managers = User.objects.filter(
            role=User.Role.VEHICLE_MANAGER,
            is_active=True
        )
        
        notifications = []
        for manager in vehicle_managers:
            subject = _('年检到期提醒：{}').format(vehicle.plate_number)
            content = _(
                '车辆【{}】年检将于{}天后到期（到期日：{}），请及时处理。\n'
                '车辆信息：{} {}\n'
                '当前里程：{} km'
            ).format(
                vehicle.plate_number,
                days_remaining,
                vehicle.inspection_expiry.strftime('%Y-%m-%d') if vehicle.inspection_expiry else '-',
                vehicle.brand,
                vehicle.model,
                vehicle.current_mileage
            )
            
            notification = NotificationService.create_notification(
                recipient=manager,
                template_type=NotificationTemplate.Type.INSPECTION,
                subject=subject,
                content=content,
                vehicle=vehicle,
                priority=Notification.Priority.HIGH if days_remaining <= 7 else Notification.Priority.MEDIUM
            )
            NotificationService.send_notification(notification)
            notifications.append(notification)
        
        return notifications

    @staticmethod
    @transaction.atomic
    def create_insurance_reminder(vehicle, days_remaining):
        """创建保险到期提醒"""
        template = NotificationService.get_template(NotificationTemplate.Type.INSURANCE)
        if not template:
            return None
        
        vehicle_managers = User.objects.filter(
            role=User.Role.VEHICLE_MANAGER,
            is_active=True
        )
        
        notifications = []
        for manager in vehicle_managers:
            subject = _('保险到期提醒：{}').format(vehicle.plate_number)
            content = _(
                '车辆【{}】保险将于{}天后到期（到期日：{}），请及时续保。\n'
                '车辆信息：{} {}\n'
                '当前里程：{} km'
            ).format(
                vehicle.plate_number,
                days_remaining,
                vehicle.insurance_expiry.strftime('%Y-%m-%d') if vehicle.insurance_expiry else '-',
                vehicle.brand,
                vehicle.model,
                vehicle.current_mileage
            )
            
            notification = NotificationService.create_notification(
                recipient=manager,
                template_type=NotificationTemplate.Type.INSURANCE,
                subject=subject,
                content=content,
                vehicle=vehicle,
                priority=Notification.Priority.HIGH if days_remaining <= 7 else Notification.Priority.MEDIUM
            )
            NotificationService.send_notification(notification)
            notifications.append(notification)
        
        return notifications

    @staticmethod
    @transaction.atomic
    def create_maintenance_reminder(vehicle, mileage_due=None, date_due=None):
        """创建保养提醒"""
        template = NotificationService.get_template(NotificationTemplate.Type.MAINTENANCE)
        if not template:
            return None
        
        vehicle_managers = User.objects.filter(
            role=User.Role.VEHICLE_MANAGER,
            is_active=True
        )
        
        notifications = []
        for manager in vehicle_managers:
            due_info = ''
            if mileage_due:
                due_info += _('距离保养里程还剩{}公里').format(mileage_due)
            if date_due:
                if due_info:
                    due_info += '，'
                due_info += _('距离保养日期还剩{}天').format(date_due)
            
            subject = _('保养提醒：{}').format(vehicle.plate_number)
            content = _(
                '车辆【{}】需要保养：{}\n'
                '车辆信息：{} {}\n'
                '当前里程：{} km'
            ).format(
                vehicle.plate_number,
                due_info,
                vehicle.brand,
                vehicle.model,
                vehicle.current_mileage
            )
            
            notification = NotificationService.create_notification(
                recipient=manager,
                template_type=NotificationTemplate.Type.MAINTENANCE,
                subject=subject,
                content=content,
                vehicle=vehicle,
                priority=Notification.Priority.MEDIUM
            )
            NotificationService.send_notification(notification)
            notifications.append(notification)
        
        return notifications

    @staticmethod
    @transaction.atomic
    def create_violation_pending_reminder(violation):
        """创建违章待审核提醒"""
        template = NotificationService.get_template(NotificationTemplate.Type.VIOLATION)
        if not template:
            return None
        
        vehicle_managers = User.objects.filter(
            role=User.Role.VEHICLE_MANAGER,
            is_active=True
        )
        
        notifications = []
        for manager in vehicle_managers:
            subject = _('违章待审核：{}').format(violation.vehicle.plate_number)
            content = _(
                '车辆【{}】有新的违章记录待审核：\n'
                '违章时间：{}\n'
                '违章地点：{}\n'
                '违章描述：{}\n'
                '罚款金额：{}元\n'
                '扣分：{}分\n'
                '请及时审核处理。'
            ).format(
                violation.vehicle.plate_number,
                violation.violation_date.strftime('%Y-%m-%d %H:%M') if violation.violation_date else '-',
                violation.violation_location,
                violation.violation_description,
                violation.fine_amount,
                violation.points
            )
            
            notification = NotificationService.create_notification(
                recipient=manager,
                template_type=NotificationTemplate.Type.VIOLATION,
                subject=subject,
                content=content,
                vehicle=violation.vehicle,
                reference_type='Violation',
                reference_id=violation.id,
                priority=Notification.Priority.HIGH
            )
            NotificationService.send_notification(notification)
            notifications.append(notification)
        
        return notifications

    @staticmethod
    @transaction.atomic
    def create_accident_pending_reminder(accident):
        """创建事故待审核提醒"""
        template = NotificationService.get_template(NotificationTemplate.Type.ACCIDENT)
        if not template:
            return None
        
        vehicle_managers = User.objects.filter(
            role=User.Role.VEHICLE_MANAGER,
            is_active=True
        )
        
        notifications = []
        for manager in vehicle_managers:
            subject = _('事故待审核：{}').format(accident.vehicle.plate_number)
            content = _(
                '车辆【{}】有新的事故记录待审核：\n'
                '事故时间：{}\n'
                '事故地点：{}\n'
                '事故描述：{}\n'
                '事故等级：{}\n'
                '预估损失：{}元\n'
                '请及时审核处理。'
            ).format(
                accident.vehicle.plate_number,
                accident.accident_date.strftime('%Y-%m-%d %H:%M') if accident.accident_date else '-',
                accident.accident_location,
                accident.accident_description,
                accident.get_severity_display(),
                accident.estimated_loss
            )
            
            notification = NotificationService.create_notification(
                recipient=manager,
                template_type=NotificationTemplate.Type.ACCIDENT,
                subject=subject,
                content=content,
                vehicle=accident.vehicle,
                reference_type='Accident',
                reference_id=accident.id,
                priority=Notification.Priority.URGENT
            )
            NotificationService.send_notification(notification)
            notifications.append(notification)
        
        return notifications


class ReminderService:
    """待办提醒服务"""

    @staticmethod
    @transaction.atomic
    def create_reminder(title, assignee, creator=None, due_date=None, due_time=None,
                        priority=Reminder.Priority.MEDIUM, vehicle=None,
                        reference_type=None, reference_id=None, action_url=None,
                        reminder_type=None, description=''):
        """创建待办提醒"""
        reminder = Reminder.objects.create(
            title=title,
            description=description,
            assignee=assignee,
            creator=creator,
            status=Reminder.Status.PENDING,
            priority=priority,
            due_date=due_date,
            due_time=due_time,
            vehicle=vehicle,
            reference_type=reference_type,
            reference_id=reference_id,
            action_url=action_url,
            reminder_type=reminder_type
        )
        
        ReminderHistory.objects.create(
            reminder=reminder,
            operator=creator,
            action=_('创建待办'),
            to_status=Reminder.Status.PENDING
        )
        
        return reminder

    @staticmethod
    @transaction.atomic
    def complete_reminder(reminder, completer, notes=''):
        """完成待办"""
        if reminder.status == Reminder.Status.COMPLETED:
            raise ValueError(_('该待办已完成'))
        
        old_status = reminder.status
        reminder.status = Reminder.Status.COMPLETED
        reminder.completed_at = timezone.now()
        reminder.completed_by = completer
        reminder.completion_notes = notes
        reminder.save()
        
        ReminderHistory.objects.create(
            reminder=reminder,
            operator=completer,
            action=_('完成待办'),
            from_status=old_status,
            to_status=Reminder.Status.COMPLETED,
            remarks=notes
        )
        
        return reminder

    @staticmethod
    @transaction.atomic
    def update_reminder_status(reminder, new_status, operator, remarks=''):
        """更新待办状态"""
        if new_status not in dict(Reminder.Status.choices):
            raise ValueError(_('无效的待办状态'))
        
        old_status = reminder.status
        reminder.status = new_status
        reminder.save()
        
        ReminderHistory.objects.create(
            reminder=reminder,
            operator=operator,
            action=_('更新状态'),
            from_status=old_status,
            to_status=new_status,
            remarks=remarks
        )
        
        return reminder

    @staticmethod
    def get_pending_reminders(user):
        """获取用户待办"""
        return Reminder.objects.filter(
            assignee=user,
            status=Reminder.Status.PENDING
        ).order_by('due_date', '-priority')

    @staticmethod
    def get_overdue_reminders(user):
        """获取用户逾期待办"""
        return Reminder.objects.filter(
            assignee=user,
            status__in=[Reminder.Status.PENDING, Reminder.Status.OVERDUE],
            due_date__lt=date.today()
        ).order_by('due_date', '-priority')

    @staticmethod
    def check_overdue_reminders():
        """检查逾期待办"""
        today = date.today()
        overdue_reminders = Reminder.objects.filter(
            status=Reminder.Status.PENDING,
            due_date__lt=today
        )
        
        for reminder in overdue_reminders:
            reminder.status = Reminder.Status.OVERDUE
            reminder.save()
        
        return overdue_reminders


class ScheduledNotificationService:
    """定时通知服务 - 用于Django Q定时任务"""

    @staticmethod
    def check_inspection_reminders():
        """检查年检到期提醒"""
        today = timezone.now().date()
        
        for advance_days in [30, 15, 7, 3, 1]:
            deadline = today + timedelta(days=advance_days)
            
            vehicles = Vehicle.objects.filter(
                status=Vehicle.Status.AVAILABLE,
                inspection_expiry=deadline
            )
            
            for vehicle in vehicles:
                NotificationService.create_inspection_reminder(vehicle, advance_days)
        
        return {'status': 'completed', 'type': 'inspection'}

    @staticmethod
    def check_insurance_reminders():
        """检查保险到期提醒"""
        today = timezone.now().date()
        
        for advance_days in [30, 15, 7, 3, 1]:
            deadline = today + timedelta(days=advance_days)
            
            vehicles = Vehicle.objects.filter(
                status=Vehicle.Status.AVAILABLE,
                insurance_expiry=deadline
            )
            
            for vehicle in vehicles:
                NotificationService.create_insurance_reminder(vehicle, advance_days)
        
        return {'status': 'completed', 'type': 'insurance'}

    @staticmethod
    def check_maintenance_reminders():
        """检查保养提醒"""
        vehicles_needing_maintenance = VehicleService.get_vehicles_needing_maintenance(5000)
        
        for vehicle in vehicles_needing_maintenance:
            NotificationService.create_maintenance_reminder(vehicle, mileage_due=5000)
        
        return {'status': 'completed', 'type': 'maintenance'}

    @staticmethod
    def check_overdue_reminders():
        """检查逾期待办"""
        overdue = ReminderService.check_overdue_reminders()
        return {'status': 'completed', 'overdue_count': overdue.count()}

    @staticmethod
    def daily_check():
        """每日定时检查任务"""
        results = []
        
        results.append(ScheduledNotificationService.check_inspection_reminders())
        results.append(ScheduledNotificationService.check_insurance_reminders())
        results.append(ScheduledNotificationService.check_maintenance_reminders())
        results.append(ScheduledNotificationService.check_overdue_reminders())
        
        return {'status': 'completed', 'results': results}
