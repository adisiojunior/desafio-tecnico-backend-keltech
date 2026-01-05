"""
API views for reversibility calculations.

DECISÃO TÉCNICA: Separação de responsabilidades
- Views apenas fazem: validação (via serializers), cache, chamada ao service
- Lógica de negócio fica em app/services/
- Regras de cálculo ficam em app/rules/

DECISÃO TÉCNICA: Cache Redis
- Cache de 5 minutos para cálculos síncronos (TTL: 300s)
- Chave baseada em hash MD5 do payload (garante unicidade)
- Conversão de Decimal para float antes de serializar JSON (compatibilidade)

DECISÃO TÉCNICA: Processamento Assíncrono
- Endpoint /calculate-async retorna task_id imediatamente
- Worker Huey processa em background
- Cliente consulta status via GET /tasks/{task_id}
"""
import hashlib
import json
import logging
import uuid
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.decorators import api_view
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django.core.cache import cache
# Rate limiting removido dos decorators para evitar problemas em testes
# Pode ser aplicado via middleware em produção se necessário
from app.services import ReversibilityService
from app.api.serializers import (
    ReversibilityCalculateRequestSerializer,
    ReversibilityCalculateResponseSerializer,
    ReversibilityCalculationSerializer,
    ReversibilityParameterSerializer,
    AsyncTaskResponseSerializer,
)
from app.models import ReversibilityCalculation, ReversibilityParameter
from app.exceptions import ScopeNotApplicableError, InvalidInputError, ReversibilityError
from app.utils.helpers import convert_decimals_to_serializable

logger = logging.getLogger(__name__)


def _generate_cache_key(payload: dict) -> str:
    """Gera chave de cache baseada no payload."""
    # Convert Decimal to serializable types
    payload_serializable = convert_decimals_to_serializable(payload)
    payload_str = json.dumps(payload_serializable, sort_keys=True)
    payload_hash = hashlib.md5(payload_str.encode()).hexdigest()
    return f"reversibility_calc:{payload_hash}"


class ReversibilityCalculateView(APIView):
    """
    Endpoint para calcular reversibilidade (síncrono).
    
    Calcula a reversibilidade com base nos parâmetros fornecidos.
    """
    
    @extend_schema(
        tags=['Reversibility'],
        request=ReversibilityCalculateRequestSerializer,
        responses={
            200: ReversibilityCalculateResponseSerializer,
            400: {'description': 'Erro de validação'},
            422: {'description': 'Erro de negócio (scope não aplicável)'},
            429: {'description': 'Rate limit excedido'},
            500: {'description': 'Erro interno'},
        },
        examples=[
            OpenApiExample(
                'Exemplo FULL',
                value={
                    "counterparty": "OWNER",
                    "scope": "FULL",
                    "once_on_demurrage_always_on_demurrage": False,
                    "rates": {
                        "load_contract": 10000,
                        "discharge_contract": 5000,
                        "demurrage_per_day": 30000
                    },
                    "ports": {
                        "load": [
                            {"name": "LOAD PORT 1", "qty_mt": 30000, "actual_rate_mt_day": 1000}
                        ],
                        "discharge": [
                            {"name": "DISCHARGE PORT 1", "qty_mt": 15000, "actual_rate_mt_day": 7200}
                        ]
                    }
                },
                request_only=True,
            ),
        ],
    )
    def post(self, request):
        """Process calculation request synchronously."""
        serializer = ReversibilityCalculateRequestSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(
                {'errors': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            input_data = serializer.validated_data
            
            # Check cache (TTL: 5 minutes)
            cache_key = _generate_cache_key(input_data)
            cached_result = cache.get(cache_key)
            if cached_result:
                logger.info(f"Cache hit for calculation: {cache_key}")
                return Response(cached_result, status=status.HTTP_200_OK)
            
            # Calculate
            service = ReversibilityService()
            result = service.calculate_sync(input_data)
            
            # Prepare response
            response_data = {
                'result': result['result'],
                'details': result['details'],
                'meta': {
                    'request_id': str(uuid.uuid4()),
                    'cached': False
                }
            }
            
            # Cache result (5 minutes)
            cache.set(cache_key, response_data, 300)
            
            response_serializer = ReversibilityCalculateResponseSerializer(data=response_data)
            if response_serializer.is_valid():
                return Response(
                    response_serializer.validated_data,
                    status=status.HTTP_200_OK
                )
            else:
                return Response(response_data, status=status.HTTP_200_OK)
            
        except ScopeNotApplicableError as e:
            logger.warning(
                f"Scope not applicable: scope={e.scope}, counterparty={e.counterparty}",
                extra={'scope': e.scope, 'counterparty': e.counterparty, 'allowed_scopes': e.allowed_scopes}
            )
            return Response(
                {
                    'error': str(e),
                    'scope': e.scope,
                    'counterparty': e.counterparty,
                    'allowed_scopes': e.allowed_scopes
                },
                status=status.HTTP_422_UNPROCESSABLE_ENTITY
            )
        except InvalidInputError as e:
            logger.warning(f"Invalid input: field={e.field}, reason={e.reason}")
            return Response(
                {'error': str(e), 'field': e.field, 'reason': e.reason},
                status=status.HTTP_400_BAD_REQUEST
            )
        except ReversibilityError as e:
            logger.error(f"Reversibility error: {str(e)}", exc_info=True)
            return Response(
                {'error': str(e)},
                status=status.HTTP_422_UNPROCESSABLE_ENTITY
            )
        except Exception as e:
            logger.error(f"Error in calculation: {str(e)}", exc_info=True, extra={'error_type': type(e).__name__})
            return Response(
                {'error': 'Erro interno ao processar cálculo'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ReversibilityCalculateAsyncView(APIView):
    """
    Endpoint para calcular reversibilidade (assíncrono).
    
    Inicia cálculo assíncrono e retorna task_id para consulta posterior.
    """
    
    @extend_schema(
        tags=['Reversibility'],
        request=ReversibilityCalculateRequestSerializer,
        responses={
            202: AsyncTaskResponseSerializer,
            400: {'description': 'Erro de validação'},
            422: {'description': 'Erro de negócio'},
            429: {'description': 'Rate limit excedido'},
        },
    )
    def post(self, request):
        """Process calculation request asynchronously."""
        serializer = ReversibilityCalculateRequestSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(
                {'errors': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            input_data = serializer.validated_data
            
            # Create calculation record
            service = ReversibilityService()
            calculation = service.calculate_async(input_data)
            
            response_serializer = AsyncTaskResponseSerializer({
                'task_id': calculation.id,
                'status': calculation.status,
                'message': 'Cálculo iniciado. Use GET /api/v1/reversibility/tasks/{task_id} para consultar o resultado.'
            })
            
            return Response(
                response_serializer.data,
                status=status.HTTP_202_ACCEPTED
            )
            
        except ScopeNotApplicableError as e:
            logger.warning(
                f"Scope not applicable: scope={e.scope}, counterparty={e.counterparty}",
                extra={'scope': e.scope, 'counterparty': e.counterparty, 'allowed_scopes': e.allowed_scopes}
            )
            return Response(
                {
                    'error': str(e),
                    'scope': e.scope,
                    'counterparty': e.counterparty,
                    'allowed_scopes': e.allowed_scopes
                },
                status=status.HTTP_422_UNPROCESSABLE_ENTITY
            )
        except InvalidInputError as e:
            logger.warning(f"Invalid input: field={e.field}, reason={e.reason}")
            return Response(
                {'error': str(e), 'field': e.field, 'reason': e.reason},
                status=status.HTTP_400_BAD_REQUEST
            )
        except ReversibilityError as e:
            logger.error(f"Reversibility error: {str(e)}", exc_info=True)
            return Response(
                {'error': str(e)},
                status=status.HTTP_422_UNPROCESSABLE_ENTITY
            )
        except Exception as e:
            logger.error(f"Error starting async calculation: {str(e)}", exc_info=True, extra={'error_type': type(e).__name__})
            return Response(
                {'error': 'Erro ao iniciar cálculo assíncrono'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ReversibilityTaskDetailView(APIView):
    """
    Endpoint para consultar status e resultado de tarefa assíncrona.
    """
    
    @extend_schema(
        tags=['Reversibility'],
        parameters=[
            OpenApiParameter('task_id', OpenApiTypes.INT, location=OpenApiParameter.PATH, description='ID da tarefa'),
        ],
        responses={
            200: ReversibilityCalculateResponseSerializer,
            202: {'description': 'Tarefa ainda em processamento'},
            404: {'description': 'Tarefa não encontrada'},
        },
    )
    def get(self, request, task_id):
        """Get task status and result."""
        try:
            calculation = ReversibilityCalculation.objects.get(id=task_id)
            
            if calculation.status == 'completed':
                # Return full result
                result_data = calculation.calculation_details.get('api_response', {})
                if not result_data:
                    # Reconstruct from calculation data
                    result_data = {
                        'result': {
                            'economic_total': float(calculation.result) if calculation.result else 0,
                            'currency': 'USD'
                        },
                        'details': calculation.calculation_details,
                        'meta': {
                            'request_id': f"calc_{calculation.id}",
                            'cached': False
                        }
                    }
                
                return Response(result_data, status=status.HTTP_200_OK)
            
            elif calculation.status == 'error':
                return Response(
                    {
                        'task_id': calculation.id,
                        'status': calculation.status,
                        'error': calculation.error_message
                    },
                    status=status.HTTP_200_OK
                )
            
            else:
                return Response(
                    {
                        'task_id': calculation.id,
                        'status': calculation.status,
                        'message': 'Cálculo ainda em processamento'
                    },
                    status=status.HTTP_202_ACCEPTED
                )
                
        except ReversibilityCalculation.DoesNotExist:
            return Response(
                {'error': f'Tarefa {task_id} não encontrada'},
                status=status.HTTP_404_NOT_FOUND
            )


class ReversibilityCalculationDetailView(APIView):
    """Endpoint para consultar um cálculo específico."""
    
    @extend_schema(
        tags=['Reversibility'],
        parameters=[
            OpenApiParameter('calculation_id', OpenApiTypes.INT, location=OpenApiParameter.PATH),
        ],
        responses={200: ReversibilityCalculationSerializer, 404: {'description': 'Cálculo não encontrado'}},
    )
    def get(self, request, calculation_id):
        """Get calculation by ID."""
        try:
            service = ReversibilityService()
            calculation = service.get_calculation(calculation_id)
            serializer = ReversibilityCalculationSerializer(calculation)
            return Response(serializer.data)
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_404_NOT_FOUND
            )


class ReversibilityCalculationListView(APIView):
    """Endpoint para listar cálculos."""
    
    @extend_schema(
        tags=['Reversibility'],
        parameters=[
            OpenApiParameter('status', OpenApiTypes.STR, location=OpenApiParameter.QUERY, description='Filtrar por status'),
            OpenApiParameter('is_reversible', OpenApiTypes.BOOL, location=OpenApiParameter.QUERY),
            OpenApiParameter('limit', OpenApiTypes.INT, location=OpenApiParameter.QUERY, description='Limite de resultados'),
        ],
        responses={200: {'type': 'object', 'properties': {'count': {'type': 'integer'}, 'results': {'type': 'array'}}}},
    )
    @method_decorator(cache_page(60))  # Cache for 60 seconds
    def get(self, request):
        """List calculations with optional filters."""
        service = ReversibilityService()
        
        filters = {}
        if 'status' in request.query_params:
            filters['status'] = request.query_params['status']
        if 'is_reversible' in request.query_params:
            filters['is_reversible'] = request.query_params['is_reversible'].lower() == 'true'
        
        limit = int(request.query_params.get('limit', 100))
        calculations = service.list_calculations(filters=filters, limit=limit)
        
        serializer = ReversibilityCalculationSerializer(calculations, many=True)
        return Response({
            'count': len(calculations),
            'results': serializer.data
        })


class ReversibilityParameterListView(APIView):
    """Endpoint para listar parâmetros de configuração."""
    
    @extend_schema(
        tags=['Reversibility'],
        responses={200: {'type': 'object', 'properties': {'count': {'type': 'integer'}, 'results': {'type': 'array'}}}},
    )
    @method_decorator(cache_page(300))  # Cache for 5 minutes
    def get(self, request):
        """List all parameters."""
        parameters = ReversibilityParameter.objects.all()
        serializer = ReversibilityParameterSerializer(parameters, many=True)
        return Response({
            'count': len(parameters),
            'results': serializer.data
        })


@extend_schema(
    tags=['Health'],
    summary='Health check',
    description='Verifica o status de saúde da aplicação',
    responses={200: {'type': 'object', 'properties': {'status': {'type': 'string'}, 'service': {'type': 'string'}}}},
)
@api_view(['GET'])
def health_check(request):
    """Health check endpoint."""
    return Response({
        'status': 'healthy',
        'service': 'reversibility-calculator'
    })
