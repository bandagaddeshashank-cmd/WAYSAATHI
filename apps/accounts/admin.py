from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'role', 'prefers_wheelchair', 'prefers_voice', 'is_staff')
    list_filter = ('role', 'prefers_wheelchair', 'prefers_voice', 'is_staff', 'is_active')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('WAYSAATHI Profile', {'fields': ('role', 'prefers_wheelchair', 'prefers_voice')}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('WAYSAATHI Profile', {'fields': ('email', 'role', 'prefers_wheelchair', 'prefers_voice')}),
    )
