from django.db import models
from django.utils.translation import gettext_lazy as _
from core.models import Department, User, PositionLevel
from vehicles.models import Vehicle


class VehicleReservation(models.Model):
    """车辆预约模型"""
    
    class Status(models.TextChoices):
        DRAFT = 'draft', _('草稿')
        PENDING = 'pending', _('待审批')
        APPROVED = 'approved', _('已批准')
        REJECTED = 'rejected', _('已驳回')
        CONFIRMED = 'confirmed', _('已确认')
        IN_PROGRESS = 'in_progress', _('使用中')
        COMPLETED = 'completed', _('已完成')
        CANCELLED = 'cancelled', _('已取消')

    reservation_no = models.CharField(_('预约编号'), max_length=30, unique=True, blank=True, null=True)
    
    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.CASCADE,
        verbose_name=_('预约车辆'),
        related_name='reservations'
    )
    requester = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('申请人'),
        null=True,
        related_name='reservations_requested'
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        verbose_name=_('申请部门'),
        null=True,
        related_name='reservations'
    )
    position_level = models.ForeignKey(
        PositionLevel,
        on_delete=models.SET_NULL,
        verbose_name=_('申请人职级'),
        null=True,
        blank=True,
        related_name='reservations'
    )
    
    driver = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('驾驶员'),
        null=True,
        blank=True,
        related_name='reservations_as_driver',
        limit_choices_to={'is_driver': True}
    )
    need_driver = models.BooleanField(_('是否需要司机'), default=False)
    
    purpose = models.CharField(_('用车目的'), max_length=200)
    destination = models.CharField(_('目的地'), max_length=200, blank=True, null=True)
    passengers = models.IntegerField(_('乘车人数'), default=1)
    passenger_names = models.TextField(_('乘车人员名单'), blank=True, null=True)
    
    start_time = models.DateTimeField(_('预约开始时间'))
    end_time = models.DateTimeField(_('预约结束时间'))
    actual_start_time = models.DateTimeField(_('实际开始时间'), blank=True, null=True)
    actual_end_time = models.DateTimeField(_('实际结束时间'), blank=True, null=True)
    
    start_mileage = models.IntegerField(_('开始里程(km)'), default=0)
    end_mileage = models.IntegerField(_('结束里程(km)'), default=0)
    distance = models.IntegerField(_('行驶距离(km)'), default=0)
    
    status = models.CharField(
        _('状态'),
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT
    )
    priority = models.IntegerField(_('预约优先级'), default=1)
    
    qr_code_scanned_at = models.DateTimeField(_('扫码取车时间'), blank=True, null=True)
    qr_code_returned_at = models.DateTimeField(_('扫码还车时间'), blank=True, null=True)
    
    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('审批人'),
        null=True,
        blank=True,
        related_name='reservations_approved'
    )
    approval_remarks = models.TextField(_('审批意见'), blank=True, null=True)
    approved_at = models.DateTimeField(_('审批时间'), blank=True, null=True)
    
    remarks = models.TextField(_('备注'), blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('车辆预约')
        verbose_name_plural = _('车辆预约')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'start_time']),
            models.Index(fields=['vehicle', 'start_time', 'end_time']),
        ]

    def __str__(self):
        return f'{self.reservation_no or "未生成编号"} - {self.vehicle.plate_number}'

    def save(self, *args, **kwargs):
        if not self.reservation_no and self.id:
            from datetime import datetime
            self.reservation_no = f'RES{datetime.now().strftime("%Y%m%d")}{self.id:06d}'
        
        if self.start_mileage and self.end_mileage:
            self.distance = self.end_mileage - self.start_mileage
        
        if self.requester and self.requester.position_level:
            self.position_level = self.requester.position_level
            self.priority = self.requester.position_level.priority
        
        if self.requester and self.requester.department:
            self.department = self.requester.department
        
        super().save(*args, **kwargs)

    @property
    def duration_hours(self):
        if self.actual_start_time and self.actual_end_time:
            delta = self.actual_end_time - self.actual_start_time
            return round(delta.total_seconds() / 3600, 2)
        return 0

    def check_conflict(self):
        """检查是否有时间冲突的预约"""
        if not self.vehicle:
            return False
        
        conflicts = VehicleReservation.objects.filter(
            vehicle=self.vehicle,
            status__in=[
                self.Status.APPROVED, 
                self.Status.CONFIRMED, 
                self.Status.IN_PROGRESS
            ]
        ).exclude(
            id=self.id
        ).filter(
            models.Q(start_time__lte=self.end_time) &
            models.Q(end_time__gte=self.start_time)
        )
        
        return conflicts.exists()


class ReservationPriorityRule(models.Model):
    """预约优先级规则"""
    name = models.CharField(_('规则名称'), max_length=100, unique=True)
    position_level = models.ForeignKey(
        PositionLevel,
        on_delete=models.CASCADE,
        verbose_name=_('职级'),
        related_name='priority_rules'
    )
    
    can_reserve_advanced = models.BooleanField(_('是否可预约高级车辆'), default=False)
    max_reserve_days = models.IntegerField(_('最大预约天数'), default=7)
    max_reserve_hours = models.IntegerField(_('最大预约小时数'), default=8)
    advance_days_limit = models.IntegerField(_('提前预约天数限制'), default=30)
    
    auto_approve = models.BooleanField(_('是否自动审批'), default=False)
    priority = models.IntegerField(_('优先级'), default=1)
    
    description = models.TextField(_('规则描述'), blank=True, null=True)
    is_active = models.BooleanField(_('是否启用'), default=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('预约优先级规则')
        verbose_name_plural = _('预约优先级规则')
        ordering = ['priority']

    def __str__(self):
        return f'{self.name} - {self.position_level.name}'


class QRCodeScanRecord(models.Model):
    """扫码取车/还车记录"""
    
    class ActionType(models.TextChoices):
        PICKUP = 'pickup', _('取车扫码')
        RETURN = 'return', _('还车扫码')

    reservation = models.ForeignKey(
        VehicleReservation,
        on_delete=models.CASCADE,
        verbose_name=_('关联预约'),
        related_name='qr_scans'
    )
    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.CASCADE,
        verbose_name=_('车辆'),
        related_name='qr_scans'
    )
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('扫码人'),
        null=True,
        related_name='qr_scans'
    )
    
    action_type = models.CharField(
        _('操作类型'),
        max_length=20,
        choices=ActionType.choices
    )
    scanned_at = models.DateTimeField(_('扫码时间'), auto_now_add=True)
    
    mileage = models.IntegerField(_('里程表读数(km)'), blank=True, null=True)
    fuel_level = models.DecimalField(_('油量(L)'), max_digits=8, decimal_places=2, blank=True, null=True)
    
    location = models.CharField(_('扫码位置'), max_length=200, blank=True, null=True)
    device_info = models.TextField(_('设备信息'), blank=True, null=True)
    
    remarks = models.TextField(_('备注'), blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)

    class Meta:
        verbose_name = _('扫码记录')
        verbose_name_plural = _('扫码记录')
        ordering = ['-scanned_at']

    def __str__(self):
        return f'{self.vehicle.plate_number} - {self.get_action_type_display()} - {self.scanned_at}'


class ReservationLog(models.Model):
    """预约操作日志"""
    reservation = models.ForeignKey(
        VehicleReservation,
        on_delete=models.CASCADE,
        verbose_name=_('预约记录'),
        related_name='logs'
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
        choices=VehicleReservation.Status.choices,
        blank=True,
        null=True
    )
    to_status = models.CharField(
        _('变更后状态'),
        max_length=20,
        choices=VehicleReservation.Status.choices,
        blank=True,
        null=True
    )
    remarks = models.TextField(_('备注'), blank=True, null=True)
    created_at = models.DateTimeField(_('操作时间'), auto_now_add=True)

    class Meta:
        verbose_name = _('预约日志')
        verbose_name_plural = _('预约日志')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.reservation} - {self.action}'


class ReservationConflict(models.Model):
    """预约冲突记录"""
    reservation = models.ForeignKey(
        VehicleReservation,
        on_delete=models.CASCADE,
        verbose_name=_('预约记录'),
        related_name='conflicts'
    )
    conflicting_reservation = models.ForeignKey(
        VehicleReservation,
        on_delete=models.CASCADE,
        verbose_name=_('冲突预约'),
        related_name='conflicting_with'
    )
    conflict_type = models.CharField(_('冲突类型'), max_length=100, default='时间冲突')
    conflict_start = models.DateTimeField(_('冲突开始时间'))
    conflict_end = models.DateTimeField(_('冲突结束时间'))
    resolved = models.BooleanField(_('是否已解决'), default=False)
    resolved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('解决人'),
        null=True,
        blank=True
    )
    resolved_at = models.DateTimeField(_('解决时间'), blank=True, null=True)
    resolution_notes = models.TextField(_('解决说明'), blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)

    class Meta:
        verbose_name = _('预约冲突')
        verbose_name_plural = _('预约冲突')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.reservation} 与 {self.conflicting_reservation} 冲突'
