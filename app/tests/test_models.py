"""
Testes para os modelos.
"""
from django.test import TestCase
from app.models import ReversibilityCalculation, ReversibilityParameter
from decimal import Decimal


class ReversibilityModelTestCase(TestCase):
    """Testes para os modelos de reversibilidade."""
    
    def test_create_parameter(self):
        """Testa criação de parâmetro."""
        param = ReversibilityParameter.objects.create(
            name='test_param',
            value=Decimal('100.50'),
            description='Test parameter',
            category='test'
        )
        
        self.assertEqual(param.name, 'test_param')
        self.assertEqual(param.value, Decimal('100.50'))
    
    def test_create_calculation(self):
        """Testa criação de cálculo."""
        calculation = ReversibilityCalculation.objects.create(
            input_data={'parametro_a': 100, 'parametro_b': 5},
            result=Decimal('42.75'),
            is_reversible=True,
            rule_applied='test_rule',
            formula_used='test_formula'
        )
        
        self.assertEqual(calculation.status, 'pending')
        self.assertTrue(calculation.is_reversible)
