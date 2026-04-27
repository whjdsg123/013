from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from datetime import datetime, timedelta
from .models import (
    VehicleReservation, ReservationPriorityRule,
    QRCodeScanRecord, ReservationLog, ReservationConflict
)
from core.models import User, Department, PositionLevel
from vehicles.models import Vehicle
from vehicles.services import VehicleService


class ReservationService:
    """预约管理服务 - 实现职级分级预约和冲突检测"""

    @staticmethod
    def get_user_priority_rule(user):
        """获取用户的预约优先级规则"""
        if not user.position_level:
            return None
        
        return ReservationPriorityRule.objects.filter(
            position_level=user.position_level,
            is_active=True
        ).first()

    @staticmethod
    def can_reserve_advanced_vehicle(user):
        """检查用户是否可以预约高级车辆"""
        rule = ReservationService.get_user_priority_rule(user)
        if rule:
            return rule.can_reserve_advanced
        return False

    @staticmethod
    def get_max_reserve_days(user):
        """获取用户最大预约天数"""
        rule = ReservationService.get_user_priority_rule(user)
        if rule:
            return rule.max_reserve_days
        return 7

    @staticmethod
    def check_reservation_permission(user, vehicle, start_time, end_time):
        """检查预约权限"""
        if vehicle.status != Vehicle.Status.AVAILABLE:
            return {'allowed': False, 'reason': _('车辆当前不可用')}
        
        if vehicle.vehicle_type and vehicle.vehicle_type.is_advanced:
            if not ReservationService.can_reserve_advanced_vehicle(user):
                return {'allowed': False, 'reason': _('您没有权限预约高级车辆')}
        
        max_days = ReservationService.get_max_reserve_days(user)
        if start_time and end_time:
            delta = end_time - start_time
            if delta.days > max_days:
                return {
                    'allowed': False,
                    'reason': _('预约天数超过最大限制。最大允许{}天').format(max_days)
                }
        
        return {'allowed': True}

    @staticmethod
    def check_time_conflict(vehicle, start_time, end_time, exclude_reservation_id=None):
        """检查时间冲突"""
        conflicting_reservations = VehicleReservation.objects.filter(
            vehicle=vehicle,
            status__in=[
                VehicleReservation.Status.APPROVED,
                VehicleReservation.Status.CONFIRMED,
                VehicleReservation.Status.IN_PROGRESS
            ]
        )
        
        if exclude_reservation_id:
            conflicting_reservations = conflicting_reservations.exclude(id=exclude_reservation_id)
        
        conflicts = conflicting_reservations.filter(
            models.Q(start_time__lte=end_time) &
            models.Q(end_time__gte=start_time)
        )
        
        if conflicts.exists():
            conflict = conflicts.first()
            return {
                'has_conflict': True,
                'conflicting_reservation': conflict,
                'reason': _('该时间段已被预约（{} - {}）').format(
                    conflict.start_time.strftime('%Y-%m-%d %H:%M'),
                    conflict.end_time.strftime('%Y-%m-%d %H:%M')
                )
            }
        
        return {'has_conflict': False}

    @staticmethod
    @transaction.atomic
    def create_reservation(user, vehicle, start_time, end_time, purpose,
                            destination='', passengers=1, passenger_names='',
                            driver=None, need_driver=False, department=None):
        """创建预约"""
        permission_check = ReservationService.check_reservation_permission(
            user, vehicle, start_time, end_time
        )
        if not permission_check['allowed']:
            raise ValueError(permission_check['reason'])
        
        conflict_check = ReservationService.check_time_conflict(vehicle, start_time, end_time)
        if conflict_check['has_conflict']:
            raise ValueError(conflict_check['reason'])
        
        if department is None and user.department:
            department = user.department
        
        position_level = None
        priority = 1
        if user.position_level:
            position_level = user.position_level
            priority = user.position_level.priority
        
        reservation = VehicleReservation.objects.create(
            vehicle=vehicle,
            requester=user,
            department=department,
            position_level=position_level,
            priority=priority,
            driver=driver,
            need_driver=need_driver,
            purpose=purpose,
            destination=destination,
            passengers=passengers,
            passenger_names=passenger_names,
            start_time=start_time,
            end_time=end_time,
            status=VehicleReservation.Status.DRAFT
        )
        
        ReservationLog.objects.create(
            reservation=reservation,
            operator=user,
            action=_('创建预约'),
            to_status=VehicleReservation.Status.DRAFT
        )
        
        return reservation

    @staticmethod
    @transaction.atomic
    def submit_reservation(reservation, submitter=None):
        """提交预约申请"""
        if reservation.status != VehicleReservation.Status.DRAFT:
            raise ValueError(_('只能提交草稿状态的预约'))
        
        conflict_check = ReservationService.check_time_conflict(
            reservation.vehicle,
            reservation.start_time,
            reservation.end_time,
            exclude_reservation_id=reservation.id
        )
        if conflict_check['has_conflict']:
            ReservationConflict.objects.create(
                reservation=reservation,
                conflicting_reservation=conflict_check['conflicting_reservation'],
                conflict_type='时间冲突',
                conflict_start=conflict_check['conflicting_reservation'].start_time,
                conflict_end=conflict_check['conflicting_reservation'].end_time
            )
            raise ValueError(conflict_check['reason'])
        
        rule = ReservationService.get_user_priority_rule(reservation.requester)
        if rule and rule.auto_approve:
            reservation.status = VehicleReservation.Status.APPROVED
        else:
            reservation.status = VehicleReservation.Status.PENDING
        
        reservation.save()
        
        ReservationLog.objects.create(
            reservation=reservation,
            operator=submitter or reservation.requester,
            action=_('提交预约申请'),
            from_status=VehicleReservation.Status.DRAFT,
            to_status=reservation.status
        )
        
        return reservation

    @staticmethod
    @transaction.atomic
    def approve_reservation(reservation, approver, remarks=''):
        """审批预约（通过）"""
        if reservation.status != VehicleReservation.Status.PENDING:
            raise ValueError(_('只能审批待审核状态的预约'))
        
        conflict_check = ReservationService.check_time_conflict(
            reservation.vehicle,
            reservation.start_time,
            reservation.end_time,
            exclude_reservation_id=reservation.id
        )
        if conflict_check['has_conflict']:
            raise ValueError(conflict_check['reason'])
        
        old_status = reservation.status
        reservation.status = VehicleReservation.Status.APPROVED
        reservation.approved_by = approver
        reservation.approval_remarks = remarks
        reservation.approved_at = timezone.now()
        reservation.save()
        
        ReservationLog.objects.create(
            reservation=reservation,
            operator=approver,
            action=_('审批通过'),
            from_status=old_status,
            to_status=VehicleReservation.Status.APPROVED,
            remarks=remarks
        )
        
        return reservation

    @staticmethod
    @transaction.atomic
    def reject_reservation(reservation, approver, remarks=''):
        """驳回预约"""
        if reservation.status != VehicleReservation.Status.PENDING:
            raise ValueError(_('只能驳回待审核状态的预约'))
        
        old_status = reservation.status
        reservation.status = VehicleReservation.Status.REJECTED
        reservation.approved_by = approver
        reservation.approval_remarks = remarks
        reservation.approved_at = timezone.now()
        reservation.save()
        
        ReservationLog.objects.create(
            reservation=reservation,
            operator=approver,
            action=_('审批驳回'),
            from_status=old_status,
            to_status=VehicleReservation.Status.REJECTED,
            remarks=remarks
        )
        
        return reservation

    @staticmethod
    @transaction.atomic
    def confirm_reservation(reservation, confirmer):
        """确认预约（用户确认用车）"""
        if reservation.status != VehicleReservation.Status.APPROVED:
            raise ValueError(_('只能确认已批准状态的预约'))
        
        old_status = reservation.status
        reservation.status = VehicleReservation.Status.CONFIRMED
        reservation.save()
        
        ReservationLog.objects.create(
            reservation=reservation,
            operator=confirmer,
            action=_('确认用车'),
            from_status=old_status,
            to_status=VehicleReservation.Status.CONFIRMED
        )
        
        return reservation

    @staticmethod
    @transaction.atomic
    def cancel_reservation(reservation, canceller, reason=''):
        """取消预约"""
        if reservation.status in [VehicleReservation.Status.IN_PROGRESS, VehicleReservation.Status.COMPLETED]:
            raise ValueError(_('使用中或已完成的预约不能取消'))
        
        old_status = reservation.status
        reservation.status = VehicleReservation.Status.CANCELLED
        reservation.save()
        
        ReservationLog.objects.create(
            reservation=reservation,
            operator=canceller,
            action=_('取消预约'),
            from_status=old_status,
            to_status=VehicleReservation.Status.CANCELLED,
            remarks=reason
        )
        
        return reservation


class QRCodeService:
    """扫码取还车服务"""

    @staticmethod
    @transaction.atomic
    def scan_pickup(reservation, user, mileage, fuel_level=None, location='', device_info=''):
        """扫码取车"""
        if reservation.status not in [VehicleReservation.Status.CONFIRMED, VehicleReservation.Status.APPROVED]:
            raise ValueError(_('预约状态不允许取车'))
        
        vehicle = reservation.vehicle
        if vehicle.status != Vehicle.Status.AVAILABLE:
            raise ValueError(_('车辆当前不可用'))
        
        old_status = vehicle.status
        vehicle.status = Vehicle.Status.IN_USE
        vehicle.save()
        
        reservation.status = VehicleReservation.Status.IN_PROGRESS
        reservation.actual_start_time = timezone.now()
        reservation.start_mileage = mileage
        reservation.qr_code_scanned_at = timezone.now()
        if fuel_level is not None:
            reservation.start_fuel = fuel_level
        reservation.save()
        
        QRCodeScanRecord.objects.create(
            reservation=reservation,
            vehicle=vehicle,
            user=user,
            action_type=QRCodeScanRecord.ActionType.PICKUP,
            mileage=mileage,
            fuel_level=fuel_level,
            location=location,
            device_info=device_info
        )
        
        ReservationLog.objects.create(
            reservation=reservation,
            operator=user,
            action=_('扫码取车'),
            from_status=VehicleReservation.Status.CONFIRMED,
            to_status=VehicleReservation.Status.IN_PROGRESS
        )
        
        return reservation

    @staticmethod
    @transaction.atomic
    def scan_return(reservation, user, end_mileage, end_fuel=None, location='', device_info='', remarks=''):
        """扫码还车"""
        if reservation.status != VehicleReservation.Status.IN_PROGRESS:
            raise ValueError(_('预约不在使用中，不能还车'))
        
        vehicle = reservation.vehicle
        old_status = vehicle.status
        
        vehicle.status = Vehicle.Status.AVAILABLE
        vehicle.current_mileage = end_mileage
        vehicle.save()
        
        reservation.status = VehicleReservation.Status.COMPLETED
        reservation.actual_end_time = timezone.now()
        reservation.end_mileage = end_mileage
        reservation.distance = end_mileage - reservation.start_mileage
        reservation.qr_code_returned_at = timezone.now()
        
        if reservation.actual_start_time and reservation.actual_end_time:
            delta = reservation.actual_end_time - reservation.actual_start_time
            reservation.duration_hours = round(delta.total_seconds() / 3600, 2)
        
        if end_fuel is not None:
            reservation.end_fuel = end_fuel
        
        reservation.save()
        
        QRCodeScanRecord.objects.create(
            reservation=reservation,
            vehicle=vehicle,
            user=user,
            action_type=QRCodeScanRecord.ActionType.RETURN,
            mileage=end_mileage,
            fuel_level=end_fuel,
            location=location,
            device_info=device_info
        )
        
        ReservationLog.objects.create(
            reservation=reservation,
            operator=user,
            action=_('扫码还车'),
            from_status=VehicleReservation.Status.IN_PROGRESS,
            to_status=VehicleReservation.Status.COMPLETED,
            remarks=remarks
        )
        
        return reservation

    @staticmethod
    def validate_scan(reservation, user):
        """验证扫码权限"""
        if reservation.requester != user and reservation.driver != user:
            return {'valid': False, 'reason': _('您不是该预约的申请人或司机')}
        
        now = timezone.now()
        if now < reservation.start_time - timedelta(hours=1):
            return {'valid': False, 'reason': _('取车时间未到，最早可提前1小时取车')}
        
        if now > reservation.end_time + timedelta(hours=2):
            return {'valid': False, 'reason': _('预约已过期')}
        
        return {'valid': True}

    @staticmethod
    def get_scan_history(reservation):
        """获取扫码历史"""
        return QRCodeScanRecord.objects.filter(
            reservation=reservation
        ).order_by('scanned_at')


class MileageService:
    """里程记录服务"""

    @staticmethod
    def calculate_distance(start_mileage, end_mileage):
        """计算行驶距离"""
        if end_mileage < start_mileage:
            raise ValueError(_('结束里程不能小于开始里程'))
        return end_mileage - start_mileage

    @staticmethod
    def calculate_duration(start_time, end_time):
        """计算使用时长（小时）"""
        if not start_time or not end_time:
            return 0
        
        if end_time < start_time:
            raise ValueError(_('结束时间不能小于开始时间'))
        
        delta = end_time - start_time
        return round(delta.total_seconds() / 3600, 2)

    @staticmethod
    def validate_mileage(vehicle, new_mileage):
        """验证里程数据"""
        if new_mileage < vehicle.current_mileage:
            return {
                'valid': False,
                'reason': _('新里程({})不能小于当前里程({})').format(
                    new_mileage, vehicle.current_mileage
                )
            }
        
        max_increment = 2000
        if new_mileage - vehicle.current_mileage > max_increment:
            return {
                'valid': False,
                'reason': _('里程增量过大，请确认数据正确性')
            }
        
        return {'valid': True}

    @staticmethod
    def get_vehicle_mileage_history(vehicle):
        """获取车辆里程历史"""
        from vehicles.models import VehicleUsageRecord
        
        usage_records = VehicleUsageRecord.objects.filter(
            vehicle=vehicle,
            end_mileage__gt=0
        ).order_by('end_time')
        
        history = []
        for record in usage_records:
            history.append({
                'date': record.end_time or record.start_time,
                'start_mileage': record.start_mileage,
                'end_mileage': record.end_mileage,
                'distance': record.distance,
                'driver': record.driver,
                'purpose': record.purpose
            })
        
        return history
