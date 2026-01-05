"""
Admin configuration for app models.
"""
from django.contrib import admin
from app.models import ReversibilityCalculation, ReversibilityParameter


@admin.register(ReversibilityCalculation)
class ReversibilityCalculationAdmin(admin.ModelAdmin):
    """Admin configuration for ReversibilityCalculation."""
    list_display = [
        'id',
        'status',
        'result',
        'is_reversible',
        'rule_applied',
        'created_at',
    ]
    list_filter = ['status', 'is_reversible', 'created_at']
    search_fields = ['rule_applied', 'formula_used']
    readonly_fields = ['created_at', 'updated_at', 'completed_at']
    
    fieldsets = (
        ('Input', {
            'fields': ('input_data',)
        }),
        ('Results', {
            'fields': ('result', 'is_reversible', 'rule_applied', 'formula_used', 'calculation_details')
        }),
        ('Status', {
            'fields': ('status', 'error_message')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'completed_at')
        }),
    )


@admin.register(ReversibilityParameter)
class ReversibilityParameterAdmin(admin.ModelAdmin):
    """Admin configuration for ReversibilityParameter."""
    list_display = ['name', 'value', 'category', 'created_at']
    list_filter = ['category', 'created_at']
    search_fields = ['name', 'description']
