from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.translation import gettext_lazy as _


class Department(models.Model):
    """部门模型"""
    name = models.CharField(_('部门名称'), max_length=100, unique=True)
    code = models.CharField(_('部门编码'), max_length=20, unique=True, blank=True, null=True)
    parent = models.ForeignKey(
        'self', 
        on_delete=models.SET_NULL, 
        verbose_name=_('上级部门'), 
        null=True, 
        blank=True,
        related_name='children'
    )
    manager = models.ForeignKey(
        'User', 
        on_delete=models.SET_NULL, 
        verbose_name=_('部门负责人'), 
        null=True, 
        blank=True,
        related_name='managed_departments'
    )
    description = models.TextField(_('部门描述'), blank=True, null=True)
    is_active = models.BooleanField(_('是否启用'), default=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('部门')
        verbose_name_plural = _('部门')
        ordering = ['code', 'name']

    def __str__(self):
        return self.name


class PositionLevel(models.Model):
    """职级模型 - 用于车辆预约分级"""
    name = models.CharField(_('职级名称'), max_length=50, unique=True)
    level = models.IntegerField(_('职级等级'), unique=True, help_text=_('数字越小，等级越高'))
    description = models.TextField(_('职级描述'), blank=True, null=True)
    priority = models.IntegerField(_('预约优先级'), default=1, help_text=_('优先级越高，预约越优先'))
    can_reserve_advanced = models.BooleanField(_('是否可预约高级车辆'), default=False)
    max_reserve_days = models.IntegerField(_('最大预约天数'), default=7, help_text=_('单次预约最长可用天数'))
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('职级')
        verbose_name_plural = _('职级')
        ordering = ['level']

    def __str__(self):
        return self.name


class User(AbstractUser):
    """自定义用户模型"""
    
    class Role(models.TextChoices):
        ADMIN = 'admin', _('系统管理员')
        VEHICLE_MANAGER = 'vehicle_manager', _('车管员')
        DRIVER = 'driver', _('司机')
        DEPARTMENT_USER = 'department_user', _('部门用户')
        FINANCIAL_STAFF = 'financial_staff', _('财务人员')

    role = models.CharField(
        _('用户角色'),
        max_length=20,
        choices=Role.choices,
        default=Role.DEPARTMENT_USER
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        verbose_name=_('所属部门'),
        null=True,
        blank=True,
        related_name='users'
    )
    position_level = models.ForeignKey(
        PositionLevel,
        on_delete=models.SET_NULL,
        verbose_name=_('职级'),
        null=True,
        blank=True,
        related_name='users'
    )
    phone = models.CharField(_('联系电话'), max_length=20, blank=True, null=True)
    id_card = models.CharField(_('身份证号'), max_length=18, blank=True, null=True)
    driver_license = models.CharField(_('驾驶证号'), max_length=20, blank=True, null=True)
    driver_license_expiry = models.DateField(_('驾驶证有效期'), blank=True, null=True)
    avatar = models.ImageField(_('头像'), upload_to='avatars/', blank=True, null=True)
    is_driver = models.BooleanField(_('是否为专职司机'), default=False)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('用户')
        verbose_name_plural = _('用户')
        ordering = ['username']

    def __str__(self):
        return f'{self.get_full_name() or self.username} ({self.get_role_display()})'

    @property
    def is_admin(self):
        return self.role == self.Role.ADMIN or self.is_superuser

    @property
    def is_vehicle_manager(self):
        return self.role == self.Role.VEHICLE_MANAGER or self.is_admin

    @property
    def is_financial_staff(self):
        return self.role == self.Role.FINANCIAL_STAFF or self.is_admin
