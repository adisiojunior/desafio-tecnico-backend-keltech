"""
Models for reversibility calculations.
"""
from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal


class ReversibilityParameter(models.Model):
    """
    Model to store parameters from the Excel spreadsheet.
    These parameters define the rules and formulas for reversibility calculations.
    """
    name = models.CharField(max_length=255, unique=True, help_text="Parameter name from spreadsheet")
    value = models.DecimalField(
        max_digits=20, 
        decimal_places=10,
        validators=[MinValueValidator(Decimal('0'))],
        help_text="Parameter value"
    )
    description = models.TextField(blank=True, help_text="Description of the parameter")
    category = models.CharField(max_length=100, blank=True, help_text="Parameter category")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'reversibility_parameters'
        verbose_name = 'Reversibility Parameter'
        verbose_name_plural = 'Reversibility Parameters'
        ordering = ['category', 'name']

    def __str__(self):
        return f"{self.name}: {self.value}"


class ReversibilityCalculation(models.Model):
    """
    Model to store calculation requests and results.
    """
    # Input parameters (stored as JSON for flexibility)
    input_data = models.JSONField(help_text="Input parameters for the calculation")
    
    # Calculation results
    result = models.DecimalField(
        max_digits=20,
        decimal_places=10,
        null=True,
        blank=True,
        help_text="Calculated reversibility result"
    )
    is_reversible = models.BooleanField(
        null=True,
        blank=True,
        help_text="Whether the operation is reversible"
    )
    
    # Metadata
    rule_applied = models.CharField(
        max_length=255,
        blank=True,
        help_text="Name of the business rule applied"
    )
    formula_used = models.CharField(
        max_length=500,
        blank=True,
        help_text="Formula used in the calculation"
    )
    calculation_details = models.JSONField(
        default=dict,
        blank=True,
        help_text="Detailed breakdown of the calculation"
    )
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending'),
            ('processing', 'Processing'),
            ('completed', 'Completed'),
            ('error', 'Error'),
        ],
        default='pending'
    )
    error_message = models.TextField(blank=True, help_text="Error message if calculation failed")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'reversibility_calculations'
        verbose_name = 'Reversibility Calculation'
        verbose_name_plural = 'Reversibility Calculations'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['is_reversible']),
        ]

    def __str__(self):
        return f"Calculation #{self.id} - {self.status}"
