"""
Testes para tasks assíncronas do Huey.
"""
from decimal import Decimal
from django.test import TestCase
from unittest.mock import patch, MagicMock
from app.models import ReversibilityCalculation
from app.tasks.reversibility_tasks import process_reversibility_calculation_async, log_calculation_result, cleanup_old_calculations
from django.utils import timezone
from datetime import timedelta


class ReversibilityTasksTestCase(TestCase):
    """Testes para tasks assíncronas."""
    
    def setUp(self):
        """Configuração inicial."""
        self.test_input_data = {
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
    
    @patch('app.tasks.ReversibilityService')
    def test_process_reversibility_calculation_async_success(self, mock_service_class):
        """Testa processamento assíncrono bem-sucedido."""
        # Criar cálculo pendente
        calculation = ReversibilityCalculation.objects.create(
            input_data=self.test_input_data,
            status='pending',
            rule_applied='FULL'
        )
        
        # Mock do service
        mock_service = MagicMock()
        mock_service_class.return_value = mock_service
        
        # Executar task
        process_reversibility_calculation_async(calculation.id)
        
        # Verificar que foi processado
        calculation.refresh_from_db()
        self.assertEqual(calculation.status, 'completed')
        mock_service._process_calculation.assert_called_once_with(calculation)
    
    @patch('app.tasks.ReversibilityService')
    def test_process_reversibility_calculation_async_error(self, mock_service_class):
        """Testa tratamento de erro no processamento assíncrono."""
        # Criar cálculo pendente
        calculation = ReversibilityCalculation.objects.create(
            input_data=self.test_input_data,
            status='pending',
            rule_applied='FULL'
        )
        
        # Mock do service para lançar erro
        mock_service = MagicMock()
        mock_service_class.return_value = mock_service
        mock_service._process_calculation.side_effect = Exception('Test error')
        
        # Executar task e verificar que erro é tratado
        with self.assertRaises(Exception):
            process_reversibility_calculation_async(calculation.id)
        
        # Verificar que status foi atualizado para error
        calculation.refresh_from_db()
        self.assertEqual(calculation.status, 'error')
        self.assertIn('Test error', calculation.error_message)
    
    def test_process_reversibility_calculation_async_not_found(self):
        """Testa erro quando cálculo não existe."""
        with self.assertRaises(ReversibilityCalculation.DoesNotExist):
            process_reversibility_calculation_async(99999)
    
    def test_log_calculation_result_success(self):
        """Testa logging de resultado de cálculo."""
        calculation = ReversibilityCalculation.objects.create(
            input_data=self.test_input_data,
            result=Decimal('1000.50'),
            status='completed',
            rule_applied='FULL'
        )
        
        # Executar task (não deve lançar exceção)
        log_calculation_result(calculation.id)
        
        # Verificar que cálculo ainda existe
        calculation.refresh_from_db()
        self.assertEqual(calculation.status, 'completed')
    
    def test_log_calculation_result_not_found(self):
        """Testa erro quando cálculo não existe no log."""
        with self.assertRaises(ReversibilityCalculation.DoesNotExist):
            log_calculation_result(99999)
    
    def test_cleanup_old_calculations(self):
        """Testa limpeza de cálculos antigos."""
        # Criar cálculos antigos
        old_date = timezone.now() - timedelta(days=100)
        old_calc1 = ReversibilityCalculation.objects.create(
            input_data=self.test_input_data,
            status='completed',
            created_at=old_date
        )
        old_calc2 = ReversibilityCalculation.objects.create(
            input_data=self.test_input_data,
            status='error',
            created_at=old_date
        )
        
        # Criar cálculo recente (não deve ser deletado)
        recent_calc = ReversibilityCalculation.objects.create(
            input_data=self.test_input_data,
            status='completed'
        )
        
        # Executar cleanup (com retention de 90 dias)
        with patch('app.tasks.settings') as mock_settings:
            mock_settings.CALCULATION_RETENTION_DAYS = 90
            cleanup_old_calculations()
        
        # Verificar que cálculos antigos foram deletados
        self.assertFalse(ReversibilityCalculation.objects.filter(id=old_calc1.id).exists())
        self.assertFalse(ReversibilityCalculation.objects.filter(id=old_calc2.id).exists())
        
        # Verificar que cálculo recente ainda existe
        self.assertTrue(ReversibilityCalculation.objects.filter(id=recent_calc.id).exists())
