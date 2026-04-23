from django.contrib import admin
from .models import Department, Employee, FichePaie


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'created_at']
    search_fields = ['name']


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ['id', 'first_name', 'last_name', 'email', 'department', 'salary']
    list_filter = ['department']
    search_fields = ['first_name', 'last_name', 'email']


@admin.register(FichePaie)
class FichePaieAdmin(admin.ModelAdmin):
    list_display = ['id', 'employee', 'mois', 'salaire_brut', 'deductions', 'salaire_net', 'date_generation']
    list_filter = ['mois', 'date_generation']
    search_fields = ['employee__first_name', 'employee__last_name']