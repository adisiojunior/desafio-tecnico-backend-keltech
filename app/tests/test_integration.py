"""
Testes de integração end-to-end.
"""
from decimal import Decimal
from django.test import TestCase, override_settings
from django.urls import reverse
from django.core.cache import cache
from rest_framework.test import APIClient
from rest_framework import status
from app.models import ReversibilityCalculation


@override_settings(RATELIMIT_ENABLE=False)
class ReversibilityIntegrationTestCase(TestCase):
    """Testes de integração end-to-end."""
    
    def setUp(self):
        """Configuração inicial."""
        self.client = APIClient()
        cache.clear()  # Limpar cache antes de cada teste
    
    def _create_test_payload(self):
        """Helper para criar payload de teste."""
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
    
    def test_full_calculation_flow_sync(self):
        """Testa fluxo completo: HTTP → Service → Rules → DB → Response."""
        data = self._create_test_payload()
        
        # Fazer requisição
        response = self.client.post(
            reverse('reversibility_api:calculate'),
            data,
            format='json'
        )
        
        # Verificar resposta HTTP
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('result', response.data)
        self.assertIn('economic_total', response.data['result'])
        
        # Verificar que foi salvo no banco
        calculation = ReversibilityCalculation.objects.latest('created_at')
        self.assertEqual(calculation.status, 'completed')
        self.assertIsNotNone(calculation.result)
        self.assertEqual(calculation.rule_applied, 'FULL')
    
    def test_full_calculation_flow_with_cache(self):
        """Testa que cache funciona corretamente."""
        data = self._create_test_payload()
        
        # Primeira requisição (não cacheada)
        response1 = self.client.post(
            reverse('reversibility_api:calculate'),
            data,
            format='json'
        )
        self.assertEqual(response1.status_code, status.HTTP_200_OK)
        self.assertFalse(response1.data['meta']['cached'])
        
        # Segunda requisição (deve usar cache)
        response2 = self.client.post(
            reverse('reversibility_api:calculate'),
            data,
            format='json'
        )
        self.assertEqual(response2.status_code, status.HTTP_200_OK)
        self.assertTrue(response2.data['meta']['cached'])
        
        # Resultados devem ser idênticos
        self.assertEqual(
            response1.data['result']['economic_total'],
            response2.data['result']['economic_total']
        )
    
    def test_async_calculation_flow(self):
        """Testa fluxo completo de cálculo assíncrono."""
        data = self._create_test_payload()
        
        # Criar tarefa assíncrona
        response = self.client.post(
            reverse('reversibility_api:calculate-async'),
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)
        task_id = response.data['task_id']
        
        # Verificar que cálculo foi criado
        calculation = ReversibilityCalculation.objects.get(id=task_id)
        self.assertEqual(calculation.status, 'pending')
        
        # Processar cálculo manualmente (simulando worker)
        from app.services import ReversibilityService
        service = ReversibilityService()
        service._process_calculation(calculation)
        
        # Consultar resultado
        task_url = reverse('reversibility_api:task-detail', args=[task_id])
        response = self.client.get(task_url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('result', response.data)
        self.assertIn('economic_total', response.data['result'])
    
    def test_calculation_list_and_detail_flow(self):
        """Testa fluxo de listagem e detalhes."""
        data = self._create_test_payload()
        
        # Criar alguns cálculos
        for i in range(3):
            self.client.post(
                reverse('reversibility_api:calculate'),
                data,
                format='json'
            )
        
        # Listar cálculos
        list_url = reverse('reversibility_api:calculation-list')
        response = self.client.get(list_url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.data), 3)
        
        # Obter detalhes de um cálculo
        calculation_id = response.data[0]['id']
        detail_url = reverse('reversibility_api:calculation-detail', args=[calculation_id])
        response = self.client.get(detail_url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['id'], calculation_id)
        self.assertIn('input_data', response.data)
        self.assertIn('result', response.data)
    
    def test_different_scopes_integration(self):
        """Testa integração com diferentes scopes."""
        base_data = self._create_test_payload()
        
        scopes = ['NON_REVERSIBLE', 'LOAD_ONLY', 'DISCHARGE_ONLY', 'FULL']
        
        for scope in scopes:
            data = base_data.copy()
            data['scope'] = scope
            
            response = self.client.post(
                reverse('reversibility_api:calculate'),
                data,
                format='json'
            )
            
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(response.data['details']['scope'], scope)
            self.assertIn('economic_total', response.data['result'])
    
    def test_error_handling_integration(self):
        """Testa tratamento de erros no fluxo completo."""
        # Teste 1: Validação de entrada
        data = self._create_test_payload()
        data['rates']['load_contract'] = -100  # Inválido
        
        response = self.client.post(
            reverse('reversibility_api:calculate'),
            data,
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        
        # Teste 2: Scope não aplicável
        data = self._create_test_payload()
        data['counterparty'] = 'SHIPPER'
        data['scope'] = 'FULL'  # Não aplicável
        
        response = self.client.post(
            reverse('reversibility_api:calculate'),
            data,
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_422_UNPROCESSABLE_ENTITY)
        self.assertIn('não é aplicável', response.data['error'])
