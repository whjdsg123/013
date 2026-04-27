from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import (
    VehicleReservation, ReservationPriorityRule,
    QRCodeScanRecord, ReservationLog, ReservationConflict
)


class ReservationLogInline(admin.TabularInline):
    model = ReservationLog
    extra = 0
    readonly_fields = ['operator', 'action', 'from_status', 'to_status', 'remarks', 'created_at']
    fields = ['operator', 'action', 'from_status', 'to_status', 'remarks', 'created_at']


@admin.register(VehicleReservation)
class VehicleReservationAdmin(admin.ModelAdmin):
    list_display = [
        'reservation_no', 'vehicle', 'requester', 'department',
        'purpose', 'start_time', 'end_time', 'status', 'priority'
    ]
    list_filter = ['status', 'priority', 'need_driver']
    search_fields = [
        'reservation_no', 'vehicle__plate_number', 'requester__username',
        'purpose', 'destination'
    ]
    ordering = ['-created_at']
    readonly_fields = [
        'created_at', 'updated_at', 'reservation_no', 
        'duration_hours', 'distance'
    ]
    inlines = [ReservationLogInline]
    date_hierarchy = 'start_time'
    fieldsets = (
        (_('基本信息'), {
            'fields': ('reservation_no', 'vehicle')
        }),
        (_('申请人信息'), {
            'fields': ('requester', 'department', 'position_level', 'priority')
        }),
        (_('司机信息'), {
            'fields': ('driver', 'need_driver')
        }),
        (_('预约信息'), {
            'fields': ('purpose', 'destination', 'passengers', 'passenger_names')
        }),
        (_('时间信息'), {
            'fields': (
                'start_time', 'end_time', 'actual_start_time', 'actual_end_time',
                'qr_code_scanned_at', 'qr_code_returned_at'
            )
        }),
        (_('里程信息'), {
            'fields': ('start_mileage', 'end_mileage', 'distance', 'duration_hours')
        }),
        (_('状态信息'), {
            'fields': (
                'status', 'approved_by', 'approval_remarks', 'approved_at'
            )
        }),
        (_('其他信息'), {
            'fields': ('remarks',)
        }),
        (_('系统信息'), {
            'fields': ('created_at', 'updated_at')
        }),
    )
    actions = ['mark_as_approved', 'mark_as_confirmed', 'mark_as_cancelled']

    def mark_as_approved(self, request, queryset):
        queryset.update(status=VehicleReservation.Status.APPROVED)
    mark_as_approved.short_description = _('标记为已批准')

    def mark_as_confirmed(self, request, queryset):
        queryset.update(status=VehicleReservation.Status.CONFIRMED)
    mark_as_confirmed.short_description = _('标记为已确认')

    def mark_as_cancelled(self, request, queryset):
        queryset.update(status=VehicleReservation.Status.CANCELLED)
    mark_as_cancelled.short_description = _('标记为已取消')


@admin.register(ReservationPriorityRule)
class ReservationPriorityRuleAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'position_level', 'priority', 'can_reserve_advanced',
        'max_reserve_days', 'max_reserve_hours', 'auto_approve', 'is_active'
    ]
    list_filter = ['can_reserve_advanced', 'auto_approve', 'is_active']
    search_fields = ['name', 'position_level__name', 'description']
    ordering = ['priority']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = (
        (_('基本信息'), {
            'fields': ('name', 'position_level', 'description', 'is_active')
        }),
        (_('权限设置'), {
            'fields': (
                'can_reserve_advanced', 'max_reserve_days', 'max_reserve_hours',
                'advance_days_limit', 'auto_approve', 'priority'
            )
        }),
        (_('系统信息'), {
            'fields': ('created_at', 'updated_at')
        }),
    )


@admin.register(QRCodeScanRecord)
class QRCodeScanRecordAdmin(admin.ModelAdmin):
    list_display = [
        'reservation', 'vehicle', 'user', 'action_type',
        'scanned_at', 'mileage', 'fuel_level'
    ]
    list_filter = ['action_type']
    search_fields = ['vehicle__plate_number', 'user__username', 'location']
    ordering = ['-scanned_at']
    readonly_fields = ['created_at']
    date_hierarchy = 'scanned_at'
    fieldsets = (
        (_('基本信息'), {
            'fields': ('reservation', 'vehicle', 'user')
        }),
        (_('操作信息'), {
            'fields': ('action_type', 'scanned_at', 'location', 'device_info')
        }),
        (_('车辆状态'), {
            'fields': ('mileage', 'fuel_level')
        }),
        (_('其他信息'), {
            'fields': ('remarks',)
        }),
        (_('系统信息'), {
            'fields': ('created_at',)
        }),
    )


@admin.register(ReservationLog)
class ReservationLogAdmin(admin.ModelAdmin):
    list_display = [
        'reservation', 'operator', 'action', 'from_status', 'to_status', 'created_at'
    ]
    list_filter = ['to_status']
    search_fields = ['reservation__reservation_no', 'action', 'remarks']
    ordering = ['-created_at']
    readonly_fields = ['created_at']
    date_hierarchy = 'created_at'


@admin.register(ReservationConflict)
class ReservationConflictAdmin(admin.ModelAdmin):
    list_display = [
        'reservation', 'conflicting_reservation', 'conflict_type',
        'conflict_start', 'conflict_end', 'resolved', 'created_at'
    ]
    list_filter = ['resolved']
    search_fields = ['reservation__reservation_no', 'conflicting_reservation__reservation_no']
    ordering = ['-created_at']
    readonly_fields = ['created_at']
    date_hierarchy = 'created_at'
    fieldsets = (
        (_('基本信息'), {
            'fields': ('reservation', 'conflicting_reservation', 'conflict_type')
        }),
        (_('冲突时间'), {
            'fields': ('conflict_start', 'conflict_end')
        }),
        (_('解决信息'), {
            'fields': ('resolved', 'resolved_by', 'resolved_at', 'resolution_notes')
        }),
        (_('系统信息'), {
            'fields': ('created_at',)
        }),
    )
