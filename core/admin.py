from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _
from .models import Department, PositionLevel, User


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'parent', 'manager', 'is_active', 'created_at']
    list_filter = ['is_active', 'parent']
    search_fields = ['name', 'code', 'description']
    ordering = ['code', 'name']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = (
        (_('基本信息'), {
            'fields': ('name', 'code', 'is_active')
        }),
        (_('层级信息'), {
            'fields': ('parent', 'manager')
        }),
        (_('其他信息'), {
            'fields': ('description',)
        }),
        (_('时间信息'), {
            'fields': ('created_at', 'updated_at')
        }),
    )


@admin.register(PositionLevel)
class PositionLevelAdmin(admin.ModelAdmin):
    list_display = ['name', 'level', 'priority', 'can_reserve_advanced', 'max_reserve_days']
    list_filter = ['can_reserve_advanced']
    search_fields = ['name', 'description']
    ordering = ['level']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = (
        (_('基本信息'), {
            'fields': ('name', 'level', 'description')
        }),
        (_('预约权限'), {
            'fields': ('priority', 'can_reserve_advanced', 'max_reserve_days')
        }),
        (_('时间信息'), {
            'fields': ('created_at', 'updated_at')
        }),
    )


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['username', 'full_name', 'role', 'department', 'position_level', 'is_active', 'is_staff']
    list_filter = ['role', 'is_active', 'is_staff', 'is_superuser', 'department', 'position_level', 'is_driver']
    search_fields = ['username', 'first_name', 'last_name', 'email', 'phone', 'id_card']
    ordering = ['username']
    readonly_fields = ['last_login', 'date_joined', 'created_at', 'updated_at']
    
    fieldsets = (
        (_('基本信息'), {
            'fields': ('username', 'password')
        }),
        (_('个人信息'), {
            'fields': ('first_name', 'last_name', 'email', 'phone', 'avatar', 'id_card')
        }),
        (_('权限信息'), {
            'fields': ('role', 'department', 'position_level', 'is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')
        }),
        (_('司机信息'), {
            'fields': ('is_driver', 'driver_license', 'driver_license_expiry')
        }),
        (_('时间信息'), {
            'fields': ('last_login', 'date_joined', 'created_at', 'updated_at')
        }),
    )
    
    add_fieldsets = (
        (_('基本信息'), {
            'classes': ('wide',),
            'fields': ('username', 'password1', 'password2')
        }),
        (_('个人信息'), {
            'fields': ('first_name', 'last_name', 'email', 'phone')
        }),
        (_('权限信息'), {
            'fields': ('role', 'department', 'position_level', 'is_active', 'is_staff', 'is_superuser')
        }),
    )

    def full_name(self, obj):
        return obj.get_full_name()
    full_name.short_description = _('姓名')
