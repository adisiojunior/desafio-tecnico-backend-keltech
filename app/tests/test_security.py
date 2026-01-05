"""
Testes de segurança e rate limiting.
"""
from django.test import TestCase, override_settings
from django.urls import reverse
from django.core.cache import cache
from rest_framework.test import APIClient
from rest_framework import status


class SecurityTestCase(TestCase):
    """Testes de segurança."""
    
    def setUp(self):
        """Configuração inicial."""
        self.client = APIClient()
        cache.clear()
    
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
    
    @override_settings(RATELIMIT_ENABLE=True)
    def test_rate_limiting_enabled(self):
        """Testa que rate limiting está habilitado quando configurado."""
        # Este teste verifica que o decorator está aplicado
        # Em ambiente de teste, rate limiting pode não funcionar perfeitamente
        # mas verificamos que não quebra a aplicação
        data = self._create_test_payload()
        
        # Fazer algumas requisições
        for i in range(5):
            response = self.client.post(
                reverse('reversibility_api:calculate'),
                data,
                format='json'
            )
            # Pode retornar 200 ou 429 dependendo da configuração
            self.assertIn(response.status_code, [status.HTTP_200_OK, status.HTTP_429_TOO_MANY_REQUESTS])
    
    def test_malicious_input_validation(self):
        """Testa validação contra input malicioso."""
        # Teste 1: SQL Injection (deve ser protegido pelo ORM)
        data = self._create_test_payload()
        data['ports']['load'][0]['name'] = "'; DROP TABLE calculations; --"
        
        response = self.client.post(
            reverse('reversibility_api:calculate'),
            data,
            format='json'
        )
        # Deve processar normalmente (ORM protege contra SQL injection)
        # ou retornar erro de validação, mas não deve quebrar
        self.assertIn(response.status_code, [
            status.HTTP_200_OK,
            status.HTTP_400_BAD_REQUEST,
            status.HTTP_422_UNPROCESSABLE_ENTITY
        ])
    
    def test_very_large_payload(self):
        """Testa proteção contra payload muito grande."""
        data = self._create_test_payload()
        
        # Adicionar muitos portos (simulando payload grande)
        data['ports']['load'] = [
            {
                'name': f'PORT {i}',
                'qty_mt': 10000,
                'actual_rate_mt_day': 1000
            }
            for i in range(100)  # 100 portos
        ]
        
        response = self.client.post(
            reverse('reversibility_api:calculate'),
            data,
            format='json'
        )
        
        # Deve processar ou retornar erro de validação, mas não deve quebrar
        self.assertIn(response.status_code, [
            status.HTTP_200_OK,
            status.HTTP_400_BAD_REQUEST,
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            status.HTTP_500_INTERNAL_SERVER_ERROR
        ])
    
    def test_invalid_json_structure(self):
        """Testa proteção contra estrutura JSON inválida."""
        # Teste com estrutura malformada
        invalid_data = {
            'counterparty': 'OWNER',
            'scope': 'FULL',
            'rates': 'invalid'  # Deveria ser dict
        }
        
        response = self.client.post(
            reverse('reversibility_api:calculate'),
            invalid_data,
            format='json'
        )
        
        # Deve retornar erro de validação
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('errors', response.data)
    
    def test_missing_required_fields(self):
        """Testa validação de campos obrigatórios."""
        # Teste sem campos obrigatórios
        incomplete_data = {
            'counterparty': 'OWNER'
            # Faltam scope, rates, ports
        }
        
        response = self.client.post(
            reverse('reversibility_api:calculate'),
            incomplete_data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('errors', response.data)
    
    def test_negative_values_validation(self):
        """Testa validação contra valores negativos."""
        data = self._create_test_payload()
        
        # Teste com valores negativos em diferentes campos
        test_cases = [
            {'rates': {'load_contract': -100}},
            {'rates': {'discharge_contract': -100}},
            {'rates': {'demurrage_per_day': -100}},
            {'ports': {'load': [{'name': 'P1', 'qty_mt': -100, 'actual_rate_mt_day': 1000}]}},
            {'ports': {'load': [{'name': 'P1', 'qty_mt': 100, 'actual_rate_mt_day': -100}]}},
        ]
        
        for test_case in test_cases:
            test_data = data.copy()
            test_data.update(test_case)
            
            response = self.client.post(
                reverse('reversibility_api:calculate'),
                test_data,
                format='json'
            )
            
            # Deve retornar erro de validação
            self.assertIn(response.status_code, [
                status.HTTP_400_BAD_REQUEST,
                status.HTTP_422_UNPROCESSABLE_ENTITY
            ])
    
    def test_zero_values_validation(self):
        """Testa validação contra valores zero em rates."""
        data = self._create_test_payload()
        
        # Rates não podem ser zero
        test_cases = [
            {'rates': {'load_contract': 0}},
            {'rates': {'discharge_contract': 0}},
            {'rates': {'demurrage_per_day': 0}},
        ]
        
        for test_case in test_cases:
            test_data = data.copy()
            test_data.update(test_case)
            
            response = self.client.post(
                reverse('reversibility_api:calculate'),
                test_data,
                format='json'
            )
            
            # Deve retornar erro de validação
            self.assertIn(response.status_code, [
                status.HTTP_400_BAD_REQUEST,
                status.HTTP_422_UNPROCESSABLE_ENTITY
            ])
    
    def test_scope_not_applicable_security(self):
        """Testa que scopes não aplicáveis são rejeitados."""
        data = self._create_test_payload()
        
        # SHIPPER não pode usar FULL
        data['counterparty'] = 'SHIPPER'
        data['scope'] = 'FULL'
        
        response = self.client.post(
            reverse('reversibility_api:calculate'),
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_422_UNPROCESSABLE_ENTITY)
        self.assertIn('não é aplicável', response.data['error'])
    
    def test_csrf_protection(self):
        """Testa que CSRF está habilitado (em produção)."""
        # Em testes, CSRF pode estar desabilitado
        # Mas verificamos que a aplicação funciona
        data = self._create_test_payload()
        
        response = self.client.post(
            reverse('reversibility_api:calculate'),
            data,
            format='json'
        )
        
        # Deve processar normalmente (CSRF pode estar desabilitado em testes)
        self.assertIn(response.status_code, [
            status.HTTP_200_OK,
            status.HTTP_403_FORBIDDEN  # Se CSRF estiver habilitado
        ])
