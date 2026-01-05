"""
Testes para funções utilitárias.
"""
from decimal import Decimal
from django.test import TestCase
from unittest.mock import patch
from app.utils.helpers import convert_decimals_to_serializable, validate_required_env


class UtilsHelpersTestCase(TestCase):
    """Testes para funções utilitárias."""
    
    def test_convert_decimals_to_serializable_single_decimal(self):
        """Testa conversão de um único Decimal."""
        value = Decimal('123.45')
        result = convert_decimals_to_serializable(value)
        self.assertEqual(result, 123.45)
        self.assertIsInstance(result, float)
    
    def test_convert_decimals_to_serializable_dict(self):
        """Testa conversão de Decimal em dicionário."""
        data = {
            'value': Decimal('100.50'),
            'amount': Decimal('200.75'),
            'string': 'test'
        }
        result = convert_decimals_to_serializable(data)
        self.assertEqual(result['value'], 100.50)
        self.assertEqual(result['amount'], 200.75)
        self.assertEqual(result['string'], 'test')
        self.assertIsInstance(result['value'], float)
    
    def test_convert_decimals_to_serializable_list(self):
        """Testa conversão de Decimal em lista."""
        data = [Decimal('10.5'), Decimal('20.5'), 'string', 100]
        result = convert_decimals_to_serializable(data)
        self.assertEqual(result[0], 10.5)
        self.assertEqual(result[1], 20.5)
        self.assertEqual(result[2], 'string')
        self.assertEqual(result[3], 100)
        self.assertIsInstance(result[0], float)
    
    def test_convert_decimals_to_serializable_tuple(self):
        """Testa conversão de Decimal em tupla."""
        data = (Decimal('10.5'), Decimal('20.5'))
        result = convert_decimals_to_serializable(data)
        self.assertEqual(result[0], 10.5)
        self.assertEqual(result[1], 20.5)
        self.assertIsInstance(result, tuple)
    
    def test_convert_decimals_to_serializable_nested(self):
        """Testa conversão de Decimal em estrutura aninhada."""
        data = {
            'ports': [
                {'name': 'PORT 1', 'qty': Decimal('1000.5')},
                {'name': 'PORT 2', 'qty': Decimal('2000.75')}
            ],
            'total': Decimal('3001.25')
        }
        result = convert_decimals_to_serializable(data)
        self.assertEqual(result['ports'][0]['qty'], 1000.5)
        self.assertEqual(result['ports'][1]['qty'], 2000.75)
        self.assertEqual(result['total'], 3001.25)
        self.assertIsInstance(result['total'], float)
    
    def test_convert_decimals_to_serializable_no_decimals(self):
        """Testa que objetos sem Decimal são retornados inalterados."""
        data = {'string': 'test', 'number': 100, 'list': [1, 2, 3]}
        result = convert_decimals_to_serializable(data)
        self.assertEqual(result, data)
    
    @patch('os.getenv')
    def test_validate_required_env_with_value(self, mock_getenv):
        """Testa validação de env quando valor existe."""
        mock_getenv.return_value = 'test_value'
        result = validate_required_env('TEST_KEY')
        self.assertEqual(result, 'test_value')
        mock_getenv.assert_called_once_with('TEST_KEY')
    
    @patch('os.getenv')
    def test_validate_required_env_with_default(self, mock_getenv):
        """Testa validação de env com valor padrão."""
        mock_getenv.return_value = 'default_value'
        result = validate_required_env('TEST_KEY', default='default_value')
        self.assertEqual(result, 'default_value')
    
    @patch('os.getenv')
    def test_validate_required_env_missing_no_default(self, mock_getenv):
        """Testa erro quando env não existe e não há default."""
        mock_getenv.return_value = None
        with self.assertRaises(ValueError) as context:
            validate_required_env('MISSING_KEY')
        self.assertIn('obrigatória não encontrada', str(context.exception))
    
    @patch('os.getenv')
    def test_validate_required_env_missing_with_default(self, mock_getenv):
        """Testa que default é usado quando env não existe."""
        mock_getenv.return_value = None
        result = validate_required_env('MISSING_KEY', default='default')
        self.assertEqual(result, 'default')
