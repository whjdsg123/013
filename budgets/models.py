from django.db import models
from django.utils.translation import gettext_lazy as _
from core.models import Department, User


class BudgetType(models.Model):
    """预算类型模型"""
    
    class Category(models.TextChoices):
        FUEL = 'fuel', _('油费预算')
        MAINTENANCE = 'maintenance', _('维修预算')
        INSURANCE = 'insurance', _('保险预算')
        INSPECTION = 'inspection', _('年检预算')
        OTHER = 'other', _('其他预算')

    name = models.CharField(_('预算类型名称'), max_length=50, unique=True)
    category = models.CharField(
        _('预算类别'),
        max_length=20,
        choices=Category.choices,
        default=Category.FUEL
    )
    description = models.TextField(_('描述'), blank=True, null=True)
    is_active = models.BooleanField(_('是否启用'), default=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('预算类型')
        verbose_name_plural = _('预算类型')
        ordering = ['name']

    def __str__(self):
        return self.name


class DepartmentBudget(models.Model):
    """部门年度/月度预算模型"""
    
    class PeriodType(models.TextChoices):
        YEARLY = 'yearly', _('年度预算')
        MONTHLY = 'monthly', _('月度预算')

    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        verbose_name=_('部门'),
        related_name='budgets'
    )
    budget_type = models.ForeignKey(
        BudgetType,
        on_delete=models.CASCADE,
        verbose_name=_('预算类型'),
        related_name='department_budgets'
    )
    period_type = models.CharField(
        _('周期类型'),
        max_length=10,
        choices=PeriodType.choices,
        default=PeriodType.MONTHLY
    )
    year = models.IntegerField(_('年份'))
    month = models.IntegerField(_('月份'), blank=True, null=True, help_text=_('月度预算必填，年度预算留空'))
    
    total_amount = models.DecimalField(_('总预算额度'), max_digits=12, decimal_places=2)
    used_amount = models.DecimalField(_('已使用额度'), max_digits=12, decimal_places=2, default=0)
    frozen_amount = models.DecimalField(_('已冻结额度'), max_digits=12, decimal_places=2, default=0)
    remaining_amount = models.DecimalField(_('剩余可用额度'), max_digits=12, decimal_places=2, default=0)
    
    is_active = models.BooleanField(_('是否有效'), default=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('部门预算')
        verbose_name_plural = _('部门预算')
        unique_together = ['department', 'budget_type', 'period_type', 'year', 'month']
        ordering = ['-year', '-month', 'department']

    def __str__(self):
        period = f'{self.year}年'
        if self.month:
            period += f'{self.month}月'
        return f'{self.department.name} - {self.budget_type.name} - {period}'

    def save(self, *args, **kwargs):
        self.remaining_amount = self.total_amount - self.used_amount - self.frozen_amount
        super().save(*args, **kwargs)

    @property
    def available_amount(self):
        return self.remaining_amount


class BudgetFreeze(models.Model):
    """预算冻结记录"""
    
    class Status(models.TextChoices):
        FROZEN = 'frozen', _('已冻结')
        RELEASED = 'released', _('已释放')
        CONSUMED = 'consumed', _('已消费')

    department_budget = models.ForeignKey(
        DepartmentBudget,
        on_delete=models.CASCADE,
        verbose_name=_('部门预算'),
        related_name='freezes'
    )
    amount = models.DecimalField(_('冻结金额'), max_digits=12, decimal_places=2)
    reason = models.CharField(_('冻结原因'), max_length=200)
    reference_type = models.CharField(_('关联类型'), max_length=50, blank=True, null=True)
    reference_id = models.IntegerField(_('关联ID'), blank=True, null=True)
    
    status = models.CharField(
        _('状态'),
        max_length=20,
        choices=Status.choices,
        default=Status.FROZEN
    )
    frozen_at = models.DateTimeField(_('冻结时间'), auto_now_add=True)
    released_at = models.DateTimeField(_('释放/消费时间'), blank=True, null=True)
    released_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('操作人'),
        null=True,
        blank=True
    )
    remarks = models.TextField(_('备注'), blank=True, null=True)
    
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('预算冻结记录')
        verbose_name_plural = _('预算冻结记录')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.department_budget} - {self.amount}元'


class ExpenseReport(models.Model):
    """报销单模型"""
    
    class Status(models.TextChoices):
        DRAFT = 'draft', _('草稿')
        PENDING = 'pending', _('待审核')
        APPROVED = 'approved', _('已批准')
        REJECTED = 'rejected', _('已驳回')
        PAID = 'paid', _('已付款')
        CANCELLED = 'cancelled', _('已取消')

    report_no = models.CharField(_('报销单号'), max_length=30, unique=True, blank=True, null=True)
    title = models.CharField(_('报销标题'), max_length=200)
    description = models.TextField(_('报销说明'), blank=True, null=True)
    
    applicant = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('申请人'),
        null=True,
        related_name='expense_reports'
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        verbose_name=_('所属部门'),
        null=True,
        related_name='expense_reports'
    )
    budget_type = models.ForeignKey(
        BudgetType,
        on_delete=models.SET_NULL,
        verbose_name=_('预算类型'),
        null=True,
        related_name='expense_reports'
    )
    
    total_amount = models.DecimalField(_('总金额'), max_digits=12, decimal_places=2, default=0)
    
    vehicle = models.ForeignKey(
        'vehicles.Vehicle',
        on_delete=models.SET_NULL,
        verbose_name=_('关联车辆'),
        null=True,
        blank=True,
        related_name='expense_reports'
    )
    maintenance_record = models.ForeignKey(
        'vehicles.MaintenanceRecord',
        on_delete=models.SET_NULL,
        verbose_name=_('关联维保记录'),
        null=True,
        blank=True,
        related_name='expense_reports'
    )
    
    status = models.CharField(
        _('状态'),
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT
    )
    budget_freeze = models.OneToOneField(
        BudgetFreeze,
        on_delete=models.SET_NULL,
        verbose_name=_('关联预算冻结'),
        null=True,
        blank=True,
        related_name='expense_report'
    )
    
    submitted_at = models.DateTimeField(_('提交时间'), blank=True, null=True)
    approved_at = models.DateTimeField(_('批准时间'), blank=True, null=True)
    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('审批人'),
        null=True,
        blank=True,
        related_name='approved_expenses'
    )
    approval_remarks = models.TextField(_('审批意见'), blank=True, null=True)
    
    paid_at = models.DateTimeField(_('付款时间'), blank=True, null=True)
    paid_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('付款人'),
        null=True,
        blank=True,
        related_name='paid_expenses'
    )
    
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('报销单')
        verbose_name_plural = _('报销单')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.report_no or "未生成单号"} - {self.title}'

    def save(self, *args, **kwargs):
        if not self.report_no and self.id:
            from datetime import datetime
            self.report_no = f'EXP{datetime.now().strftime("%Y%m%d")}{self.id:06d}'
        super().save(*args, **kwargs)


class ExpenseItem(models.Model):
    """报销项目明细"""
    expense_report = models.ForeignKey(
        ExpenseReport,
        on_delete=models.CASCADE,
        verbose_name=_('报销单'),
        related_name='items'
    )
    name = models.CharField(_('项目名称'), max_length=200)
    description = models.TextField(_('项目描述'), blank=True, null=True)
    date = models.DateField(_('发生日期'), blank=True, null=True)
    quantity = models.IntegerField(_('数量'), default=1)
    unit_price = models.DecimalField(_('单价'), max_digits=10, decimal_places=2, default=0)
    total_price = models.DecimalField(_('小计'), max_digits=12, decimal_places=2, default=0)
    
    invoice_no = models.CharField(_('发票号'), max_length=50, blank=True, null=True)
    invoice_image = models.ImageField(_('发票照片'), upload_to='invoices/', blank=True, null=True)
    
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)

    class Meta:
        verbose_name = _('报销项目')
        verbose_name_plural = _('报销项目')
        ordering = ['id']

    def __str__(self):
        return f'{self.name} - {self.total_price}元'

    def save(self, *args, **kwargs):
        self.total_price = self.quantity * self.unit_price
        super().save(*args, **kwargs)
        if self.expense_report:
            from django.db.models import Sum
            total = self.expense_report.items.aggregate(Sum('total_price'))['total_price__sum'] or 0
            ExpenseReport.objects.filter(id=self.expense_report.id).update(total_amount=total)


class BudgetTransaction(models.Model):
    """预算交易记录（用于审计）"""
    
    class TransactionType(models.TextChoices):
        ALLOCATION = 'allocation', _('预算分配')
        FREEZE = 'freeze', _('预算冻结')
        RELEASE = 'release', _('预算释放')
        EXPENSE = 'expense', _('预算消费')
        ADJUSTMENT = 'adjustment', _('预算调整')
        ROLLBACK = 'rollback', _('预算回滚')

    department_budget = models.ForeignKey(
        DepartmentBudget,
        on_delete=models.CASCADE,
        verbose_name=_('部门预算'),
        related_name='transactions'
    )
    transaction_type = models.CharField(
        _('交易类型'),
        max_length=20,
        choices=TransactionType.choices
    )
    amount = models.DecimalField(_('交易金额'), max_digits=12, decimal_places=2)
    before_total = models.DecimalField(_('变更前总额'), max_digits=12, decimal_places=2)
    before_used = models.DecimalField(_('变更前已用'), max_digits=12, decimal_places=2)
    before_frozen = models.DecimalField(_('变更前冻结'), max_digits=12, decimal_places=2)
    after_total = models.DecimalField(_('变更后总额'), max_digits=12, decimal_places=2)
    after_used = models.DecimalField(_('变更后已用'), max_digits=12, decimal_places=2)
    after_frozen = models.DecimalField(_('变更后冻结'), max_digits=12, decimal_places=2)
    
    description = models.CharField(_('交易描述'), max_length=200)
    reference_type = models.CharField(_('关联类型'), max_length=50, blank=True, null=True)
    reference_id = models.IntegerField(_('关联ID'), blank=True, null=True)
    
    operated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        verbose_name=_('操作人'),
        null=True
    )
    created_at = models.DateTimeField(_('交易时间'), auto_now_add=True)

    class Meta:
        verbose_name = _('预算交易记录')
        verbose_name_plural = _('预算交易记录')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.get_transaction_type_display()} - {self.amount}元'
