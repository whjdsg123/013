from django import forms
from django.utils.translation import gettext_lazy as _
from datetime import datetime, timedelta
from .models import (
    VehicleReservation, ReservationPriorityRule,
    QRCodeScanRecord
)
from core.models import Department, User, PositionLevel
from vehicles.models import Vehicle


class VehicleReservationForm(forms.ModelForm):
    """车辆预约表单"""
    
    class Meta:
        model = VehicleReservation
        fields = [
            'vehicle', 'start_time', 'end_time', 'purpose',
            'destination', 'passengers', 'passenger_names',
            'driver', 'need_driver'
        ]
        widgets = {
            'vehicle': forms.Select(attrs={'class': 'form-select'}),
            'start_time': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'end_time': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'purpose': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入用车目的')}),
            'destination': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入目的地')}),
            'passengers': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 50}),
            'passenger_names': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': _('请输入乘车人员名单')}),
            'driver': forms.Select(attrs={'class': 'form-select'}),
            'need_driver': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        self.fields['vehicle'].queryset = Vehicle.objects.filter(status=Vehicle.Status.AVAILABLE)
        self.fields['driver'].queryset = User.objects.filter(is_driver=True, is_active=True)
        self.fields['driver'].required = False
        self.fields['passenger_names'].required = False
        self.fields['destination'].required = False

    def clean_start_time(self):
        start_time = self.cleaned_data.get('start_time')
        if start_time and start_time < datetime.now():
            raise forms.ValidationError(_('开始时间不能早于当前时间'))
        return start_time

    def clean_end_time(self):
        start_time = self.cleaned_data.get('start_time')
        end_time = self.cleaned_data.get('end_time')
        
        if start_time and end_time:
            if end_time <= start_time:
                raise forms.ValidationError(_('结束时间必须晚于开始时间'))
            
            if self.user:
                rule = ReservationPriorityRule.objects.filter(
                    position_level=self.user.position_level,
                    is_active=True
                ).first()
                
                max_days = rule.max_reserve_days if rule else 7
                if (end_time - start_time).days > max_days:
                    raise forms.ValidationError(_('预约天数超过最大限制（{}天）').format(max_days))
        
        return end_time

    def clean(self):
        cleaned_data = super().clean()
        vehicle = cleaned_data.get('vehicle')
        start_time = cleaned_data.get('start_time')
        end_time = cleaned_data.get('end_time')
        
        if vehicle and start_time and end_time:
            instance = self.instance
            exclude_id = instance.id if instance and instance.id else None
            
            conflicts = VehicleReservation.objects.filter(
                vehicle=vehicle,
                status__in=[
                    VehicleReservation.Status.APPROVED,
                    VehicleReservation.Status.CONFIRMED,
                    VehicleReservation.Status.IN_PROGRESS
                ]
            )
            
            if exclude_id:
                conflicts = conflicts.exclude(id=exclude_id)
            
            conflict = conflicts.filter(
                models.Q(start_time__lte=end_time) &
                models.Q(end_time__gte=start_time)
            ).first()
            
            if conflict:
                raise forms.ValidationError(
                    _('该时间段已被预约（{} - {}）').format(
                        conflict.start_time.strftime('%Y-%m-%d %H:%M'),
                        conflict.end_time.strftime('%Y-%m-%d %H:%M')
                    )
                )
        
        return cleaned_data


class ReservationReviewForm(forms.Form):
    """预约审批表单"""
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


class QRCodePickupForm(forms.Form):
    """扫码取车表单"""
    mileage = forms.IntegerField(
        label=_('当前里程(km)'),
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('请输入当前里程')})
    )
    fuel_level = forms.DecimalField(
        label=_('当前油量(L)'),
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('请输入当前油量'), 'step': '0.01'})
    )
    location = forms.CharField(
        label=_('取车位置'),
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入取车位置')})
    )


class QRCodeReturnForm(forms.Form):
    """扫码还车表单"""
    end_mileage = forms.IntegerField(
        label=_('结束里程(km)'),
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('请输入结束里程')})
    )
    end_fuel = forms.DecimalField(
        label=_('结束油量(L)'),
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('请输入结束油量'), 'step': '0.01'})
    )
    location = forms.CharField(
        label=_('还车位置'),
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入还车位置')})
    )
    remarks = forms.CharField(
        label=_('备注'),
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': _('请输入备注')})
    )


class ReservationCancelForm(forms.Form):
    """取消预约表单"""
    reason = forms.CharField(
        label=_('取消原因'),
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': _('请输入取消原因')})
    )


class ReservationConfirmForm(forms.Form):
    """确认预约表单"""
    remarks = forms.CharField(
        label=_('备注'),
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': _('请输入备注')})
    )
