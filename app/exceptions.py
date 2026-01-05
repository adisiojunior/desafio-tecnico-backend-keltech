"""
Custom exceptions for reversibility calculations.
"""
from typing import Optional


class ReversibilityError(Exception):
    """Base exception for reversibility calculations."""
    pass


class ScopeNotApplicableError(ReversibilityError):
    """Exception raised when a scope is not applicable for a counterparty."""
    
    def __init__(self, scope: str, counterparty: str, allowed_scopes: list):
        self.scope = scope
        self.counterparty = counterparty
        self.allowed_scopes = allowed_scopes
        message = (
            f"Scope '{scope}' não é aplicável para counterparty '{counterparty}'. "
            f"Scopes permitidos: {', '.join(allowed_scopes)}"
        )
        super().__init__(message)


class InvalidInputError(ReversibilityError):
    """Exception raised when input validation fails."""
    
    def __init__(self, field: str, reason: str):
        self.field = field
        self.reason = reason
        message = f"Campo '{field}' inválido: {reason}"
        super().__init__(message)


class CalculationError(ReversibilityError):
    """Exception raised when calculation fails."""
    
    def __init__(self, message: str, details: Optional[dict] = None):
        self.details = details or {}
        super().__init__(message)
