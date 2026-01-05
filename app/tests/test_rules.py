"""
Testes unitários para as regras de negócio.
"""
from decimal import Decimal
from django.test import TestCase
from app.rules import ReversibilityRulesEngine
from app.rules.enums import ReversibilityScope, Counterparty, ScopeApplicability
from app.exceptions import ScopeNotApplicableError, InvalidInputError


class ReversibilityRulesTestCase(TestCase):
    """Testes para o motor de regras de reversibilidade."""
    
    def setUp(self):
        """Configuração inicial para os testes."""
        self.engine = ReversibilityRulesEngine()
    
    def _create_test_input(self, scope='FULL', counterparty='OWNER', once_on_demurrage=False):
        """Helper para criar input de teste."""
        return {
            'counterparty': counterparty,
            'scope': scope,
            'once_on_demurrage_always_on_demurrage': once_on_demurrage,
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
    
    def test_validate_input_missing_fields(self):
        """Testa validação quando campos obrigatórios estão ausentes."""
        with self.assertRaises(InvalidInputError) as context:
            self.engine.calculate({'counterparty': 'OWNER'})  # Falta scope, rates, ports
        self.assertEqual(context.exception.field, 'scope')
    
    def test_validate_input_zero_rates(self):
        """Testa validação de rates zero."""
        input_data = self._create_test_input()
        input_data['rates']['load_contract'] = 0
        
        with self.assertRaises(InvalidInputError) as context:
            self.engine.calculate(input_data)
        self.assertEqual(context.exception.field, 'load_contract')
    
    def test_validate_input_negative_qty(self):
        """Testa validação de quantidade negativa."""
        input_data = self._create_test_input()
        input_data['ports']['load'][0]['qty_mt'] = -100
        
        with self.assertRaises(InvalidInputError) as context:
            self.engine.calculate(input_data)
        self.assertIn('qty_mt', context.exception.field)
    
    def test_applicability_owner_all_scopes(self):
        """Testa que OWNER pode usar todos os scopes."""
        for scope in ReversibilityScope:
            applicability = ScopeApplicability.check_applicability(Counterparty.OWNER, scope)
            self.assertEqual(applicability, ScopeApplicability.APPLICABLE)
    
    def test_applicability_shipper_only_load(self):
        """Testa que SHIPPER só pode usar LOAD_ONLY e NON_REVERSIBLE."""
        self.assertEqual(
            ScopeApplicability.check_applicability(Counterparty.SHIPPER, ReversibilityScope.LOAD_ONLY),
            ScopeApplicability.APPLICABLE
        )
        self.assertEqual(
            ScopeApplicability.check_applicability(Counterparty.SHIPPER, ReversibilityScope.NON_REVERSIBLE),
            ScopeApplicability.APPLICABLE
        )
        self.assertEqual(
            ScopeApplicability.check_applicability(Counterparty.SHIPPER, ReversibilityScope.FULL),
            ScopeApplicability.NOT_APPLICABLE
        )
        self.assertEqual(
            ScopeApplicability.check_applicability(Counterparty.SHIPPER, ReversibilityScope.DISCHARGE_ONLY),
            ScopeApplicability.NOT_APPLICABLE
        )
    
    def test_applicability_receiver_only_discharge(self):
        """Testa que RECEIVER só pode usar DISCHARGE_ONLY e NON_REVERSIBLE."""
        self.assertEqual(
            ScopeApplicability.check_applicability(Counterparty.RECEIVER, ReversibilityScope.DISCHARGE_ONLY),
            ScopeApplicability.APPLICABLE
        )
        self.assertEqual(
            ScopeApplicability.check_applicability(Counterparty.RECEIVER, ReversibilityScope.NON_REVERSIBLE),
            ScopeApplicability.APPLICABLE
        )
        self.assertEqual(
            ScopeApplicability.check_applicability(Counterparty.RECEIVER, ReversibilityScope.FULL),
            ScopeApplicability.NOT_APPLICABLE
        )
        self.assertEqual(
            ScopeApplicability.check_applicability(Counterparty.RECEIVER, ReversibilityScope.LOAD_ONLY),
            ScopeApplicability.NOT_APPLICABLE
        )
    
    def test_calculate_non_reversible(self):
        """Testa cálculo NON_REVERSIBLE com sinais mistos."""
        input_data = self._create_test_input(scope='NON_REVERSIBLE')
        input_data['ports']['load'][0]['actual_rate_mt_day'] = 500  # Mais lento = negativo
        input_data['ports']['discharge'][0]['actual_rate_mt_day'] = 10000  # Mais rápido = positivo
        
        result = self.engine.calculate(input_data)
        
        self.assertIn('result', result)
        self.assertIn('details', result)
        self.assertEqual(result['details']['scope'], 'NON_REVERSIBLE')
        self.assertIn('by_port', result['details'])
        # Deve ter 2 portos (1 load + 1 discharge)
        self.assertEqual(len(result['details']['by_port']), 2)
    
    def test_calculate_load_only(self):
        """Testa cálculo LOAD_ONLY com netting load e discharge por porto."""
        input_data = self._create_test_input(scope='LOAD_ONLY')
        input_data['ports']['load'].append({
            'name': 'LOAD PORT 2',
            'qty_mt': 20000,
            'actual_rate_mt_day': 2000
        })
        
        result = self.engine.calculate(input_data)
        
        self.assertIn('result', result)
        self.assertEqual(result['details']['scope'], 'LOAD_ONLY')
        self.assertIn('by_group', result['details'])
        self.assertIn('load', result['details']['by_group'])
        self.assertIn('discharge', result['details']['by_group'])
    
    def test_calculate_discharge_only(self):
        """Testa cálculo DISCHARGE_ONLY."""
        input_data = self._create_test_input(scope='DISCHARGE_ONLY')
        input_data['ports']['discharge'].append({
            'name': 'DISCHARGE PORT 2',
            'qty_mt': 25000,
            'actual_rate_mt_day': 8000
        })
        
        result = self.engine.calculate(input_data)
        
        self.assertIn('result', result)
        self.assertEqual(result['details']['scope'], 'DISCHARGE_ONLY')
        self.assertIn('by_group', result['details'])
    
    def test_calculate_full_with_once_on_demurrage_false(self):
        """
        Testa FULL com once_on_demurrage=false => usa despatch rate mesmo se negativo.
        
        REGRA ESPECIAL: Fidelidade ao Excel - contraintuitivo mas é a regra.
        """
        input_data = self._create_test_input(scope='FULL', once_on_demurrage=False)
        # Fazer result negativo (mais lento que o contratado)
        input_data['ports']['load'][0]['actual_rate_mt_day'] = 500
        
        result = self.engine.calculate(input_data)
        
        self.assertIn('result', result)
        self.assertEqual(result['details']['scope'], 'FULL')
        self.assertIn('rules', result['details'])
        # Deve usar despatch rate mesmo sendo negativo
        self.assertIn('despatch rate sempre', result['details']['rules']['rate_policy'])
    
    def test_calculate_full_with_once_on_demurrage_true(self):
        """Testa FULL com once_on_demurrage=true => usa demurrage rate sempre."""
        input_data = self._create_test_input(scope='FULL', once_on_demurrage=True)
        # Fazer result positivo (mais rápido que o contratado)
        input_data['ports']['load'][0]['actual_rate_mt_day'] = 15000
        
        result = self.engine.calculate(input_data)
        
        self.assertIn('result', result)
        self.assertIn('rules', result['details'])
        # Deve usar demurrage rate mesmo sendo positivo
        self.assertIn('demurrage rate sempre', result['details']['rules']['rate_policy'])
    
    def test_not_applicable_scope_raises_error(self):
        """Testa que scope não aplicável retorna erro 422."""
        input_data = self._create_test_input(scope='FULL', counterparty='SHIPPER')
        
        with self.assertRaises(ScopeNotApplicableError) as context:
            self.engine.calculate(input_data)
        
        self.assertEqual(context.exception.scope, 'FULL')
        self.assertEqual(context.exception.counterparty, 'SHIPPER')
    
    def test_rate_per_signal_negative_uses_demurrage(self):
        """Testa que result negativo usa demurrage rate."""
        result_days = Decimal('-5')
        demurrage = Decimal('30000')
        despatch = Decimal('15000')
        
        economic = self.engine._calculate_rate_per_signal(result_days, demurrage, despatch)
        
        # Deve ser negativo * demurrage = -150000
        self.assertEqual(economic, Decimal('-150000'))
    
    def test_rate_per_signal_positive_uses_despatch(self):
        """Testa que result positivo usa despatch rate."""
        result_days = Decimal('5')
        demurrage = Decimal('30000')
        despatch = Decimal('15000')
        
        economic = self.engine._calculate_rate_per_signal(result_days, demurrage, despatch)
        
        # Deve ser positivo * despatch = 75000
        self.assertEqual(economic, Decimal('75000'))
