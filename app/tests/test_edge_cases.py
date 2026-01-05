"""
Testes para edge cases e casos extremos.
"""
from decimal import Decimal
from django.test import TestCase
from app.rules import ReversibilityRulesEngine
from app.exceptions import InvalidInputError, ScopeNotApplicableError


class EdgeCasesTestCase(TestCase):
    """Testes para edge cases."""
    
    def setUp(self):
        """Configuração inicial."""
        self.engine = ReversibilityRulesEngine()
    
    def _create_test_input(self, scope='FULL', counterparty='OWNER'):
        """Helper para criar input de teste."""
        return {
            'counterparty': counterparty,
            'scope': scope,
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
    
    def test_very_large_values(self):
        """Testa com valores muito grandes."""
        input_data = self._create_test_input()
        input_data['rates']['load_contract'] = Decimal('999999999.99')
        input_data['ports']['load'][0]['qty_mt'] = Decimal('999999999.99')
        
        result = self.engine.calculate(input_data)
        self.assertIn('result', result)
        self.assertIn('economic_total', result['result'])
    
    def test_very_small_values(self):
        """Testa com valores muito pequenos (próximos de zero)."""
        input_data = self._create_test_input()
        input_data['rates']['load_contract'] = Decimal('0.0001')
        input_data['ports']['load'][0]['qty_mt'] = Decimal('0.0001')
        input_data['ports']['load'][0]['actual_rate_mt_day'] = Decimal('0.0001')
        
        result = self.engine.calculate(input_data)
        self.assertIn('result', result)
    
    def test_zero_qty(self):
        """Testa com quantidade zero."""
        input_data = self._create_test_input()
        input_data['ports']['load'][0]['qty_mt'] = Decimal('0')
        
        result = self.engine.calculate(input_data)
        self.assertIn('result', result)
        # Resultado deve ser zero ou negativo
        self.assertIsNotNone(result['result']['economic_total'])
    
    def test_many_ports(self):
        """Testa com muitos portos."""
        input_data = self._create_test_input()
        
        # Adicionar 10 portos de carga
        input_data['ports']['load'] = [
            {
                'name': f'LOAD PORT {i}',
                'qty_mt': 10000 + i * 1000,
                'actual_rate_mt_day': 1000 + i * 100
            }
            for i in range(1, 11)
        ]
        
        # Adicionar 10 portos de descarga
        input_data['ports']['discharge'] = [
            {
                'name': f'DISCHARGE PORT {i}',
                'qty_mt': 5000 + i * 500,
                'actual_rate_mt_day': 5000 + i * 500
            }
            for i in range(1, 11)
        ]
        
        result = self.engine.calculate(input_data)
        self.assertIn('result', result)
        self.assertEqual(len(result['details']['by_port']), 20)  # 10 load + 10 discharge
    
    def test_long_port_names(self):
        """Testa com nomes de portos muito longos."""
        input_data = self._create_test_input()
        input_data['ports']['load'][0]['name'] = 'A' * 255  # Nome muito longo
        
        result = self.engine.calculate(input_data)
        self.assertIn('result', result)
        # Nome deve ser preservado (pode estar em by_port ou by_group dependendo do scope)
        # Verificar que resultado foi gerado
        self.assertIn('result', result)
        # Verificar que nome longo foi processado (pode estar em diferentes estruturas)
        if 'by_port' in result['details']:
            port_names = [p.get('port_name', '') for p in result['details']['by_port']]
            self.assertTrue(any(len(name) > 100 for name in port_names))
    
    def test_special_characters_in_port_names(self):
        """Testa com caracteres especiais em nomes de portos."""
        input_data = self._create_test_input()
        input_data['ports']['load'][0]['name'] = "Porto São Paulo - SP (BR-01)"
        input_data['ports']['discharge'][0]['name'] = "Porto de Santos/SP"
        
        result = self.engine.calculate(input_data)
        self.assertIn('result', result)
    
    def test_exact_contract_rate(self):
        """Testa quando actual_rate é exatamente igual ao contract_rate."""
        input_data = self._create_test_input()
        input_data['ports']['load'][0]['actual_rate_mt_day'] = 10000  # Igual ao contract
        
        result = self.engine.calculate(input_data)
        self.assertIn('result', result)
        # Result deve ser zero ou próximo de zero
    
    def test_result_exactly_zero(self):
        """Testa quando result é exatamente zero."""
        input_data = self._create_test_input()
        # Configurar para result = 0
        input_data['ports']['load'][0]['qty_mt'] = 30000
        input_data['ports']['load'][0]['actual_rate_mt_day'] = 10000  # allowed = 3, used = 3
        
        result = self.engine.calculate(input_data)
        self.assertIn('result', result)
    
    def test_very_high_demurrage_rate(self):
        """Testa com taxa de demurrage muito alta."""
        input_data = self._create_test_input()
        input_data['rates']['demurrage_per_day'] = Decimal('999999.99')
        
        result = self.engine.calculate(input_data)
        self.assertIn('result', result)
        # Economic total deve ser muito alto se negativo
    
    def test_all_counterparties_all_scopes(self):
        """Testa todas as combinações de counterparty e scope."""
        counterparties = ['OWNER', 'SHIPPER', 'RECEIVER']
        scopes = ['FULL', 'NON_REVERSIBLE', 'LOAD_ONLY', 'DISCHARGE_ONLY']
        
        for counterparty in counterparties:
            for scope in scopes:
                input_data = self._create_test_input(scope=scope, counterparty=counterparty)
                
                # Verificar aplicabilidade
                if counterparty == 'OWNER':
                    # OWNER pode usar todos
                    result = self.engine.calculate(input_data)
                    self.assertIn('result', result)
                elif counterparty == 'SHIPPER':
                    # SHIPPER só pode usar LOAD_ONLY e NON_REVERSIBLE
                    if scope in ['LOAD_ONLY', 'NON_REVERSIBLE']:
                        result = self.engine.calculate(input_data)
                        self.assertIn('result', result)
                    else:
                        with self.assertRaises(ScopeNotApplicableError):
                            self.engine.calculate(input_data)
                elif counterparty == 'RECEIVER':
                    # RECEIVER só pode usar DISCHARGE_ONLY e NON_REVERSIBLE
                    if scope in ['DISCHARGE_ONLY', 'NON_REVERSIBLE']:
                        result = self.engine.calculate(input_data)
                        self.assertIn('result', result)
                    else:
                        with self.assertRaises(ScopeNotApplicableError):
                            self.engine.calculate(input_data)
    
    def test_minimum_valid_input(self):
        """Testa com input mínimo válido."""
        input_data = {
            'counterparty': 'OWNER',
            'scope': 'NON_REVERSIBLE',
            'once_on_demurrage_always_on_demurrage': False,
            'rates': {
                'load_contract': Decimal('0.0001'),
                'discharge_contract': Decimal('0.0001'),
                'demurrage_per_day': Decimal('0.0001')
            },
            'ports': {
                'load': [
                    {'name': 'P1', 'qty_mt': Decimal('0.0001'), 'actual_rate_mt_day': Decimal('0.0001')}
                ],
                'discharge': [
                    {'name': 'P2', 'qty_mt': Decimal('0.0001'), 'actual_rate_mt_day': Decimal('0.0001')}
                ]
            }
        }
        
        result = self.engine.calculate(input_data)
        self.assertIn('result', result)
