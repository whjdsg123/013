from django import forms
from django.utils.translation import gettext_lazy as _
from .models import (
    ViolationType, Violation,
    Accident, Responsibility
)
from core.models import User
from vehicles.models import Vehicle


class ViolationForm(forms.ModelForm):
    """违章记录表单"""
    
    class Meta:
        model = Violation
        fields = [
            'vehicle', 'violation_type', 'violation_date', 'violation_location',
            'violation_description', 'driver', 'fine_amount', 'points',
            'evidence_image', 'ticket_image'
        ]
        widgets = {
            'vehicle': forms.Select(attrs={'class': 'form-select'}),
            'violation_type': forms.Select(attrs={'class': 'form-select'}),
            'violation_date': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'violation_location': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入违章地点')}),
            'violation_description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': _('请输入违章描述')}),
            'driver': forms.Select(attrs={'class': 'form-select'}),
            'fine_amount': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('请输入罚款金额')}),
            'points': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('请输入扣分')}),
            'evidence_image': forms.FileInput(attrs={'class': 'form-control'}),
            'ticket_image': forms.FileInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['driver'].required = False
        self.fields['evidence_image'].required = False
        self.fields['ticket_image'].required = False


class ViolationReviewForm(forms.Form):
    """违章审核表单"""
    APPROVE = 'approve'
    REJECT = 'reject'
    
    action = forms.ChoiceField(
        label=_('审核操作'),
        choices=[(APPROVE, _('通过')), (REJECT, _('驳回'))],
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'})
    )
    remarks = forms.CharField(
        label=_('审核意见'),
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': _('请输入审核意见')})
    )


class AccidentForm(forms.ModelForm):
    """事故记录表单"""
    
    class Meta:
        model = Accident
        fields = [
            'vehicle', 'accident_date', 'accident_location', 'accident_description',
            'severity', 'driver', 'other_party_info', 'witness_info',
            'vehicle_damage', 'personal_injury', 'property_damage',
            'estimated_loss', 'police_report_no', 'insurance_claim_no',
            'accident_images', 'police_report_image'
        ]
        widgets = {
            'vehicle': forms.Select(attrs={'class': 'form-select'}),
            'accident_date': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'accident_location': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入事故地点')}),
            'accident_description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': _('请输入事故描述')}),
            'severity': forms.Select(attrs={'class': 'form-select'}),
            'driver': forms.Select(attrs={'class': 'form-select'}),
            'other_party_info': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': _('请输入对方信息')}),
            'witness_info': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': _('请输入证人信息')}),
            'vehicle_damage': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': _('请输入车辆损坏情况')}),
            'personal_injury': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': _('请输入人员伤亡情况')}),
            'property_damage': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': _('请输入财产损失情况')}),
            'estimated_loss': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('请输入预估损失')}),
            'police_report_no': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入报案编号')}),
            'insurance_claim_no': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入保险报案号')}),
            'accident_images': forms.FileInput(attrs={'class': 'form-control'}),
            'police_report_image': forms.FileInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in ['driver', 'other_party_info', 'witness_info', 
                          'vehicle_damage', 'personal_injury', 'property_damage',
                          'police_report_no', 'insurance_claim_no', 'accident_images', 'police_report_image']:
            self.fields[field_name].required = False


class AccidentReviewForm(forms.Form):
    """事故审核表单"""
    APPROVE = 'approve'
    REJECT = 'reject'
    
    action = forms.ChoiceField(
        label=_('审核操作'),
        choices=[(APPROVE, _('通过')), (REJECT, _('驳回'))],
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'})
    )
    remarks = forms.CharField(
        label=_('审核意见'),
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': _('请输入审核意见')})
    )


class ResponsibilityForm(forms.ModelForm):
    """责任认定表单"""
    
    class Meta:
        model = Responsibility
        fields = [
            'party_type', 'party_name', 'responsibility_level',
            'responsibility_percentage', 'amount', 'remarks'
        ]
        widgets = {
            'party_type': forms.Select(attrs={'class': 'form-select'}),
            'party_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入责任方名称')}),
            'responsibility_level': forms.Select(attrs={'class': 'form-select'}),
            'responsibility_percentage': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('请输入责任比例(%)')}),
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('请输入承担金额')}),
            'remarks': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': _('请输入备注')}),
        }


class AccidentResolveForm(forms.Form):
    """事故处理完成表单"""
    actual_loss = forms.DecimalField(
        label=_('实际损失'),
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('请输入实际损失')})
    )
    insurance_claim = forms.DecimalField(
        label=_('保险理赔'),
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('请输入保险理赔金额')})
    )
    remarks = forms.CharField(
        label=_('处理备注'),
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': _('请输入处理备注')})
    )


class DuplicateCheckForm(forms.Form):
    """查重表单"""
    vehicle = forms.ModelChoiceField(
        label=_('车辆'),
        queryset=Vehicle.objects.all(),
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    violation_date = forms.DateTimeField(
        label=_('违章时间'),
        widget=forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'})
    )
    violation_location = forms.CharField(
        label=_('违章地点'),
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入违章地点')})
    )
    violation_description = forms.CharField(
        label=_('违章描述'),
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': _('请输入违章描述')})
    )
