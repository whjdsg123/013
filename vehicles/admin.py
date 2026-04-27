from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import (
    VehicleType, VehicleBrand, Vehicle, VehicleStatusHistory,
    MaintenanceRecord, MaintenanceItem, VehicleUsageRecord, VehicleScrap
)


@admin.register(VehicleType)
class VehicleTypeAdmin(admin.ModelAdmin):
    list_display = ['name', 'is_advanced', 'description', 'created_at']
    list_filter = ['is_advanced']
    search_fields = ['name', 'description']
    ordering = ['name']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(VehicleBrand)
class VehicleBrandAdmin(admin.ModelAdmin):
    list_display = ['name', 'logo', 'description', 'created_at']
    search_fields = ['name', 'description']
    ordering = ['name']
    readonly_fields = ['created_at', 'updated_at']


class MaintenanceItemInline(admin.TabularInline):
    model = MaintenanceItem
    extra = 1
    fields = ['name', 'description', 'quantity', 'unit_price', 'total_price']
    readonly_fields = ['total_price']


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = [
        'plate_number', 'brand', 'model', 'vehicle_type', 
        'status', 'department', 'assigned_driver',
        'current_mileage', 'inspection_expiry', 'insurance_expiry'
    ]
    list_filter = ['status', 'vehicle_type', 'fuel_type', 'department', 'brand']
    search_fields = ['plate_number', 'vin', 'engine_number', 'model']
    ordering = ['-created_at']
    readonly_fields = [
        'created_at', 'updated_at', 'is_available', 
        'needs_inspection_soon', 'needs_insurance_soon'
    ]
    fieldsets = (
        (_('基本信息'), {
            'fields': ('plate_number', 'vin', 'engine_number', 'image')
        }),
        (_('车辆属性'), {
            'fields': ('vehicle_type', 'brand', 'model', 'color', 'fuel_type', 'fuel_capacity')
        }),
        (_('采购信息'), {
            'fields': ('purchase_date', 'purchase_price', 'registration_date')
        }),
        (_('状态信息'), {
            'fields': (
                'status', 'current_mileage', 'max_mileage', 
                'current_fuel_level', 'location', 'qr_code'
            )
        }),
        (_('管理信息'), {
            'fields': ('department', 'assigned_driver')
        }),
        (_('有效期信息'), {
            'fields': ('inspection_expiry', 'insurance_expiry')
        }),
        (_('其他信息'), {
            'fields': ('remarks',)
        }),
        (_('系统信息'), {
            'fields': (
                'created_at', 'updated_at', 'is_available', 
                'needs_inspection_soon', 'needs_insurance_soon'
            )
        }),
    )
    actions = ['mark_as_available', 'mark_as_maintenance']

    def mark_as_available(self, request, queryset):
        queryset.update(status=Vehicle.Status.AVAILABLE)
    mark_as_available.short_description = _('标记为可用')

    def mark_as_maintenance(self, request, queryset):
        queryset.update(status=Vehicle.Status.MAINTENANCE)
    mark_as_maintenance.short_description = _('标记为维保中')


@admin.register(VehicleStatusHistory)
class VehicleStatusHistoryAdmin(admin.ModelAdmin):
    list_display = ['vehicle', 'from_status', 'to_status', 'changed_by', 'reason', 'created_at']
    list_filter = ['to_status']
    search_fields = ['vehicle__plate_number', 'reason', 'remarks']
    ordering = ['-created_at']
    readonly_fields = ['created_at']
    date_hierarchy = 'created_at'


@admin.register(MaintenanceRecord)
class MaintenanceRecordAdmin(admin.ModelAdmin):
    list_display = [
        'vehicle', 'title', 'type', 'status', 
        'scheduled_date', 'cost', 'created_by'
    ]
    list_filter = ['type', 'status']
    search_fields = ['vehicle__plate_number', 'title', 'description']
    ordering = ['-created_at']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [MaintenanceItemInline]
    date_hierarchy = 'scheduled_date'
    fieldsets = (
        (_('基本信息'), {
            'fields': ('vehicle', 'type', 'title', 'description')
        }),
        (_('时间信息'), {
            'fields': ('scheduled_date', 'start_date', 'end_date')
        }),
        (_('里程信息'), {
            'fields': ('mileage_at_service', 'next_service_mileage', 'next_service_date')
        }),
        (_('费用信息'), {
            'fields': ('cost', 'service_provider')
        }),
        (_('状态信息'), {
            'fields': ('status', 'created_by')
        }),
        (_('其他信息'), {
            'fields': ('remarks',)
        }),
        (_('系统信息'), {
            'fields': ('created_at', 'updated_at')
        }),
    )


@admin.register(MaintenanceItem)
class MaintenanceItemAdmin(admin.ModelAdmin):
    list_display = ['maintenance', 'name', 'quantity', 'unit_price', 'total_price']
    search_fields = ['name', 'maintenance__vehicle__plate_number']
    ordering = ['id']
    readonly_fields = ['total_price']


@admin.register(VehicleUsageRecord)
class VehicleUsageRecordAdmin(admin.ModelAdmin):
    list_display = [
        'vehicle', 'driver', 'user', 'department', 'purpose',
        'start_time', 'end_time', 'distance', 'duration_hours'
    ]
    list_filter = ['department', 'driver']
    search_fields = ['vehicle__plate_number', 'purpose', 'destination', 'user__username']
    ordering = ['-created_at']
    readonly_fields = ['created_at', 'updated_at']
    date_hierarchy = 'start_time'
    fieldsets = (
        (_('基本信息'), {
            'fields': ('vehicle', 'driver', 'user', 'department', 'purpose', 'destination')
        }),
        (_('时间信息'), {
            'fields': ('start_time', 'end_time', 'qr_code_scanned_at', 'qr_code_returned_at')
        }),
        (_('里程信息'), {
            'fields': ('start_mileage', 'end_mileage', 'distance', 'duration_hours')
        }),
        (_('油量信息'), {
            'fields': ('start_fuel', 'end_fuel')
        }),
        (_('其他信息'), {
            'fields': ('remarks',)
        }),
        (_('系统信息'), {
            'fields': ('created_at', 'updated_at')
        }),
    )


@admin.register(VehicleScrap)
class VehicleScrapAdmin(admin.ModelAdmin):
    list_display = [
        'vehicle', 'scrap_date', 'scrap_reason', 'status',
        'requested_by', 'approved_by', 'scrap_value'
    ]
    list_filter = ['status']
    search_fields = ['vehicle__plate_number', 'scrap_reason', 'scrap_provider']
    ordering = ['-created_at']
    readonly_fields = ['created_at', 'updated_at']
    date_hierarchy = 'scrap_date'
    fieldsets = (
        (_('基本信息'), {
            'fields': ('vehicle', 'scrap_reason', 'scrap_provider')
        }),
        (_('状态信息'), {
            'fields': ('status', 'requested_by', 'approved_by')
        }),
        (_('时间信息'), {
            'fields': ('scrap_date', 'approved_date', 'completed_date')
        }),
        (_('财务信息'), {
            'fields': ('scrap_value', 'scrap_certificate')
        }),
        (_('其他信息'), {
            'fields': ('remarks',)
        }),
        (_('系统信息'), {
            'fields': ('created_at', 'updated_at')
        }),
    )
