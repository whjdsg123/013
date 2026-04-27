from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import (
    BudgetType, DepartmentBudget, BudgetFreeze,
    ExpenseReport, ExpenseItem, BudgetTransaction
)


class ExpenseItemInline(admin.TabularInline):
    model = ExpenseItem
    extra = 1
    fields = ['name', 'description', 'date', 'quantity', 'unit_price', 'total_price', 'invoice_no']
    readonly_fields = ['total_price']


@admin.register(BudgetType)
class BudgetTypeAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'is_active', 'description', 'created_at']
    list_filter = ['category', 'is_active']
    search_fields = ['name', 'description']
    ordering = ['name']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(DepartmentBudget)
class DepartmentBudgetAdmin(admin.ModelAdmin):
    list_display = [
        'department', 'budget_type', 'period_type', 'year', 'month',
        'total_amount', 'used_amount', 'frozen_amount', 'remaining_amount', 'is_active'
    ]
    list_filter = ['period_type', 'is_active', 'budget_type', 'department']
    search_fields = ['department__name', 'budget_type__name', 'year']
    ordering = ['-year', '-month', 'department']
    readonly_fields = ['created_at', 'updated_at', 'remaining_amount', 'available_amount']
    date_hierarchy = 'created_at'
    fieldsets = (
        (_('基本信息'), {
            'fields': ('department', 'budget_type', 'period_type', 'is_active')
        }),
        (_('周期信息'), {
            'fields': ('year', 'month')
        }),
        (_('金额信息'), {
            'fields': ('total_amount', 'used_amount', 'frozen_amount', 'remaining_amount')
        }),
        (_('系统信息'), {
            'fields': ('created_at', 'updated_at')
        }),
    )


@admin.register(BudgetFreeze)
class BudgetFreezeAdmin(admin.ModelAdmin):
    list_display = [
        'department_budget', 'amount', 'reason', 'status',
        'frozen_at', 'released_at', 'released_by'
    ]
    list_filter = ['status']
    search_fields = ['reason', 'department_budget__department__name']
    ordering = ['-created_at']
    readonly_fields = ['created_at', 'updated_at']
    date_hierarchy = 'frozen_at'
    fieldsets = (
        (_('基本信息'), {
            'fields': ('department_budget', 'amount', 'reason')
        }),
        (_('关联信息'), {
            'fields': ('reference_type', 'reference_id')
        }),
        (_('状态信息'), {
            'fields': ('status', 'frozen_at', 'released_at', 'released_by')
        }),
        (_('其他信息'), {
            'fields': ('remarks',)
        }),
        (_('系统信息'), {
            'fields': ('created_at', 'updated_at')
        }),
    )


@admin.register(ExpenseReport)
class ExpenseReportAdmin(admin.ModelAdmin):
    list_display = [
        'report_no', 'title', 'applicant', 'department', 'budget_type',
        'total_amount', 'status', 'submitted_at', 'approved_at'
    ]
    list_filter = ['status', 'budget_type', 'department']
    search_fields = ['report_no', 'title', 'applicant__username', 'description']
    ordering = ['-created_at']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [ExpenseItemInline]
    date_hierarchy = 'submitted_at'
    fieldsets = (
        (_('基本信息'), {
            'fields': ('report_no', 'title', 'description')
        }),
        (_('申请信息'), {
            'fields': ('applicant', 'department', 'budget_type')
        }),
        (_('关联信息'), {
            'fields': ('vehicle', 'maintenance_record', 'budget_freeze')
        }),
        (_('金额信息'), {
            'fields': ('total_amount',)
        }),
        (_('状态信息'), {
            'fields': (
                'status', 'submitted_at', 'approved_at', 'approved_by',
                'approval_remarks', 'paid_at', 'paid_by'
            )
        }),
        (_('系统信息'), {
            'fields': ('created_at', 'updated_at')
        }),
    )


@admin.register(ExpenseItem)
class ExpenseItemAdmin(admin.ModelAdmin):
    list_display = [
        'expense_report', 'name', 'date', 'quantity', 'unit_price', 'total_price', 'invoice_no'
    ]
    search_fields = ['name', 'invoice_no', 'expense_report__report_no']
    ordering = ['id']
    readonly_fields = ['total_price']


@admin.register(BudgetTransaction)
class BudgetTransactionAdmin(admin.ModelAdmin):
    list_display = [
        'department_budget', 'transaction_type', 'amount', 'description',
        'operated_by', 'created_at'
    ]
    list_filter = ['transaction_type']
    search_fields = ['description', 'department_budget__department__name']
    ordering = ['-created_at']
    readonly_fields = ['created_at']
    date_hierarchy = 'created_at'
    fieldsets = (
        (_('基本信息'), {
            'fields': ('department_budget', 'transaction_type', 'amount', 'description')
        }),
        (_('关联信息'), {
            'fields': ('reference_type', 'reference_id')
        }),
        (_('变更前'), {
            'fields': ('before_total', 'before_used', 'before_frozen')
        }),
        (_('变更后'), {
            'fields': ('after_total', 'after_used', 'after_frozen')
        }),
        (_('操作信息'), {
            'fields': ('operated_by',)
        }),
        (_('系统信息'), {
            'fields': ('created_at',)
        }),
    )
