"""
Helper functions for data conversion and validation.
"""
from decimal import Decimal
from typing import Any, Union, Dict, List, Optional


def convert_decimals_to_serializable(obj: Any) -> Any:
    """
    Convert Decimal objects to serializable types (float for JSON).
    
    This function recursively converts Decimal objects in dictionaries,
    lists, and nested structures to float for JSON serialization.
    
    Args:
        obj: Object that may contain Decimal values
        
    Returns:
        Object with Decimal values converted to float
        
    Examples:
        >>> convert_decimals_to_serializable(Decimal('123.45'))
        123.45
        
        >>> convert_decimals_to_serializable({'value': Decimal('100.5')})
        {'value': 100.5}
    """
    if isinstance(obj, Decimal):
        return float(obj)
    elif isinstance(obj, dict):
        return {k: convert_decimals_to_serializable(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [convert_decimals_to_serializable(item) for item in obj]
    elif isinstance(obj, tuple):
        return tuple(convert_decimals_to_serializable(item) for item in obj)
    return obj


def validate_required_env(key: str, default: Optional[str] = None) -> str:
    """
    Validate and retrieve required environment variable.
    
    Args:
        key: Environment variable name
        default: Optional default value (if None, raises error if missing)
        
    Returns:
        Environment variable value
        
    Raises:
        ValueError: If variable is missing and no default provided
    """
    import os
    value = os.getenv(key)
    if value is None:
        if default is not None:
            return default
        raise ValueError(f"Variável de ambiente obrigatória não encontrada: {key}")
    return value
