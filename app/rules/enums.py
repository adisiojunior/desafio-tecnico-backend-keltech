"""
Enums para regras de negócio da calculadora de reversibilidade.
"""
from enum import Enum


class ReversibilityScope(str, Enum):
    """
    Escopo de reversibilidade.
    
    REGRA DE NEGÓCIO: Define como os portos são agrupados para cálculo.
    """
    FULL = "FULL"  # Todos os portos são reversíveis juntos
    NON_REVERSIBLE = "NON_REVERSIBLE"  # Cada porto calcula independente
    LOAD_ONLY = "LOAD_ONLY"  # Apenas portos de carga são reversíveis
    DISCHARGE_ONLY = "DISCHARGE_ONLY"  # Apenas portos de descarga são reversíveis


class Counterparty(str, Enum):
    """
    Contraparte da operação.
    
    REGRA DE NEGÓCIO: Define quais scopes são aplicáveis.
    - OWNER: Todos os scopes permitidos
    - SHIPPER: Apenas LOAD_ONLY e NON_REVERSIBLE
    - RECEIVER: Apenas DISCHARGE_ONLY e NON_REVERSIBLE
    """
    OWNER = "OWNER"
    SHIPPER = "SHIPPER"
    RECEIVER = "RECEIVER"


class ScopeApplicability:
    """
    REGRA DE NEGÓCIO: Aplicabilidade de scopes por counterparty.
    
    Define quais scopes podem ser usados por cada counterparty.
    """
    
    APPLICABLE = "APPLICABLE"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    
    @staticmethod
    def check_applicability(counterparty: Counterparty, scope: ReversibilityScope) -> str:
        """
        Verifica se um scope é aplicável para um counterparty.
        
        REGRA DE NEGÓCIO:
        - OWNER: Todos os scopes são aplicáveis
        - SHIPPER: Apenas LOAD_ONLY e NON_REVERSIBLE
        - RECEIVER: Apenas DISCHARGE_ONLY e NON_REVERSIBLE
        """
        if counterparty == Counterparty.OWNER:
            return ScopeApplicability.APPLICABLE
        
        if counterparty == Counterparty.SHIPPER:
            if scope in [ReversibilityScope.LOAD_ONLY, ReversibilityScope.NON_REVERSIBLE]:
                return ScopeApplicability.APPLICABLE
            return ScopeApplicability.NOT_APPLICABLE
        
        if counterparty == Counterparty.RECEIVER:
            if scope in [ReversibilityScope.DISCHARGE_ONLY, ReversibilityScope.NON_REVERSIBLE]:
                return ScopeApplicability.APPLICABLE
            return ScopeApplicability.NOT_APPLICABLE
        
        return ScopeApplicability.NOT_APPLICABLE
