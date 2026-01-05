"""
Async tasks for reversibility calculations using Huey.
"""
from huey import crontab
from app.huey import huey
from app.models import ReversibilityCalculation
import logging

logger = logging.getLogger(__name__)


@huey.task()
def process_reversibility_calculation_async(calculation_id: int):
    """
    Async task to process a reversibility calculation.
    
    REGRA DE NEGÓCIO: Processamento assíncrono
    - Usado para cálculos complexos ou quando não é necessário resposta imediata
    - Permite melhor performance em cenários de alta carga
    """
    try:
        # Import here to avoid circular import
        from app.services import ReversibilityService
        
        calculation = ReversibilityCalculation.objects.get(id=calculation_id)
        service = ReversibilityService()
        service._process_calculation(calculation)
        logger.info(f"Calculation {calculation_id} processed successfully")
    except Exception as e:
        logger.error(f"Error processing calculation {calculation_id}: {str(e)}")
        calculation = ReversibilityCalculation.objects.get(id=calculation_id)
        calculation.status = 'error'
        calculation.error_message = str(e)
        calculation.save()
        raise


@huey.task()
def log_calculation_result(calculation_id: int):
    """
    Async task to log calculation results.
    
    REGRA DE NEGÓCIO: Logging assíncrono
    - Registra resultados para auditoria
    - Não bloqueia a resposta da API
    """
    try:
        calculation = ReversibilityCalculation.objects.get(id=calculation_id)
        logger.info(
            f"Calculation {calculation_id} - "
            f"Result: {calculation.result}, "
            f"Rule: {calculation.rule_applied}, "
            f"Status: {calculation.status}"
        )
    except Exception as e:
        logger.error(f"Error logging calculation {calculation_id}: {str(e)}")


@huey.periodic_task(crontab(minute='*/30'))  # Run every 30 minutes
def cleanup_old_calculations():
    """
    Periodic task to cleanup old calculations.
    
    REGRA DE NEGÓCIO: Limpeza periódica
    - Remove cálculos antigos para manter performance
    - Configurável via settings
    """
    from django.utils import timezone
    from datetime import timedelta
    from django.conf import settings
    
    # Keep calculations for 90 days by default
    retention_days = getattr(settings, 'CALCULATION_RETENTION_DAYS', 90)
    cutoff_date = timezone.now() - timedelta(days=retention_days)
    
    deleted_count = ReversibilityCalculation.objects.filter(
        created_at__lt=cutoff_date
    ).delete()[0]
    
    logger.info(f"Cleaned up {deleted_count} old calculations")
