"""
Testes para os endpoints da API.
"""
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status


@override_settings(RATELIMIT_ENABLE=False)  # Desabilitar rate limiting nos testes
class ReversibilityAPITestCase(TestCase):
    """Testes para a API de reversibilidade."""
    
    def setUp(self):
        """Configuração inicial."""
        self.client = APIClient()
        self.calculate_url = reverse('reversibility_api:calculate')
        self.calculate_async_url = reverse('reversibility_api:calculate-async')
    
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
    
    def test_calculate_endpoint_success(self):
        """Testa endpoint de cálculo com sucesso."""
        data = self._create_test_payload()
        
        response = self.client.post(self.calculate_url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('result', response.data)
        self.assertIn('details', response.data)
        self.assertIn('economic_total', response.data['result'])
        self.assertIn('currency', response.data['result'])
    
    def test_calculate_endpoint_validation_error(self):
        """Testa validação de entrada."""
        data = self._create_test_payload()
        data['rates']['load_contract'] = -100  # Valor negativo
        
        response = self.client.post(self.calculate_url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('errors', response.data)
    
    def test_calculate_endpoint_not_applicable_scope(self):
        """Testa erro quando scope não é aplicável."""
        data = self._create_test_payload()
        data['counterparty'] = 'SHIPPER'
        data['scope'] = 'FULL'  # Não aplicável para SHIPPER
        
        response = self.client.post(self.calculate_url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_422_UNPROCESSABLE_ENTITY)
        self.assertIn('error', response.data)
    
    def test_calculate_async_endpoint(self):
        """Testa endpoint de cálculo assíncrono."""
        data = self._create_test_payload()
        
        response = self.client.post(self.calculate_async_url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)
        self.assertIn('task_id', response.data)
        self.assertIn('status', response.data)
    
    def test_task_detail_endpoint(self):
        """Testa endpoint de detalhes de tarefa."""
        # Primeiro criar uma tarefa assíncrona
        data = self._create_test_payload()
        async_response = self.client.post(self.calculate_async_url, data, format='json')
        task_id = async_response.data['task_id']
        
        # Consultar status
        task_url = reverse('reversibility_api:task-detail', args=[task_id])
        response = self.client.get(task_url)
        
        self.assertIn(response.status_code, [status.HTTP_200_OK, status.HTTP_202_ACCEPTED])
        self.assertIn('status', response.data)
    
    def test_health_check(self):
        """Testa endpoint de health check."""
        response = self.client.get('/health/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('status', response.data)
    
    def test_calculate_non_reversible(self):
        """Testa cálculo NON_REVERSIBLE."""
        data = self._create_test_payload()
        data['scope'] = 'NON_REVERSIBLE'
        
        response = self.client.post(self.calculate_url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['details']['scope'], 'NON_REVERSIBLE')
    
    def test_calculate_load_only(self):
        """Testa cálculo LOAD_ONLY."""
        data = self._create_test_payload()
        data['scope'] = 'LOAD_ONLY'
        
        response = self.client.post(self.calculate_url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['details']['scope'], 'LOAD_ONLY')
        self.assertIn('by_group', response.data['details'])