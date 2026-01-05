"""
Service layer for reversibility calculations.
This service orchestrates the business logic and data persistence.

DECISÃO TÉCNICA: Camada de Serviço
- Separa orquestração (service) de regras de negócio (rules)
- Service conhece Django (ORM, timezone), Rules não conhece
- Facilita testes: Rules pode ser testado sem Django

DECISÃO TÉCNICA: Conversão Decimal → String
- JSONField do Django não serializa Decimal nativamente
- Convertemos para string antes de salvar em calculation_details
- Mantém precisão numérica (evita perda de precisão do float)

DECISÃO TÉCNICA: Transações
- @transaction.atomic garante atomicidade em _process_calculation
- Se erro, rollback automático
- Importante para consistência de dados
"""
from typing import Dict, Any, Optional
from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from app.models import ReversibilityCalculation
from app.rules import ReversibilityRulesEngine
from app.utils.helpers import convert_decimals_to_serializable


class ReversibilityService:
    """
    Service for handling reversibility calculations.
    
    This service:
    - Validates input
    - Applies business rules
    - Persists results
    - Handles async processing when needed
    """
    
    def __init__(self):
        self.rules_engine = ReversibilityRulesEngine()
    
    def calculate_sync(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Calculate reversibility synchronously.
        
        Args:
            input_data: Dictionary with input parameters
        
        Returns:
            Dictionary with calculation results
        """
        # Apply business rules
        result = self.rules_engine.calculate(input_data)
        
        # Convert Decimals to serializable types
        input_data_serializable = convert_decimals_to_serializable(input_data)
        result_serializable = convert_decimals_to_serializable(result)
        
        calculation = ReversibilityCalculation.objects.create(
            input_data=input_data_serializable,
            result=Decimal(str(result['result']['economic_total'])),
            calculation_details={
                'api_response': result_serializable,
                'scope': input_data['scope'],
                'counterparty': input_data['counterparty']
            },
            status='completed',
            rule_applied=input_data['scope'],
            completed_at=timezone.now()
        )
        
        return result
    
    def calculate_async(self, input_data: Dict[str, Any]) -> ReversibilityCalculation:
        """
        Start async calculation.
        
        Args:
            input_data: Dictionary with input parameters
        
        Returns:
            ReversibilityCalculation instance (status: pending)
        """
        # Import here to avoid circular dependency
        from app.tasks import process_reversibility_calculation_async
        
        # DECISÃO TÉCNICA: Converter Decimal para serializável antes de salvar
        input_data_serializable = convert_decimals_to_serializable(input_data)
        
        # Create calculation record
        calculation = ReversibilityCalculation.objects.create(
            input_data=input_data_serializable,
            status='pending',
            rule_applied=input_data['scope']
        )
        
        # Start async processing
        # Huey 2.5.3: usar .s() para agendar task assíncrona
        process_reversibility_calculation_async.s(calculation.id)
        
        return calculation
    
    @transaction.atomic
    def _process_calculation(self, calculation: ReversibilityCalculation) -> ReversibilityCalculation:
        """
        Process calculation synchronously.
        
        REGRA DE NEGÓCIO: Processamento síncrono
        - Aplica regras de negócio
        - Salva resultados
        - Atualiza status
        """
        try:
            calculation.status = 'processing'
            calculation.save()
            
            # Apply business rules
            result = self.rules_engine.calculate(calculation.input_data)
            
            # Convert Decimals to serializable types
            result_serializable = convert_decimals_to_serializable(result)
            
            # Update calculation with results
            calculation.result = Decimal(str(result['result']['economic_total']))
            calculation.calculation_details = {
                'api_response': result_serializable,
                'scope': calculation.input_data['scope'],
                'counterparty': calculation.input_data['counterparty']
            }
            calculation.status = 'completed'
            calculation.completed_at = timezone.now()
            calculation.save()
            
            return calculation
            
        except Exception as e:
            calculation.status = 'error'
            calculation.error_message = str(e)
            calculation.save()
            raise
    
    def get_calculation(self, calculation_id: int) -> ReversibilityCalculation:
        """Retrieve a calculation by ID."""
        try:
            return ReversibilityCalculation.objects.get(id=calculation_id)
        except ReversibilityCalculation.DoesNotExist:
            raise ValueError(f"Calculation {calculation_id} not found")
    
    def list_calculations(self, filters: Optional[Dict[str, Any]] = None, limit: int = 100):
        """List calculations with optional filters."""
        queryset = ReversibilityCalculation.objects.all()
        
        if filters:
            if 'status' in filters:
                queryset = queryset.filter(status=filters['status'])
            # Note: is_reversible field exists but is not used in new implementation
            # Keeping filter for backward compatibility
            if 'is_reversible' in filters:
                queryset = queryset.filter(is_reversible=filters['is_reversible'])
        
        return queryset[:limit]
