"""
Business rules engine for reversibility calculations.
This module contains all the business logic extracted from the Excel spreadsheet.

TODAS AS REGRAS DE NEGÓCIO ESTÃO DOCUMENTADAS AQUI E EM REGRAS_DE_NEGOCIO.md

DECISÃO TÉCNICA: Rules Engine Puro
- Esta classe NÃO depende de Django (sem imports de django.*)
- Pode ser testada isoladamente, sem banco de dados
- Facilita migração futura para outro framework se necessário
- Usa apenas tipos Python nativos (Decimal, Dict, List)

DECISÃO TÉCNICA: Uso de Decimal
- Decimal ao invés de float para cálculos financeiros
- Evita erros de arredondamento (ex: 0.1 + 0.2 = 0.30000000000000004)
- Precisão necessária para cálculos de demurrage/despatch

DECISÃO TÉCNICA: Classes PortData e PortCalculationResult
- Value Objects para encapsular dados relacionados
- Melhora legibilidade e manutenibilidade
- Facilita extensão futura (ex: adicionar validações)
"""
from decimal import Decimal
from typing import Dict, Any, List
from app.rules.enums import ReversibilityScope, Counterparty, ScopeApplicability
from app.exceptions import ScopeNotApplicableError, InvalidInputError


class PortData:
    """Dados de um porto."""
    def __init__(self, name: str, qty_mt: Decimal, actual_rate_mt_day: Decimal):
        self.name = name
        self.qty_mt = qty_mt
        self.actual_rate_mt_day = actual_rate_mt_day


class PortCalculationResult:
    """Resultado do cálculo por porto."""
    def __init__(self, port_name: str, allowed_days: Decimal, used_days: Decimal, 
                 result_days: Decimal, economic: Decimal):
        self.port_name = port_name
        self.allowed_days = allowed_days
        self.used_days = used_days
        self.result_days = result_days
        self.economic = economic


class ReversibilityRulesEngine:
    """
    Engine que aplica regras de negócio para cálculos de reversibilidade.
    
    REGRA DE NEGÓCIO: Todas as fórmulas e condições estão implementadas aqui.
    """
    
    def __init__(self):
        """Initialize the rules engine."""
        pass
    
    def calculate(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main calculation method that applies business rules.
        
        REGRA DE NEGÓCIO: Ordem de processamento:
        1. Validação de entrada
        2. Verificação de aplicabilidade (counterparty + scope)
        3. Cálculo por porto
        4. Aplicação de regras por scope
        5. Cálculo do resultado final
        """
        # Validate input
        self._validate_input(input_data)
        
        # Extract data
        counterparty = Counterparty(input_data['counterparty'])
        scope = ReversibilityScope(input_data['scope'])
        once_on_demurrage = input_data.get('once_on_demurrage_always_on_demurrage', False)
        
        rates = input_data['rates']
        load_rate_contract = Decimal(str(rates['load_contract']))
        discharge_rate_contract = Decimal(str(rates['discharge_contract']))
        demurrage_rate_per_day = Decimal(str(rates['demurrage_per_day']))
        despatch_rate_per_day = demurrage_rate_per_day / Decimal('2')  # REGRA: Despatch = Demurrage/2
        
        ports_data = input_data['ports']
        load_ports = [
            PortData(p['name'], Decimal(str(p['qty_mt'])), Decimal(str(p['actual_rate_mt_day'])))
            for p in ports_data.get('load', [])
        ]
        discharge_ports = [
            PortData(p['name'], Decimal(str(p['qty_mt'])), Decimal(str(p['actual_rate_mt_day'])))
            for p in ports_data.get('discharge', [])
        ]
        
        # REGRA DE NEGÓCIO: Verificar aplicabilidade
        applicability = ScopeApplicability.check_applicability(counterparty, scope)
        if applicability == ScopeApplicability.NOT_APPLICABLE:
            allowed_scopes = self._get_allowed_scopes(counterparty)
            raise ScopeNotApplicableError(
                scope=scope.value,
                counterparty=counterparty.value,
                allowed_scopes=allowed_scopes
            )
        
        # Calculate by scope
        result = self._calculate_by_scope(
            scope=scope,
            load_ports=load_ports,
            discharge_ports=discharge_ports,
            load_rate_contract=load_rate_contract,
            discharge_rate_contract=discharge_rate_contract,
            demurrage_rate=demurrage_rate_per_day,
            despatch_rate=despatch_rate_per_day,
            once_on_demurrage=once_on_demurrage
        )
        
        return result
    
    def _validate_input(self, input_data: Dict[str, Any]) -> None:
        """
        REGRA DE NEGÓCIO: Validação de entrada.
        - Campos obrigatórios devem estar presentes
        - Rates devem ser > 0 (evitar divisão por zero)
        - qty >= 0
        - Pelo menos 1 porto no conjunto correspondente ao scope
        """
        required_fields = ['counterparty', 'scope', 'rates', 'ports']
        for field in required_fields:
            if field not in input_data:
                raise InvalidInputError(field=field, reason="Campo obrigatório ausente")
        
        # Validar rates
        rates = input_data['rates']
        if Decimal(str(rates['load_contract'])) <= 0:
            raise InvalidInputError(field='load_contract', reason="deve ser > 0")
        if Decimal(str(rates['discharge_contract'])) <= 0:
            raise InvalidInputError(field='discharge_contract', reason="deve ser > 0")
        if Decimal(str(rates['demurrage_per_day'])) <= 0:
            raise InvalidInputError(field='demurrage_per_day', reason="deve ser > 0")
        
        # Validar ports
        ports = input_data['ports']
        load_ports = ports.get('load', [])
        discharge_ports = ports.get('discharge', [])
        
        scope = ReversibilityScope(input_data['scope'])
        
        if scope in [ReversibilityScope.FULL, ReversibilityScope.LOAD_ONLY, ReversibilityScope.NON_REVERSIBLE]:
            if not load_ports:
                raise InvalidInputError(field='ports.load', reason="Pelo menos um porto de carga é necessário para este scope")
        
        if scope in [ReversibilityScope.FULL, ReversibilityScope.DISCHARGE_ONLY, ReversibilityScope.NON_REVERSIBLE]:
            if not discharge_ports:
                raise InvalidInputError(field='ports.discharge', reason="Pelo menos um porto de descarga é necessário para este scope")
        
        # Validar qty e rates dos portos
        for p in load_ports:
            if Decimal(str(p['qty_mt'])) < 0:
                raise InvalidInputError(field=f"ports.load[{p['name']}].qty_mt", reason="deve ser >= 0")
            if Decimal(str(p['actual_rate_mt_day'])) <= 0:
                raise InvalidInputError(field=f"ports.load[{p['name']}].actual_rate_mt_day", reason="deve ser > 0")
        
        for p in discharge_ports:
            if Decimal(str(p['qty_mt'])) < 0:
                raise InvalidInputError(field=f"ports.discharge[{p['name']}].qty_mt", reason="deve ser >= 0")
            if Decimal(str(p['actual_rate_mt_day'])) <= 0:
                raise InvalidInputError(field=f"ports.discharge[{p['name']}].actual_rate_mt_day", reason="deve ser > 0")
    
    def _get_allowed_scopes(self, counterparty: Counterparty) -> List[str]:
        """Retorna lista de scopes permitidos para um counterparty."""
        if counterparty == Counterparty.OWNER:
            return [s.value for s in ReversibilityScope]
        elif counterparty == Counterparty.SHIPPER:
            return [ReversibilityScope.LOAD_ONLY.value, ReversibilityScope.NON_REVERSIBLE.value]
        else:  # RECEIVER
            return [ReversibilityScope.DISCHARGE_ONLY.value, ReversibilityScope.NON_REVERSIBLE.value]
    
    def _calculate_port(self, port: PortData, contract_rate: Decimal) -> PortCalculationResult:
        """
        REGRA DE NEGÓCIO: Cálculo por porto.
        
        allowed = qty / contract_rate
        used = qty / actual_rate
        result = allowed - used
        """
        allowed_days = port.qty_mt / contract_rate
        used_days = port.qty_mt / port.actual_rate_mt_day
        result_days = allowed_days - used_days
        
        return PortCalculationResult(
            port_name=port.name,
            allowed_days=allowed_days,
            used_days=used_days,
            result_days=result_days,
            economic=Decimal('0')  # Será calculado depois conforme scope
        )
    
    def _calculate_rate_per_signal(self, result_days: Decimal, demurrage_rate: Decimal, 
                                     despatch_rate: Decimal) -> Decimal:
        """
        REGRA DE NEGÓCIO: Rate por sinal.
        
        Se result < 0 => economic = result * DemurrageRatePerDay
        Senão => economic = result * DespatchRatePerDay
        """
        if result_days < 0:
            return result_days * demurrage_rate
        else:
            return result_days * despatch_rate
    
    def _calculate_by_scope(self, scope: ReversibilityScope, load_ports: List[PortData],
                            discharge_ports: List[PortData], load_rate_contract: Decimal,
                            discharge_rate_contract: Decimal, demurrage_rate: Decimal,
                            despatch_rate: Decimal, once_on_demurrage: bool) -> Dict[str, Any]:
        """
        REGRA DE NEGÓCIO: Aplica cálculo conforme scope.
        """
        if scope == ReversibilityScope.NON_REVERSIBLE:
            return self._calculate_non_reversible(
                load_ports, discharge_ports, load_rate_contract, discharge_rate_contract,
                demurrage_rate, despatch_rate
            )
        elif scope == ReversibilityScope.LOAD_ONLY:
            return self._calculate_load_only(
                load_ports, discharge_ports, load_rate_contract, discharge_rate_contract,
                demurrage_rate, despatch_rate
            )
        elif scope == ReversibilityScope.DISCHARGE_ONLY:
            return self._calculate_discharge_only(
                load_ports, discharge_ports, load_rate_contract, discharge_rate_contract,
                demurrage_rate, despatch_rate
            )
        else:  # FULL
            return self._calculate_full(
                load_ports, discharge_ports, load_rate_contract, discharge_rate_contract,
                demurrage_rate, despatch_rate, once_on_demurrage
            )
    
    def _calculate_non_reversible(self, load_ports: List[PortData], discharge_ports: List[PortData],
                                   load_rate_contract: Decimal, discharge_rate_contract: Decimal,
                                   demurrage_rate: Decimal, despatch_rate: Decimal) -> Dict[str, Any]:
        """
        REGRA DE NEGÓCIO: NON_REVERSIBLE
        
        Cada porto calcula independente:
        - Calcula allowed, used, result para cada porto
        - Aplica rate por sinal em cada porto
        - total = sum(economic_port)
        """
        by_port = []
        total_economic = Decimal('0')
        
        # Load ports
        for port in load_ports:
            calc = self._calculate_port(port, load_rate_contract)
            calc.economic = self._calculate_rate_per_signal(calc.result_days, demurrage_rate, despatch_rate)
            by_port.append({
                'port_name': calc.port_name,
                'type': 'load',
                'allowed_days': float(calc.allowed_days),
                'used_days': float(calc.used_days),
                'result_days': float(calc.result_days),
                'economic': float(calc.economic)
            })
            total_economic += calc.economic
        
        # Discharge ports
        for port in discharge_ports:
            calc = self._calculate_port(port, discharge_rate_contract)
            calc.economic = self._calculate_rate_per_signal(calc.result_days, demurrage_rate, despatch_rate)
            by_port.append({
                'port_name': calc.port_name,
                'type': 'discharge',
                'allowed_days': float(calc.allowed_days),
                'used_days': float(calc.used_days),
                'result_days': float(calc.result_days),
                'economic': float(calc.economic)
            })
            total_economic += calc.economic
        
        return {
            'result': {
                'economic_total': float(total_economic),
                'currency': 'USD'
            },
            'details': {
                'by_port': by_port,
                'scope': 'NON_REVERSIBLE'
            }
        }
    
    def _calculate_load_only(self, load_ports: List[PortData], discharge_ports: List[PortData],
                              load_rate_contract: Decimal, discharge_rate_contract: Decimal,
                              demurrage_rate: Decimal, despatch_rate: Decimal) -> Dict[str, Any]:
        """
        REGRA DE NEGÓCIO: LOAD_ONLY
        
        LOAD group reversible:
          result_load = sum(allowed_load) - sum(used_load)
          economic_load = result_load * (DemurrageRate if result_load<0 else DespatchRate)
        DISCHARGE ports NOT reversible:
          economic_discharge = sum(result_discharge_port * ratePorSinal)
        total = economic_load + economic_discharge
        """
        by_port = []
        
        # LOAD: calcular soma e aplicar rate
        total_allowed_load = Decimal('0')
        total_used_load = Decimal('0')
        load_calcs = []
        
        for port in load_ports:
            calc = self._calculate_port(port, load_rate_contract)
            load_calcs.append(calc)
            total_allowed_load += calc.allowed_days
            total_used_load += calc.used_days
            by_port.append({
                'port_name': calc.port_name,
                'type': 'load',
                'allowed_days': float(calc.allowed_days),
                'used_days': float(calc.used_days),
                'result_days': float(calc.result_days),
                'economic': None  # Será calculado no grupo
            })
        
        result_load = total_allowed_load - total_used_load
        economic_load = self._calculate_rate_per_signal(result_load, demurrage_rate, despatch_rate)
        
        # DISCHARGE: calcular por porto (não reversível)
        economic_discharge = Decimal('0')
        for port in discharge_ports:
            calc = self._calculate_port(port, discharge_rate_contract)
            calc.economic = self._calculate_rate_per_signal(calc.result_days, demurrage_rate, despatch_rate)
            economic_discharge += calc.economic
            by_port.append({
                'port_name': calc.port_name,
                'type': 'discharge',
                'allowed_days': float(calc.allowed_days),
                'used_days': float(calc.used_days),
                'result_days': float(calc.result_days),
                'economic': float(calc.economic)
            })
        
        total_economic = economic_load + economic_discharge
        
        return {
            'result': {
                'economic_total': float(total_economic),
                'currency': 'USD'
            },
            'details': {
                'by_port': by_port,
                'by_group': {
                    'load': {
                        'total_allowed_days': float(total_allowed_load),
                        'total_used_days': float(total_used_load),
                        'result_days': float(result_load),
                        'economic': float(economic_load)
                    },
                    'discharge': {
                        'economic': float(economic_discharge)
                    }
                },
                'scope': 'LOAD_ONLY'
            }
        }
    
    def _calculate_discharge_only(self, load_ports: List[PortData], discharge_ports: List[PortData],
                                   load_rate_contract: Decimal, discharge_rate_contract: Decimal,
                                   demurrage_rate: Decimal, despatch_rate: Decimal) -> Dict[str, Any]:
        """
        REGRA DE NEGÓCIO: DISCHARGE_ONLY
        
        LOAD ports NOT reversible:
          economic_load = sum(result_load_port * ratePorSinal)
        DISCHARGE group reversible:
          result_dis = sum(allowed_dis) - sum(used_dis)
          economic_dis = result_dis * (DemurrageRate if result_dis<0 else DespatchRate)
        total = economic_load + economic_dis
        """
        by_port = []
        
        # LOAD: calcular por porto (não reversível)
        economic_load = Decimal('0')
        for port in load_ports:
            calc = self._calculate_port(port, load_rate_contract)
            calc.economic = self._calculate_rate_per_signal(calc.result_days, demurrage_rate, despatch_rate)
            economic_load += calc.economic
            by_port.append({
                'port_name': calc.port_name,
                'type': 'load',
                'allowed_days': float(calc.allowed_days),
                'used_days': float(calc.used_days),
                'result_days': float(calc.result_days),
                'economic': float(calc.economic)
            })
        
        # DISCHARGE: calcular soma e aplicar rate
        total_allowed_discharge = Decimal('0')
        total_used_discharge = Decimal('0')
        
        for port in discharge_ports:
            calc = self._calculate_port(port, discharge_rate_contract)
            total_allowed_discharge += calc.allowed_days
            total_used_discharge += calc.used_days
            by_port.append({
                'port_name': calc.port_name,
                'type': 'discharge',
                'allowed_days': float(calc.allowed_days),
                'used_days': float(calc.used_days),
                'result_days': float(calc.result_days),
                'economic': None  # Será calculado no grupo
            })
        
        result_discharge = total_allowed_discharge - total_used_discharge
        economic_discharge = self._calculate_rate_per_signal(result_discharge, demurrage_rate, despatch_rate)
        
        total_economic = economic_load + economic_discharge
        
        return {
            'result': {
                'economic_total': float(total_economic),
                'currency': 'USD'
            },
            'details': {
                'by_port': by_port,
                'by_group': {
                    'load': {
                        'economic': float(economic_load)
                    },
                    'discharge': {
                        'total_allowed_days': float(total_allowed_discharge),
                        'total_used_days': float(total_used_discharge),
                        'result_days': float(result_discharge),
                        'economic': float(economic_discharge)
                    }
                },
                'scope': 'DISCHARGE_ONLY'
            }
        }
    
    def _calculate_full(self, load_ports: List[PortData], discharge_ports: List[PortData],
                        load_rate_contract: Decimal, discharge_rate_contract: Decimal,
                        demurrage_rate: Decimal, despatch_rate: Decimal,
                        once_on_demurrage: bool) -> Dict[str, Any]:
        """
        REGRA DE NEGÓCIO: FULL
        
        result_total = sum(allowed_all) - sum(used_all)
        
        IMPORTANTE: Fidelidade ao excel (regra contraintuitiva):
        - Quando OnceOnDemurrageAlwaysOnDemurrage == false ("NAO"):
          economic_total = result_total * DespatchRatePerDay (mesmo se negativo)
        - Quando == true ("SIM"):
          economic_total = result_total * DemurrageRatePerDay (mesmo se positivo)
        """
        by_port = []
        total_allowed = Decimal('0')
        total_used = Decimal('0')
        
        # Calcular todos os portos
        for port in load_ports:
            calc = self._calculate_port(port, load_rate_contract)
            total_allowed += calc.allowed_days
            total_used += calc.used_days
            by_port.append({
                'port_name': calc.port_name,
                'type': 'load',
                'allowed_days': float(calc.allowed_days),
                'used_days': float(calc.used_days),
                'result_days': float(calc.result_days),
                'economic': None  # Calculado no grupo
            })
        
        for port in discharge_ports:
            calc = self._calculate_port(port, discharge_rate_contract)
            total_allowed += calc.allowed_days
            total_used += calc.used_days
            by_port.append({
                'port_name': calc.port_name,
                'type': 'discharge',
                'allowed_days': float(calc.allowed_days),
                'used_days': float(calc.used_days),
                'result_days': float(calc.result_days),
                'economic': None  # Calculado no grupo
            })
        
        result_total = total_allowed - total_used
        
        # REGRA ESPECIAL: Fidelidade ao Excel
        if once_on_demurrage:
            economic_total = result_total * demurrage_rate
            rate_policy = "once_on_demurrage_always_on_demurrage=true => usa demurrage rate sempre"
        else:
            economic_total = result_total * despatch_rate
            rate_policy = "once_on_demurrage_always_on_demurrage=false => usa despatch rate sempre (mesmo se negativo)"
        
        return {
            'result': {
                'economic_total': float(economic_total),
                'currency': 'USD'
            },
            'details': {
                'by_port': by_port,
                'by_group': {
                    'total_allowed_days': float(total_allowed),
                    'total_used_days': float(total_used),
                    'result_days': float(result_total),
                    'economic': float(economic_total)
                },
                'scope': 'FULL',
                'rules': {
                    'once_on_demurrage_always_on_demurrage': once_on_demurrage,
                    'rate_policy': rate_policy
                }
            }
        }
