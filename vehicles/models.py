from django.db import models
from django.utils.translation import gettext_lazy as _
from core.models import Department, User


class VehicleType(models.Model):
    """车辆类型模型"""
    name = models.CharField(_('类型名称'), max_length=50, unique=True)
    description = models.TextField(_('类型描述'), blank=True, null=True)
    is_advanced = models.BooleanField(_('是否为高级车辆'), default=False)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('车辆类型')
        verbose_name_plural = _('车辆类型')
        ordering = ['name']

    def __str__(self):
        return self.name


class VehicleBrand(models.Model):
    """车辆品牌模型"""
    name = models.CharField(_('品牌名称'), max_length=50, unique=True)
    logo = models.ImageField(_('品牌Logo'), upload_to='brands/', blank=True, null=True)
    description = models.TextField(_('品牌描述'), blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('车辆品牌')
        verbose_name_plural = _('车辆品牌')
        ordering = ['name']

    def __str__(self):
        return self.name


class Vehicle(models.Model):
    """车辆主模型"""
    
    class Status(models.TextChoices):
        DRAFT = 'draft', _('待建档')
        AVAILABLE = 'available', _('可用')
        IN_USE = 'in_use', _('使用中')
        MAINTENANCE = 'maintenance', _('维保中')
        RESERVED = 'reserved', _('已预约')
        SCRAPPED = 'scrapped', _('已报废')

    class FuelType(models.TextChoices):
        GASOLINE = 'gasoline', _('汽油')
        DIESEL = 'diesel', _('柴油')
        ELECTRIC = 'electric', _('纯电动')
        HYBRID = 'hybrid', _('混合动力')
        NATURAL_GAS = 'natural_gas', _('天然气')

    plate_number = models.CharField(_('车牌号'), max_length=20, unique=True)
    vin = models.CharField(_('车架号'), max_length=17, unique=True, blank=True, null=True)
    engine_number = models.CharField(_('发动机号'), max_length=50, blank=True, null=True)
    
    vehicle_type = models.ForeignKey(
        VehicleType,
        on_delete=models.SET_NULL,
        verbose_name=_('车辆类型'),
        null=True,
        related_name='vehicles'
    )
    brand = models.ForeignKey(
        VehicleBrand,
        on_delete=models.SET_NULL,
        verbose_name=_('车辆品牌'),
        null=True,
        related_name='vehicles'
    )
    model = models.CharField(_('车型'), max_length=100, blank=True, null=True)
    color = models.CharField(_('车身颜色'), max_length=30, blank=True, null=True)
    
    purchase_date = models.DateField(_('采购日期'), blank=True, null=True)
    purchase_price = models.DecimalField(_('采购价格'), max_digits=12, decimal_places=2, blank=True, null=True)
    current_mileage = models.IntegerField(_('当前里程(km)'), default=0)
    max_mileage = models.IntegerField(_('报废里程(km)'), default=500000, help_text=_('达到此里程建议报废'))
    
    fuel_type = models.CharField(
        _('燃料类型'),
        max_length=20,
        choices=FuelType.choices,
        default=FuelType.GASOLINE
    )
    fuel_capacity = models.DecimalField(_('油箱容量(L)'), max_digits=8, decimal_places=2, blank=True, null=True)
    current_fuel_level = models.DecimalField(_('当前油量(L)'), max_digits=8, decimal_places=2, blank=True, null=True)
    
    registration_date = models.DateField(_('注册日期'), blank=True, null=True)
    inspection_expiry = models.DateField(_('年检到期日'), blank=True, null=True)
    insurance_expiry = models.DateField(_('保险到期日'), blank=True, null=True)
    
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        verbose_name=_('所属部门'),
        null=True,
        blank=True,
        related_name='vehicles'
    )
    assigned_driver = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('指定司机'),
        null=True,
        blank=True,
        related_name='assigned_vehicles',
        limit_choices_to={'is_driver': True}
    )
    
    status = models.CharField(
        _('车辆状态'),
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT
    )
    location = models.CharField(_('停放位置'), max_length=200, blank=True, null=True)
    qr_code = models.ImageField(_('取车二维码'), upload_to='qrcodes/', blank=True, null=True)
    
    image = models.ImageField(_('车辆照片'), upload_to='vehicles/', blank=True, null=True)
    remarks = models.TextField(_('备注'), blank=True, null=True)
    
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('车辆')
        verbose_name_plural = _('车辆')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.plate_number} ({self.brand or ""} {self.model or ""})'

    @property
    def is_available(self):
        return self.status == self.Status.AVAILABLE

    @property
    def needs_inspection_soon(self):
        from datetime import date, timedelta
        if self.inspection_expiry:
            return self.inspection_expiry <= date.today() + timedelta(days=30)
        return False

    @property
    def needs_insurance_soon(self):
        from datetime import date, timedelta
        if self.insurance_expiry:
            return self.insurance_expiry <= date.today() + timedelta(days=30)
        return False


class VehicleStatusHistory(models.Model):
    """车辆状态变更历史"""
    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.CASCADE,
        verbose_name=_('车辆'),
        related_name='status_history'
    )
    from_status = models.CharField(
        _('变更前状态'),
        max_length=20,
        choices=Vehicle.Status.choices,
        blank=True,
        null=True
    )
    to_status = models.CharField(
        _('变更后状态'),
        max_length=20,
        choices=Vehicle.Status.choices
    )
    changed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('操作人'),
        null=True
    )
    reason = models.CharField(_('变更原因'), max_length=200)
    remarks = models.TextField(_('备注'), blank=True, null=True)
    created_at = models.DateTimeField(_('变更时间'), auto_now_add=True)

    class Meta:
        verbose_name = _('车辆状态历史')
        verbose_name_plural = _('车辆状态历史')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.vehicle.plate_number}: {self.get_from_status_display() or "无"} → {self.get_to_status_display()}'


class MaintenanceRecord(models.Model):
    """维保记录模型"""
    
    class Type(models.TextChoices):
        ROUTINE = 'routine', _('常规保养')
        REPAIR = 'repair', _('维修')
        INSPECTION = 'inspection', _('年检')
        ACCIDENT = 'accident', _('事故维修')
        OTHER = 'other', _('其他')
    
    class Status(models.TextChoices):
        PENDING = 'pending', _('待处理')
        IN_PROGRESS = 'in_progress', _('处理中')
        COMPLETED = 'completed', _('已完成')
        CANCELLED = 'cancelled', _('已取消')

    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.CASCADE,
        verbose_name=_('车辆'),
        related_name='maintenance_records'
    )
    type = models.CharField(
        _('维保类型'),
        max_length=20,
        choices=Type.choices,
        default=Type.ROUTINE
    )
    title = models.CharField(_('维保标题'), max_length=200)
    description = models.TextField(_('维保描述'), blank=True, null=True)
    
    scheduled_date = models.DateField(_('计划日期'), blank=True, null=True)
    start_date = models.DateTimeField(_('开始时间'), blank=True, null=True)
    end_date = models.DateTimeField(_('完成时间'), blank=True, null=True)
    
    mileage_at_service = models.IntegerField(_('服务时里程(km)'), blank=True, null=True)
    next_service_mileage = models.IntegerField(_('下次保养里程(km)'), blank=True, null=True)
    next_service_date = models.DateField(_('下次保养日期'), blank=True, null=True)
    
    cost = models.DecimalField(_('维保费用'), max_digits=12, decimal_places=2, default=0)
    service_provider = models.CharField(_('服务商'), max_length=200, blank=True, null=True)
    
    status = models.CharField(
        _('状态'),
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('创建人'),
        null=True,
        related_name='created_maintenance'
    )
    remarks = models.TextField(_('备注'), blank=True, null=True)
    
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('维保记录')
        verbose_name_plural = _('维保记录')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.vehicle.plate_number} - {self.title}'


class MaintenanceItem(models.Model):
    """维保项目明细"""
    maintenance = models.ForeignKey(
        MaintenanceRecord,
        on_delete=models.CASCADE,
        verbose_name=_('维保记录'),
        related_name='items'
    )
    name = models.CharField(_('项目名称'), max_length=200)
    description = models.TextField(_('项目描述'), blank=True, null=True)
    quantity = models.IntegerField(_('数量'), default=1)
    unit_price = models.DecimalField(_('单价'), max_digits=10, decimal_places=2, default=0)
    total_price = models.DecimalField(_('小计'), max_digits=12, decimal_places=2, default=0)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)

    class Meta:
        verbose_name = _('维保项目')
        verbose_name_plural = _('维保项目')
        ordering = ['id']

    def __str__(self):
        return f'{self.name} x {self.quantity}'

    def save(self, *args, **kwargs):
        self.total_price = self.quantity * self.unit_price
        super().save(*args, **kwargs)


class VehicleUsageRecord(models.Model):
    """车辆使用记录"""
    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.CASCADE,
        verbose_name=_('车辆'),
        related_name='usage_records'
    )
    driver = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('驾驶员'),
        null=True,
        related_name='usage_records',
        limit_choices_to={'is_driver': True}
    )
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('使用人'),
        null=True,
        related_name='used_vehicles'
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        verbose_name=_('使用部门'),
        null=True,
        related_name='vehicle_usage'
    )
    
    purpose = models.CharField(_('使用目的'), max_length=200)
    destination = models.CharField(_('目的地'), max_length=200, blank=True, null=True)
    
    start_time = models.DateTimeField(_('开始时间'), blank=True, null=True)
    end_time = models.DateTimeField(_('结束时间'), blank=True, null=True)
    
    start_mileage = models.IntegerField(_('开始里程(km)'), default=0)
    end_mileage = models.IntegerField(_('结束里程(km)'), default=0)
    
    start_fuel = models.DecimalField(_('开始油量(L)'), max_digits=8, decimal_places=2, blank=True, null=True)
    end_fuel = models.DecimalField(_('结束油量(L)'), max_digits=8, decimal_places=2, blank=True, null=True)
    
    distance = models.IntegerField(_('行驶距离(km)'), default=0)
    duration_hours = models.DecimalField(_('使用时长(小时)'), max_digits=8, decimal_places=2, default=0)
    
    qr_code_scanned_at = models.DateTimeField(_('扫码取车时间'), blank=True, null=True)
    qr_code_returned_at = models.DateTimeField(_('扫码还车时间'), blank=True, null=True)
    
    remarks = models.TextField(_('备注'), blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('车辆使用记录')
        verbose_name_plural = _('车辆使用记录')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.vehicle.plate_number} - {self.purpose}'


class VehicleScrap(models.Model):
    """车辆报废记录"""
    
    class Status(models.TextChoices):
        PENDING = 'pending', _('待审核')
        APPROVED = 'approved', _('已批准')
        REJECTED = 'rejected', _('已驳回')
        COMPLETED = 'completed', _('已完成')

    vehicle = models.OneToOneField(
        Vehicle,
        on_delete=models.CASCADE,
        verbose_name=_('车辆'),
        related_name='scrap_record'
    )
    scrap_reason = models.TextField(_('报废原因'))
    scrap_date = models.DateField(_('申请日期'), auto_now_add=True)
    approved_date = models.DateField(_('批准日期'), blank=True, null=True)
    completed_date = models.DateField(_('完成日期'), blank=True, null=True)
    
    scrap_value = models.DecimalField(_('残值'), max_digits=12, decimal_places=2, blank=True, null=True)
    scrap_provider = models.CharField(_('报废机构'), max_length=200, blank=True, null=True)
    scrap_certificate = models.FileField(_('报废证明'), upload_to='scrap/', blank=True, null=True)
    
    status = models.CharField(
        _('状态'),
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    requested_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('申请人'),
        null=True,
        related_name='scrap_requests'
    )
    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('审批人'),
        null=True,
        related_name='scrap_approvals'
    )
    remarks = models.TextField(_('备注'), blank=True, null=True)
    
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('车辆报废')
        verbose_name_plural = _('车辆报废')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.vehicle.plate_number} - 报废申请'
