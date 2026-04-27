from django import forms
from django.utils.translation import gettext_lazy as _
from .models import (
    BudgetType, DepartmentBudget, BudgetFreeze,
    ExpenseReport, ExpenseItem
)
from core.models import Department
from vehicles.models import Vehicle, MaintenanceRecord


class DepartmentBudgetForm(forms.ModelForm):
    """部门预算表单"""
    
    class Meta:
        model = DepartmentBudget
        fields = [
            'department', 'budget_type', 'period_type', 'year', 'month',
            'total_amount', 'is_active'
        ]
        widgets = {
            'department': forms.Select(attrs={'class': 'form-select'}),
            'budget_type': forms.Select(attrs={'class': 'form-select'}),
            'period_type': forms.Select(attrs={'class': 'form-select'}),
            'year': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('请输入年份')}),
            'month': forms.Select(attrs={'class': 'form-select'}),
            'total_amount': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('请输入总预算额度')}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['month'].choices = [
            ('', _('请选择月份')),
            (1, _('1月')), (2, _('2月')), (3, _('3月')), (4, _('4月')),
            (5, _('5月')), (6, _('6月')), (7, _('7月')), (8, _('8月')),
            (9, _('9月')), (10, _('10月')), (11, _('11月')), (12, _('12月')),
        ]


class ExpenseReportForm(forms.ModelForm):
    """报销单表单"""
    
    class Meta:
        model = ExpenseReport
        fields = [
            'title', 'description', 'budget_type', 'vehicle',
            'maintenance_record'
        ]
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入报销标题')}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': _('请输入报销说明')}),
            'budget_type': forms.Select(attrs={'class': 'form-select'}),
            'vehicle': forms.Select(attrs={'class': 'form-select'}),
            'maintenance_record': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['vehicle'].required = False
        self.fields['maintenance_record'].required = False


class ExpenseItemForm(forms.ModelForm):
    """报销项目表单"""
    
    class Meta:
        model = ExpenseItem
        fields = [
            'name', 'description', 'date', 'quantity', 'unit_price',
            'invoice_no', 'invoice_image'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入项目名称')}),
            'description': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入项目描述')}),
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'unit_price': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'step': '0.01'}),
            'invoice_no': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入发票号')}),
            'invoice_image': forms.FileInput(attrs={'class': 'form-control'}),
        }


class ExpenseReviewForm(forms.Form):
    """报销审批表单"""
    APPROVE = 'approve'
    REJECT = 'reject'
    
    action = forms.ChoiceField(
        label=_('审批操作'),
        choices=[(APPROVE, _('批准')), (REJECT, _('驳回'))],
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'})
    )
    remarks = forms.CharField(
        label=_('审批意见'),
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': _('请输入审批意见')})
    )


class BudgetFreezeForm(forms.ModelForm):
    """预算冻结表单"""
    
    class Meta:
        model = BudgetFreeze
        fields = ['amount', 'reason']
        widgets = {
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('请输入冻结金额')}),
            'reason': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入冻结原因')}),
        }


class BudgetAdjustmentForm(forms.Form):
    """预算调整表单"""
    INCREASE = 'increase'
    DECREASE = 'decrease'
    
    adjustment_type = forms.ChoiceField(
        label=_('调整类型'),
        choices=[(INCREASE, _('增加预算')), (DECREASE, _('减少预算'))],
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'})
    )
    amount = forms.DecimalField(
        label=_('调整金额'),
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('请输入调整金额')})
    )
    reason = forms.CharField(
        label=_('调整原因'),
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': _('请输入调整原因')})
    )
