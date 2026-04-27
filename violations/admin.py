from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import (
    ViolationType, Violation, ViolationReview,
    Accident, AccidentReview, Responsibility
)


class ViolationReviewInline(admin.TabularInline):
    model = ViolationReview
    extra = 0
    readonly_fields = ['reviewer', 'from_status', 'to_status', 'remarks', 'created_at']
    fields = ['reviewer', 'from_status', 'to_status', 'remarks', 'created_at']


class ResponsibilityInline(admin.TabularInline):
    model = Responsibility
    extra = 1
    fields = ['party_type', 'party_name', 'responsibility_level', 'responsibility_percentage', 'amount', 'remarks']


class AccidentReviewInline(admin.TabularInline):
    model = AccidentReview
    extra = 0
    readonly_fields = ['reviewer', 'from_status', 'to_status', 'remarks', 'created_at']
    fields = ['reviewer', 'from_status', 'to_status', 'remarks', 'created_at']


@admin.register(ViolationType)
class ViolationTypeAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'default_fine', 'default_points', 'is_active', 'created_at']
    list_filter = ['is_active']
    search_fields = ['name', 'code', 'description']
    ordering = ['code', 'name']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Violation)
class ViolationAdmin(admin.ModelAdmin):
    list_display = [
        'vehicle', 'violation_type', 'violation_date', 'violation_location',
        'driver', 'fine_amount', 'points', 'status', 'is_duplicate'
    ]
    list_filter = ['status', 'violation_type', 'is_duplicate']
    search_fields = ['vehicle__plate_number', 'violation_location', 'violation_description']
    ordering = ['-violation_date', '-created_at']
    readonly_fields = ['created_at', 'updated_at', 'is_duplicate']
    inlines = [ViolationReviewInline]
    date_hierarchy = 'violation_date'
    fieldsets = (
        (_('基本信息'), {
            'fields': ('vehicle', 'violation_type', 'violation_no')
        }),
        (_('违章信息'), {
            'fields': ('violation_date', 'violation_location', 'violation_description')
        }),
        (_('人员信息'), {
            'fields': ('driver', 'submitter')
        }),
        (_('处罚信息'), {
            'fields': ('fine_amount', 'points')
        }),
        (_('状态信息'), {
            'fields': (
                'status', 'is_duplicate', 'duplicate_of',
                'reviewed_by', 'review_remarks', 'reviewed_at',
                'paid_at', 'paid_by'
            )
        }),
        (_('证据信息'), {
            'fields': ('evidence_image', 'ticket_image')
        }),
        (_('其他信息'), {
            'fields': ('remarks',)
        }),
        (_('系统信息'), {
            'fields': ('created_at', 'updated_at')
        }),
    )
    actions = ['mark_as_approved', 'mark_as_rejected']

    def mark_as_approved(self, request, queryset):
        queryset.update(status=Violation.Status.APPROVED)
    mark_as_approved.short_description = _('标记为已通过')

    def mark_as_rejected(self, request, queryset):
        queryset.update(status=Violation.Status.REJECTED)
    mark_as_rejected.short_description = _('标记为已驳回')


@admin.register(ViolationReview)
class ViolationReviewAdmin(admin.ModelAdmin):
    list_display = ['violation', 'reviewer', 'from_status', 'to_status', 'created_at']
    list_filter = ['to_status']
    search_fields = ['violation__vehicle__plate_number', 'remarks']
    ordering = ['-created_at']
    readonly_fields = ['created_at']
    date_hierarchy = 'created_at'


@admin.register(Accident)
class AccidentAdmin(admin.ModelAdmin):
    list_display = [
        'vehicle', 'accident_date', 'accident_location', 'severity',
        'driver', 'estimated_loss', 'actual_loss', 'status'
    ]
    list_filter = ['status', 'severity']
    search_fields = ['vehicle__plate_number', 'accident_location', 'accident_description']
    ordering = ['-accident_date', '-created_at']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [ResponsibilityInline, AccidentReviewInline]
    date_hierarchy = 'accident_date'
    fieldsets = (
        (_('基本信息'), {
            'fields': ('vehicle', 'accident_no')
        }),
        (_('事故信息'), {
            'fields': ('accident_date', 'accident_location', 'accident_description', 'severity')
        }),
        (_('人员信息'), {
            'fields': ('driver', 'submitter', 'other_party_info', 'witness_info')
        }),
        (_('损失信息'), {
            'fields': (
                'vehicle_damage', 'personal_injury', 'property_damage',
                'estimated_loss', 'actual_loss', 'insurance_claim'
            )
        }),
        (_('处理信息'), {
            'fields': ('police_report_no', 'insurance_claim_no', 'accident_images', 'police_report_image')
        }),
        (_('状态信息'), {
            'fields': (
                'status', 'reviewed_by', 'review_remarks', 'reviewed_at', 'resolved_at'
            )
        }),
        (_('其他信息'), {
            'fields': ('remarks',)
        }),
        (_('系统信息'), {
            'fields': ('created_at', 'updated_at')
        }),
    )
    actions = ['mark_as_approved', 'mark_as_rejected']

    def mark_as_approved(self, request, queryset):
        queryset.update(status=Accident.Status.APPROVED)
    mark_as_approved.short_description = _('标记为已通过')

    def mark_as_rejected(self, request, queryset):
        queryset.update(status=Accident.Status.REJECTED)
    mark_as_rejected.short_description = _('标记为已驳回')


@admin.register(AccidentReview)
class AccidentReviewAdmin(admin.ModelAdmin):
    list_display = ['accident', 'reviewer', 'from_status', 'to_status', 'created_at']
    list_filter = ['to_status']
    search_fields = ['accident__vehicle__plate_number', 'remarks']
    ordering = ['-created_at']
    readonly_fields = ['created_at']
    date_hierarchy = 'created_at'


@admin.register(Responsibility)
class ResponsibilityAdmin(admin.ModelAdmin):
    list_display = [
        'accident', 'party_type', 'party_name', 'responsibility_level',
        'responsibility_percentage', 'amount'
    ]
    list_filter = ['party_type', 'responsibility_level']
    search_fields = ['party_name', 'accident__vehicle__plate_number']
    ordering = ['id']
    readonly_fields = ['created_at']
    fieldsets = (
        (_('基本信息'), {
            'fields': ('accident',)
        }),
        (_('责任方信息'), {
            'fields': ('party_type', 'party_name')
        }),
        (_('责任认定'), {
            'fields': ('responsibility_level', 'responsibility_percentage', 'amount')
        }),
        (_('其他信息'), {
            'fields': ('remarks',)
        }),
        (_('系统信息'), {
            'fields': ('created_at',)
        }),
    )
