from django.db import models
from django.utils.translation import gettext_lazy as _
from core.models import User
from vehicles.models import Vehicle


class ViolationType(models.Model):
    """违章类型模型"""
    name = models.CharField(_('违章类型名称'), max_length=100, unique=True)
    code = models.CharField(_('违章代码'), max_length=20, unique=True, blank=True, null=True)
    description = models.TextField(_('描述'), blank=True, null=True)
    default_fine = models.DecimalField(_('默认罚款金额'), max_digits=10, decimal_places=2, default=0)
    default_points = models.IntegerField(_('默认扣分'), default=0)
    is_active = models.BooleanField(_('是否启用'), default=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('违章类型')
        verbose_name_plural = _('违章类型')
        ordering = ['code', 'name']

    def __str__(self):
        return f'{self.code or ""} {self.name}'


class Violation(models.Model):
    """违章记录模型"""
    
    class Status(models.TextChoices):
        DRAFT = 'draft', _('草稿')
        PENDING = 'pending', _('待审核')
        APPROVED = 'approved', _('已通过')
        REJECTED = 'rejected', _('已驳回')
        PAID = 'paid', _('已处理')

    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.CASCADE,
        verbose_name=_('车辆'),
        related_name='violations'
    )
    violation_type = models.ForeignKey(
        ViolationType,
        on_delete=models.SET_NULL,
        verbose_name=_('违章类型'),
        null=True,
        related_name='violations'
    )
    violation_no = models.CharField(_('违章编号'), max_length=50, unique=True, blank=True, null=True)
    
    violation_date = models.DateTimeField(_('违章时间'))
    violation_location = models.CharField(_('违章地点'), max_length=200)
    violation_description = models.TextField(_('违章描述'))
    
    driver = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('驾驶员'),
        null=True,
        related_name='violations_as_driver',
        limit_choices_to={'is_driver': True}
    )
    submitter = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('提交人'),
        null=True,
        related_name='violations_submitted'
    )
    
    fine_amount = models.DecimalField(_('罚款金额'), max_digits=10, decimal_places=2, default=0)
    points = models.IntegerField(_('扣分'), default=0)
    
    status = models.CharField(
        _('状态'),
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT
    )
    
    is_duplicate = models.BooleanField(_('是否重复记录'), default=False)
    duplicate_of = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        verbose_name=_('重复记录'),
        null=True,
        blank=True,
        related_name='duplicates'
    )
    
    evidence_image = models.ImageField(_('违章照片'), upload_to='violations/', blank=True, null=True)
    ticket_image = models.ImageField(_('罚单照片'), upload_to='violations/', blank=True, null=True)
    
    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('审核人'),
        null=True,
        blank=True,
        related_name='violations_reviewed'
    )
    review_remarks = models.TextField(_('审核意见'), blank=True, null=True)
    reviewed_at = models.DateTimeField(_('审核时间'), blank=True, null=True)
    
    paid_at = models.DateTimeField(_('处理时间'), blank=True, null=True)
    paid_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('处理人'),
        null=True,
        blank=True,
        related_name='violations_paid'
    )
    
    remarks = models.TextField(_('备注'), blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('违章记录')
        verbose_name_plural = _('违章记录')
        ordering = ['-violation_date', '-created_at']

    def __str__(self):
        return f'{self.vehicle.plate_number} - {self.violation_description[:50]}'

    def check_duplicate(self):
        """检查是否为重复记录"""
        duplicates = Violation.objects.filter(
            vehicle=self.vehicle,
            violation_date=self.violation_date,
            violation_location=self.violation_location,
            violation_description=self.violation_description
        ).exclude(id=self.id)
        
        if duplicates.exists():
            self.is_duplicate = True
            self.duplicate_of = duplicates.first()
            return True
        return False

    def save(self, *args, **kwargs):
        if not self.id:
            self.check_duplicate()
        super().save(*args, **kwargs)


class ViolationReview(models.Model):
    """违章审核记录"""
    violation = models.ForeignKey(
        Violation,
        on_delete=models.CASCADE,
        verbose_name=_('违章记录'),
        related_name='reviews'
    )
    reviewer = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('审核人'),
        null=True
    )
    from_status = models.CharField(
        _('审核前状态'),
        max_length=20,
        choices=Violation.Status.choices
    )
    to_status = models.CharField(
        _('审核后状态'),
        max_length=20,
        choices=Violation.Status.choices
    )
    remarks = models.TextField(_('审核意见'))
    created_at = models.DateTimeField(_('审核时间'), auto_now_add=True)

    class Meta:
        verbose_name = _('违章审核记录')
        verbose_name_plural = _('违章审核记录')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.violation} - {self.get_to_status_display()}'


class Accident(models.Model):
    """事故记录模型"""
    
    class Severity(models.TextChoices):
        MINOR = 'minor', _('轻微事故')
        GENERAL = 'general', _('一般事故')
        SERIOUS = 'serious', _('重大事故')
        FATAL = 'fatal', _('特大事故')

    class Status(models.TextChoices):
        DRAFT = 'draft', _('草稿')
        PENDING = 'pending', _('待审核')
        APPROVED = 'approved', _('已通过')
        REJECTED = 'rejected', _('已驳回')
        RESOLVED = 'resolved', _('已处理')

    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.CASCADE,
        verbose_name=_('车辆'),
        related_name='accidents'
    )
    accident_no = models.CharField(_('事故编号'), max_length=50, unique=True, blank=True, null=True)
    
    accident_date = models.DateTimeField(_('事故时间'))
    accident_location = models.CharField(_('事故地点'), max_length=200)
    accident_description = models.TextField(_('事故描述'))
    
    severity = models.CharField(
        _('事故严重程度'),
        max_length=20,
        choices=Severity.choices,
        default=Severity.MINOR
    )
    
    driver = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('驾驶员'),
        null=True,
        related_name='accidents_as_driver',
        limit_choices_to={'is_driver': True}
    )
    submitter = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('提交人'),
        null=True,
        related_name='accidents_submitted'
    )
    
    other_party_info = models.TextField(_('对方信息'), blank=True, null=True)
    witness_info = models.TextField(_('证人信息'), blank=True, null=True)
    
    vehicle_damage = models.TextField(_('车辆损坏情况'), blank=True, null=True)
    personal_injury = models.TextField(_('人员伤亡情况'), blank=True, null=True)
    property_damage = models.TextField(_('财产损失情况'), blank=True, null=True)
    
    estimated_loss = models.DecimalField(_('预估损失'), max_digits=12, decimal_places=2, default=0)
    actual_loss = models.DecimalField(_('实际损失'), max_digits=12, decimal_places=2, default=0)
    insurance_claim = models.DecimalField(_('保险理赔'), max_digits=12, decimal_places=2, default=0)
    
    police_report_no = models.CharField(_('报案编号'), max_length=50, blank=True, null=True)
    insurance_claim_no = models.CharField(_('保险报案号'), max_length=50, blank=True, null=True)
    
    status = models.CharField(
        _('状态'),
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT
    )
    
    accident_images = models.ImageField(_('事故现场照片'), upload_to='accidents/', blank=True, null=True)
    police_report_image = models.ImageField(_('事故认定书'), upload_to='accidents/', blank=True, null=True)
    
    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('审核人'),
        null=True,
        blank=True,
        related_name='accidents_reviewed'
    )
    review_remarks = models.TextField(_('审核意见'), blank=True, null=True)
    reviewed_at = models.DateTimeField(_('审核时间'), blank=True, null=True)
    
    resolved_at = models.DateTimeField(_('处理完成时间'), blank=True, null=True)
    
    remarks = models.TextField(_('备注'), blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('事故记录')
        verbose_name_plural = _('事故记录')
        ordering = ['-accident_date', '-created_at']

    def __str__(self):
        return f'{self.vehicle.plate_number} - {self.accident_description[:50]}'

    def save(self, *args, **kwargs):
        if not self.accident_no and self.id:
            from datetime import datetime
            self.accident_no = f'ACC{datetime.now().strftime("%Y%m%d")}{self.id:06d}'
        super().save(*args, **kwargs)


class AccidentReview(models.Model):
    """事故审核记录"""
    accident = models.ForeignKey(
        Accident,
        on_delete=models.CASCADE,
        verbose_name=_('事故记录'),
        related_name='reviews'
    )
    reviewer = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('审核人'),
        null=True
    )
    from_status = models.CharField(
        _('审核前状态'),
        max_length=20,
        choices=Accident.Status.choices
    )
    to_status = models.CharField(
        _('审核后状态'),
        max_length=20,
        choices=Accident.Status.choices
    )
    remarks = models.TextField(_('审核意见'))
    created_at = models.DateTimeField(_('审核时间'), auto_now_add=True)

    class Meta:
        verbose_name = _('事故审核记录')
        verbose_name_plural = _('事故审核记录')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.accident} - {self.get_to_status_display()}'


class Responsibility(models.Model):
    """责任认定记录"""
    
    class PartyType(models.TextChoices):
        OUR_DRIVER = 'our_driver', _('我方驾驶员')
        OTHER_DRIVER = 'other_driver', _('对方驾驶员')
        THIRD_PARTY = 'third_party', _('第三方')
        INSURANCE = 'insurance', _('保险公司')
        COMPANY = 'company', _('公司')

    class ResponsibilityLevel(models.TextChoices):
        FULL = 'full', _('全部责任')
        PRIMARY = 'primary', _('主要责任')
        EQUAL = 'equal', _('同等责任')
        SECONDARY = 'secondary', _('次要责任')
        NO = 'no', _('无责任')

    accident = models.ForeignKey(
        Accident,
        on_delete=models.CASCADE,
        verbose_name=_('事故记录'),
        related_name='responsibilities'
    )
    party_type = models.CharField(
        _('责任方类型'),
        max_length=20,
        choices=PartyType.choices
    )
    party_name = models.CharField(_('责任方名称'), max_length=100)
    responsibility_level = models.CharField(
        _('责任程度'),
        max_length=20,
        choices=ResponsibilityLevel.choices
    )
    responsibility_percentage = models.IntegerField(_('责任比例(%)'), default=0)
    amount = models.DecimalField(_('承担金额'), max_digits=12, decimal_places=2, default=0)
    remarks = models.TextField(_('备注'), blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)

    class Meta:
        verbose_name = _('责任认定')
        verbose_name_plural = _('责任认定')
        ordering = ['id']

    def __str__(self):
        return f'{self.get_party_type_display()} - {self.get_responsibility_level_display()}'
