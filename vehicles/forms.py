from django import forms
from django.utils.translation import gettext_lazy as _
from .models import (
    Vehicle, MaintenanceRecord, MaintenanceItem,
    VehicleUsageRecord, VehicleScrap
)
from core.models import Department, User


class VehicleForm(forms.ModelForm):
    """车辆表单"""
    
    class Meta:
        model = Vehicle
        fields = [
            'plate_number', 'vin', 'engine_number', 'vehicle_type',
            'brand', 'model', 'color', 'purchase_date', 'purchase_price',
            'current_mileage', 'max_mileage', 'fuel_type', 'fuel_capacity',
            'registration_date', 'inspection_expiry', 'insurance_expiry',
            'department', 'assigned_driver', 'location', 'image', 'remarks'
        ]
        widgets = {
            'plate_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入车牌号')}),
            'vin': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入车架号')}),
            'engine_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入发动机号')}),
            'model': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入车型')}),
            'color': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入车身颜色')}),
            'purchase_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'purchase_price': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('请输入采购价格')}),
            'current_mileage': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('请输入当前里程')}),
            'max_mileage': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('请输入报废里程')}),
            'fuel_capacity': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('请输入油箱容量')}),
            'registration_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'inspection_expiry': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'insurance_expiry': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'location': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入停放位置')}),
            'remarks': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': _('请输入备注')}),
            'vehicle_type': forms.Select(attrs={'class': 'form-select'}),
            'brand': forms.Select(attrs={'class': 'form-select'}),
            'fuel_type': forms.Select(attrs={'class': 'form-select'}),
            'department': forms.Select(attrs={'class': 'form-select'}),
            'assigned_driver': forms.Select(attrs={'class': 'form-select'}),
            'image': forms.FileInput(attrs={'class': 'form-control'}),
        }


class MaintenanceRecordForm(forms.ModelForm):
    """维保记录表单"""
    
    class Meta:
        model = MaintenanceRecord
        fields = [
            'vehicle', 'type', 'title', 'description', 'scheduled_date',
            'start_date', 'end_date', 'mileage_at_service', 'next_service_mileage',
            'next_service_date', 'cost', 'service_provider', 'status'
        ]
        widgets = {
            'vehicle': forms.Select(attrs={'class': 'form-select'}),
            'type': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入维保标题')}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': _('请输入维保描述')}),
            'scheduled_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'start_date': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'end_date': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'mileage_at_service': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('请输入服务时里程')}),
            'next_service_mileage': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('请输入下次保养里程')}),
            'next_service_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'cost': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('请输入维保费用')}),
            'service_provider': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入服务商')}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }


class MaintenanceItemForm(forms.ModelForm):
    """维保项目表单"""
    
    class Meta:
        model = MaintenanceItem
        fields = ['name', 'description', 'quantity', 'unit_price']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入项目名称')}),
            'description': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入项目描述')}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'unit_price': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'step': '0.01'}),
        }


class VehicleUsageRecordForm(forms.ModelForm):
    """车辆使用记录表单"""
    
    class Meta:
        model = VehicleUsageRecord
        fields = [
            'vehicle', 'driver', 'user', 'department', 'purpose',
            'destination', 'start_time', 'start_mileage', 'start_fuel'
        ]
        widgets = {
            'vehicle': forms.Select(attrs={'class': 'form-select'}),
            'driver': forms.Select(attrs={'class': 'form-select'}),
            'user': forms.Select(attrs={'class': 'form-select'}),
            'department': forms.Select(attrs={'class': 'form-select'}),
            'purpose': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入使用目的')}),
            'destination': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入目的地')}),
            'start_time': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'start_mileage': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('请输入开始里程')}),
            'start_fuel': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('请输入开始油量')}),
        }


class VehicleUsageEndForm(forms.Form):
    """结束使用表单"""
    end_mileage = forms.IntegerField(
        label=_('结束里程(km)'),
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('请输入结束里程')})
    )
    end_fuel = forms.DecimalField(
        label=_('结束油量(L)'),
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('请输入结束油量'), 'step': '0.01'})
    )
    remarks = forms.CharField(
        label=_('备注'),
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': _('请输入备注')})
    )


class VehicleScrapForm(forms.ModelForm):
    """车辆报废表单"""
    
    class Meta:
        model = VehicleScrap
        fields = ['scrap_reason', 'scrap_value', 'scrap_provider']
        widgets = {
            'scrap_reason': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': _('请输入报废原因')}),
            'scrap_value': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': _('请输入残值')}),
            'scrap_provider': forms.TextInput(attrs={'class': 'form-control', 'placeholder': _('请输入报废机构')}),
        }


class VehicleStatusChangeForm(forms.Form):
    """车辆状态变更表单"""
    reason = forms.CharField(
        label=_('变更原因'),
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': _('请输入变更原因')})
    )
    remarks = forms.CharField(
        label=_('备注'),
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': _('请输入备注')})
    )
