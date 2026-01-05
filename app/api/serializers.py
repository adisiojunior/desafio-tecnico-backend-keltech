"""
Serializers for API endpoints.
"""
from rest_framework import serializers
from decimal import Decimal
from app.models import ReversibilityCalculation, ReversibilityParameter
from app.rules.enums import ReversibilityScope, Counterparty


class PortSerializer(serializers.Serializer):
    """Serializer para dados de um porto."""
    name = serializers.CharField(max_length=255, help_text="Nome do porto")
    qty_mt = serializers.DecimalField(
        max_digits=20,
        decimal_places=10,
        help_text="Quantidade em MT"
    )
    actual_rate_mt_day = serializers.DecimalField(
        max_digits=20,
        decimal_places=10,
        help_text="Taxa real em MT/dia"
    )
    
    def validate_qty_mt(self, value):
        if value < 0:
            raise serializers.ValidationError("qty_mt deve ser >= 0")
        return value
    
    def validate_actual_rate_mt_day(self, value):
        if value <= 0:
            raise serializers.ValidationError("actual_rate_mt_day deve ser > 0")
        return value


class RatesSerializer(serializers.Serializer):
    """Serializer para taxas."""
    load_contract = serializers.DecimalField(
        max_digits=20,
        decimal_places=10,
        help_text="Taxa de carga contratual (MT/day)"
    )
    discharge_contract = serializers.DecimalField(
        max_digits=20,
        decimal_places=10,
        help_text="Taxa de descarga contratual (MT/day)"
    )
    demurrage_per_day = serializers.DecimalField(
        max_digits=20,
        decimal_places=10,
        help_text="Taxa de demurrage por dia"
    )
    
    def validate_load_contract(self, value):
        if value <= 0:
            raise serializers.ValidationError("load_contract deve ser > 0")
        return value
    
    def validate_discharge_contract(self, value):
        if value <= 0:
            raise serializers.ValidationError("discharge_contract deve ser > 0")
        return value
    
    def validate_demurrage_per_day(self, value):
        if value <= 0:
            raise serializers.ValidationError("demurrage_per_day deve ser > 0")
        return value


class ReversibilityCalculateRequestSerializer(serializers.Serializer):
    """
    Serializer para requisição de cálculo.
    
    Baseado nas regras de negócio extraídas da planilha Excel.
    """
    counterparty = serializers.ChoiceField(
        choices=[(c.value, c.value) for c in Counterparty],
        help_text="Contraparte: OWNER, SHIPPER ou RECEIVER"
    )
    scope = serializers.ChoiceField(
        choices=[(s.value, s.value) for s in ReversibilityScope],
        help_text="Escopo: FULL, NON_REVERSIBLE, LOAD_ONLY ou DISCHARGE_ONLY"
    )
    once_on_demurrage_always_on_demurrage = serializers.BooleanField(
        default=False,
        help_text="Se true, sempre usa demurrage rate no FULL (regra especial do Excel)"
    )
    rates = RatesSerializer(help_text="Taxas contratuais e demurrage")
    ports = serializers.DictField(
        child=serializers.ListField(child=PortSerializer()),
        help_text="Portos de carga e descarga"
    )
    
    def validate_ports(self, value):
        """Valida que há pelo menos um porto."""
        load_ports = value.get('load', [])
        discharge_ports = value.get('discharge', [])
        
        if not load_ports and not discharge_ports:
            raise serializers.ValidationError("Pelo menos um porto (load ou discharge) é necessário")
        
        return value


class CalculationResultSerializer(serializers.Serializer):
    """Serializer para resultado do cálculo."""
    economic_total = serializers.DecimalField(
        max_digits=20,
        decimal_places=10,
        help_text="Total econômico calculado"
    )
    currency = serializers.CharField(default='USD', help_text="Moeda")


class PortResultSerializer(serializers.Serializer):
    """Serializer para resultado por porto."""
    port_name = serializers.CharField()
    type = serializers.CharField()
    allowed_days = serializers.DecimalField(max_digits=20, decimal_places=10, allow_null=True)
    used_days = serializers.DecimalField(max_digits=20, decimal_places=10, allow_null=True)
    result_days = serializers.DecimalField(max_digits=20, decimal_places=10, allow_null=True)
    economic = serializers.DecimalField(max_digits=20, decimal_places=10, allow_null=True)


class CalculationDetailsSerializer(serializers.Serializer):
    """Serializer para detalhes do cálculo."""
    by_port = serializers.ListField(child=PortResultSerializer())
    by_group = serializers.DictField(required=False, allow_null=True)
    scope = serializers.CharField()
    rules = serializers.DictField(required=False, allow_null=True)


class ReversibilityCalculateResponseSerializer(serializers.Serializer):
    """
    Serializer para resposta do cálculo.
    
    Formato baseado nas regras de negócio.
    """
    result = CalculationResultSerializer()
    details = CalculationDetailsSerializer()
    meta = serializers.DictField(required=False, help_text="Metadados (request_id, etc)")


class ReversibilityCalculationSerializer(serializers.ModelSerializer):
    """Serializer for ReversibilityCalculation model."""
    
    class Meta:
        model = ReversibilityCalculation
        fields = [
            'id',
            'input_data',
            'result',
            'is_reversible',
            'rule_applied',
            'formula_used',
            'calculation_details',
            'status',
            'error_message',
            'created_at',
            'updated_at',
            'completed_at',
        ]
        read_only_fields = [
            'id',
            'result',
            'is_reversible',
            'rule_applied',
            'formula_used',
            'calculation_details',
            'status',
            'error_message',
            'created_at',
            'updated_at',
            'completed_at',
        ]


class ReversibilityParameterSerializer(serializers.ModelSerializer):
    """Serializer for ReversibilityParameter model."""
    
    class Meta:
        model = ReversibilityParameter
        fields = [
            'id',
            'name',
            'value',
            'description',
            'category',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class AsyncTaskResponseSerializer(serializers.Serializer):
    """Serializer para resposta de tarefa assíncrona."""
    task_id = serializers.IntegerField(help_text="ID da tarefa/cálculo")
    status = serializers.CharField(help_text="Status: pending, processing, completed, error")
    message = serializers.CharField(help_text="Mensagem informativa")
