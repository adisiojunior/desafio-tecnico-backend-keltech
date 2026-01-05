"""
Testes para a camada de serviços.
"""
from decimal import Decimal
from unittest.mock import patch
from django.test import TestCase
from app.services import ReversibilityService
from app.models import ReversibilityCalculation
from app.exceptions import InvalidInputError


class ReversibilityServiceTestCase(TestCase):
    """Testes para o serviço de reversibilidade."""
    
    def setUp(self):
        """Configuração inicial."""
        self.service = ReversibilityService()
    
    def _create_test_input(self):
        """Helper para criar input de teste."""
        return {
            'counterparty': 'OWNER',
            'scope': 'FULL',
            'once_on_demurrage_always_on_demurrage': False,
            'rates': {
                'load_contract': 10000,
                'discharge_contract': 5000,
                'demurrage_per_day': 30000
            },
            'ports': {
                'load': [
                    {'name': 'LOAD PORT 1', 'qty_mt': 30000, 'actual_rate_mt_day': 1000}
                ],
                'discharge': [
                    {'name': 'DISCHARGE PORT 1', 'qty_mt': 15000, 'actual_rate_mt_day': 7200}
                ]
            }
        }
    
    def test_calculate_sync(self):
        """Testa cálculo síncrono."""
        input_data = self._create_test_input()
        
        result = self.service.calculate_sync(input_data)
        
        self.assertIn('result', result)
        self.assertIn('details', result)
        self.assertIn('economic_total', result['result'])
        
        # Verifica que foi salvo no banco
        calculation = ReversibilityCalculation.objects.latest('created_at')
        self.assertEqual(calculation.status, 'completed')
        self.assertIsNotNone(calculation.result)
    
    @patch('app.services.process_reversibility_calculation_async')
    def test_calculate_async(self, mock_task):
        """Testa início de cálculo assíncrono."""
        input_data = self._create_test_input()
        
        calculation = self.service.calculate_async(input_data)
        
        self.assertIsInstance(calculation, ReversibilityCalculation)
        self.assertEqual(calculation.status, 'pending')
        self.assertEqual(calculation.rule_applied, 'FULL')
        # Verificar que task foi chamada
        mock_task.delay.assert_called_once_with(calculation.id)
    
    def test_get_calculation(self):
        """Testa recuperação de cálculo."""
        input_data = self._create_test_input()
        calculation = self.service.calculate_sync(input_data)
        
        # Busca pelo ID do cálculo salvo
        saved_calc = ReversibilityCalculation.objects.latest('created_at')
        retrieved = self.service.get_calculation(saved_calc.id)
        self.assertEqual(saved_calc.id, retrieved.id)
    
    def test_get_calculation_not_found(self):
        """Testa erro quando cálculo não existe."""
        with self.assertRaises(ValueError):
            self.service.get_calculation(99999)
    
    def test_list_calculations(self):
        """Testa listagem de cálculos."""
        input_data = self._create_test_input()
        self.service.calculate_sync(input_data)
        
        calculations = self.service.list_calculations(limit=10)
        self.assertGreater(len(calculations), 0)
    
    def test_list_calculations_with_filters(self):
        """Testa listagem com filtros."""
        input_data = self._create_test_input()
        self.service.calculate_sync(input_data)
        
        # Filtrar por status
        calculations = self.service.list_calculations(filters={'status': 'completed'}, limit=10)
        self.assertGreater(len(calculations), 0)
        for calc in calculations:
            self.assertEqual(calc.status, 'completed')