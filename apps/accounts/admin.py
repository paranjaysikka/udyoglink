from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Company, CompanyImage, Role, User


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ('code', 'name')


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    fieldsets = BaseUserAdmin.fieldsets + (
        ('UdyogLink Profile', {'fields': ('phone', 'city', 'state', 'roles', 'active_role', 'avatar')}),
    )
    list_display = ('username', 'email', 'city', 'state', 'active_role', 'is_staff')
    filter_horizontal = ('roles', 'groups', 'user_permissions')


class CompanyImageInline(admin.TabularInline):
    model = CompanyImage
    extra = 1


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ('name', 'business_type', 'city', 'state', 'reliability_score', 'is_verified', 'is_approved')
    list_filter = ('business_type', 'state', 'is_verified', 'is_approved')
    search_fields = ('name', 'gst_number', 'city')
    inlines = [CompanyImageInline]
