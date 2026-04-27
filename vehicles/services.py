from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from datetime import datetime, timedelta
from .models import (
    Vehicle, VehicleStatusHistory, MaintenanceRecord, 
    VehicleUsageRecord, VehicleScrap
)
from core.models import User


class VehicleService:
    """车辆管理服务 - 实现车辆全流程线上流转"""

    @staticmethod
    def create_vehicle(data, created_by=None):
        """创建新车辆（采购建档）"""
        vehicle = Vehicle.objects.create(**data)
        vehicle.status = Vehicle.Status.DRAFT
        vehicle.save()
        
        VehicleStatusHistory.objects.create(
            vehicle=vehicle,
            from_status=None,
            to_status=Vehicle.Status.DRAFT,
            changed_by=created_by,
            reason=_('车辆建档')
        )
        return vehicle

    @staticmethod
    def activate_vehicle(vehicle, activated_by=None):
        """激活车辆（建档完成，投入使用）"""
        if vehicle.status != Vehicle.Status.DRAFT:
            raise ValueError(_('只能激活待建档状态的车辆'))
        
        old_status = vehicle.status
        vehicle.status = Vehicle.Status.AVAILABLE
        vehicle.save()
        
        VehicleStatusHistory.objects.create(
            vehicle=vehicle,
            from_status=old_status,
            to_status=Vehicle.Status.AVAILABLE,
            changed_by=activated_by,
            reason=_('车辆建档完成，投入使用')
        )
        return vehicle

    @staticmethod
    def start_usage(vehicle, driver, user=None, purpose='', department=None):
        """开始使用车辆"""
        if vehicle.status != Vehicle.Status.AVAILABLE:
            raise ValueError(_('车辆当前不可用'))
        
        old_status = vehicle.status
        vehicle.status = Vehicle.Status.IN_USE
        vehicle.save()
        
        usage_record = VehicleUsageRecord.objects.create(
            vehicle=vehicle,
            driver=driver,
            user=user,
            department=department,
            purpose=purpose,
            start_time=timezone.now(),
            start_mileage=vehicle.current_mileage
        )
        
        VehicleStatusHistory.objects.create(
            vehicle=vehicle,
            from_status=old_status,
            to_status=Vehicle.Status.IN_USE,
            changed_by=user,
            reason=_('开始使用车辆')
        )
        return usage_record

    @staticmethod
    def end_usage(usage_record, end_mileage, remarks=''):
        """结束使用车辆"""
        if usage_record.end_time:
            raise ValueError(_('该使用记录已结束'))
        
        vehicle = usage_record.vehicle
        old_status = vehicle.status
        
        usage_record.end_time = timezone.now()
        usage_record.end_mileage = end_mileage
        usage_record.distance = end_mileage - usage_record.start_mileage
        
        if usage_record.start_time and usage_record.end_time:
            delta = usage_record.end_time - usage_record.start_time
            usage_record.duration_hours = round(delta.total_seconds() / 3600, 2)
        
        usage_record.remarks = remarks
        usage_record.save()
        
        vehicle.current_mileage = end_mileage
        vehicle.status = Vehicle.Status.AVAILABLE
        vehicle.save()
        
        VehicleStatusHistory.objects.create(
            vehicle=vehicle,
            from_status=old_status,
            to_status=Vehicle.Status.AVAILABLE,
            changed_by=usage_record.user,
            reason=_('结束使用车辆，行驶{}公里').format(usage_record.distance)
        )
        return usage_record

    @staticmethod
    def start_maintenance(vehicle, maintenance_type, title, description='', scheduled_date=None, created_by=None):
        """开始维保"""
        if vehicle.status not in [Vehicle.Status.AVAILABLE, Vehicle.Status.IN_USE]:
            raise ValueError(_('车辆当前状态不允许开始维保'))
        
        old_status = vehicle.status
        vehicle.status = Vehicle.Status.MAINTENANCE
        vehicle.save()
        
        maintenance = MaintenanceRecord.objects.create(
            vehicle=vehicle,
            type=maintenance_type,
            title=title,
            description=description,
            scheduled_date=scheduled_date or timezone.now().date(),
            status=MaintenanceRecord.Status.IN_PROGRESS,
            mileage_at_service=vehicle.current_mileage,
            created_by=created_by
        )
        
        VehicleStatusHistory.objects.create(
            vehicle=vehicle,
            from_status=old_status,
            to_status=Vehicle.Status.MAINTENANCE,
            changed_by=created_by,
            reason=_('开始维保: {}').format(title)
        )
        return maintenance

    @staticmethod
    def complete_maintenance(maintenance, actual_cost=0, next_service_mileage=None, next_service_date=None, completed_by=None):
        """完成维保"""
        if maintenance.status == MaintenanceRecord.Status.COMPLETED:
            raise ValueError(_('该维保已完成'))
        
        vehicle = maintenance.vehicle
        old_status = vehicle.status
        
        maintenance.status = MaintenanceRecord.Status.COMPLETED
        maintenance.end_date = timezone.now()
        maintenance.cost = actual_cost
        if next_service_mileage:
            maintenance.next_service_mileage = next_service_mileage
        if next_service_date:
            maintenance.next_service_date = next_service_date
        maintenance.save()
        
        vehicle.status = Vehicle.Status.AVAILABLE
        vehicle.save()
        
        VehicleStatusHistory.objects.create(
            vehicle=vehicle,
            from_status=old_status,
            to_status=Vehicle.Status.AVAILABLE,
            changed_by=completed_by,
            reason=_('维保完成: {}').format(maintenance.title)
        )
        return maintenance

    @staticmethod
    def request_scrap(vehicle, scrap_reason, requested_by):
        """申请车辆报废"""
        if vehicle.status == Vehicle.Status.SCRAPPED:
            raise ValueError(_('车辆已报废'))
        if vehicle.status == Vehicle.Status.IN_USE:
            raise ValueError(_('车辆正在使用中，不能申请报废'))
        
        scrap = VehicleScrap.objects.create(
            vehicle=vehicle,
            scrap_reason=scrap_reason,
            requested_by=requested_by,
            status=VehicleScrap.Status.PENDING
        )
        return scrap

    @staticmethod
    def approve_scrap(scrap, approved_by, scrap_value=0, scrap_provider=''):
        """批准报废申请"""
        if scrap.status != VehicleScrap.Status.PENDING:
            raise ValueError(_('只能审批待审核状态的报废申请'))
        
        vehicle = scrap.vehicle
        old_status = vehicle.status
        
        scrap.status = VehicleScrap.Status.APPROVED
        scrap.approved_by = approved_by
        scrap.approved_date = timezone.now().date()
        scrap.scrap_value = scrap_value
        scrap.scrap_provider = scrap_provider
        scrap.save()
        
        vehicle.status = Vehicle.Status.SCRAPPED
        vehicle.save()
        
        VehicleStatusHistory.objects.create(
            vehicle=vehicle,
            from_status=old_status,
            to_status=Vehicle.Status.SCRAPPED,
            changed_by=approved_by,
            reason=_('车辆报废申请已批准')
        )
        return scrap

    @staticmethod
    def reject_scrap(scrap, rejected_by, reason=''):
        """驳回报废申请"""
        if scrap.status != VehicleScrap.Status.PENDING:
            raise ValueError(_('只能驳回待审核状态的报废申请'))
        
        scrap.status = VehicleScrap.Status.REJECTED
        scrap.approved_by = rejected_by
        scrap.approval_remarks = reason
        scrap.save()
        return scrap

    @staticmethod
    def complete_scrap(scrap, completed_by, scrap_certificate=None):
        """完成报废流程"""
        if scrap.status != VehicleScrap.Status.APPROVED:
            raise ValueError(_('只能完成已批准状态的报废申请'))
        
        scrap.status = VehicleScrap.Status.COMPLETED
        scrap.completed_date = timezone.now().date()
        if scrap_certificate:
            scrap.scrap_certificate = scrap_certificate
        scrap.save()
        return scrap

    @staticmethod
    def get_vehicles_needing_inspection(days=30):
        """获取需要年检提醒的车辆"""
        today = timezone.now().date()
        deadline = today + timedelta(days=days)
        return Vehicle.objects.filter(
            status=Vehicle.Status.AVAILABLE,
            inspection_expiry__lte=deadline,
            inspection_expiry__gte=today
        )

    @staticmethod
    def get_vehicles_needing_insurance(days=30):
        """获取需要保险到期提醒的车辆"""
        today = timezone.now().date()
        deadline = today + timedelta(days=days)
        return Vehicle.objects.filter(
            status=Vehicle.Status.AVAILABLE,
            insurance_expiry__lte=deadline,
            insurance_expiry__gte=today
        )

    @staticmethod
    def get_vehicles_needing_maintenance(mileage_threshold=5000):
        """获取需要保养提醒的车辆"""
        vehicles = []
        for vehicle in Vehicle.objects.filter(status=Vehicle.Status.AVAILABLE):
            last_maintenance = MaintenanceRecord.objects.filter(
                vehicle=vehicle,
                status=MaintenanceRecord.Status.COMPLETED
            ).order_by('-end_date').first()
            
            if last_maintenance and last_maintenance.next_service_mileage:
                if vehicle.current_mileage >= last_maintenance.next_service_mileage - mileage_threshold:
                    vehicles.append(vehicle)
            elif not last_maintenance:
                if vehicle.current_mileage >= 5000:
                    vehicles.append(vehicle)
        
        return vehicles

    @staticmethod
    def update_vehicle_status(vehicle, new_status, changed_by, reason=''):
        """通用状态更新方法"""
        if new_status not in dict(Vehicle.Status.choices):
            raise ValueError(_('无效的车辆状态'))
        
        old_status = vehicle.status
        vehicle.status = new_status
        vehicle.save()
        
        VehicleStatusHistory.objects.create(
            vehicle=vehicle,
            from_status=old_status,
            to_status=new_status,
            changed_by=changed_by,
            reason=reason or _('状态变更')
        )
        return vehicle
