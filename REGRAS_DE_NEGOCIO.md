# 📋 Regras de Negócio - Calculadora de Reversibilidade

Este documento descreve **TODAS AS REGRAS DE NEGÓCIO** implementadas na calculadora de reversibilidade, extraídas da planilha Excel `REVERSIBILITY EXEMPLO.xlsx`.

## 📍 Localização das Regras

Todas as regras de negócio estão implementadas em:

**`app/rules/reversibility_rules.py`**

Cada regra está claramente marcada com comentários `REGRA DE NEGÓCIO:` para fácil identificação.

## 📥 Entradas da API

### Campos Obrigatórios

- **counterparty**: `OWNER` | `SHIPPER` | `RECEIVER`
- **scope**: `FULL` | `NON_REVERSIBLE` | `LOAD_ONLY` | `DISCHARGE_ONLY`
- **once_on_demurrage_always_on_demurrage**: `boolean` (default: `false`)
- **rates**:
  - `load_contract`: Taxa de carga contratual (MT/day) - deve ser > 0
  - `discharge_contract`: Taxa de descarga contratual (MT/day) - deve ser > 0
  - `demurrage_per_day`: Taxa de demurrage por dia - deve ser > 0
- **ports**:
  - `load`: Array de portos de carga
    - `name`: Nome do porto
    - `qty_mt`: Quantidade em MT - deve ser >= 0
    - `actual_rate_mt_day`: Taxa real (MT/day) - deve ser > 0
  - `discharge`: Array de portos de descarga (mesma estrutura)

### Cálculo de Despatch Rate

**REGRA DE NEGÓCIO**: `DespatchRatePerDay = DemurrageRatePerDay / 2`

Esta regra é aplicada automaticamente no cálculo.

## 🧮 Cálculos por Porto

Para cada porto (load ou discharge):

```
allowed_days = qty_mt / contract_rate
used_days = qty_mt / actual_rate_mt_day
result_days = allowed_days - used_days
```

**Interpretação**:
- `result_days > 0`: Porta mais rápida que o contratado (ganho de tempo)
- `result_days < 0`: Porta mais lenta que o contratado (perda de tempo)

## 💰 Rate por Sinal

**REGRA DE NEGÓCIO**: Aplica-se em `NON_REVERSIBLE` e nos portos não reversíveis dos outros scopes.

```
Se result_days < 0:
    economic = result_days * DemurrageRatePerDay
Senão:
    economic = result_days * DespatchRatePerDay
```

## 📊 Regras por Scope

### 1. NON_REVERSIBLE

**REGRA DE NEGÓCIO**: Cada porto calcula independente.

- Calcula `allowed`, `used`, `result` para cada porto
- Aplica rate por sinal em cada porto
- `total_economic = sum(economic_port)`

**Exemplo**:
- Load Port 1: result = -5 dias → economic = -5 * 30000 = -150000
- Discharge Port 1: result = +2 dias → economic = +2 * 15000 = +30000
- Total: -150000 + 30000 = -120000

### 2. LOAD_ONLY

**REGRA DE NEGÓCIO**: Portos de carga são reversíveis juntos, portos de descarga calculam independente.

**Processo**:
1. **LOAD group (reversível)**:
   - `result_load = sum(allowed_load) - sum(used_load)`
   - `economic_load = result_load * (DemurrageRate se result_load<0 else DespatchRate)`

2. **DISCHARGE ports (não reversível)**:
   - Cada porto calcula independente com rate por sinal
   - `economic_discharge = sum(economic_discharge_port)`

3. **Total**: `total = economic_load + economic_discharge`

**Exemplo**:
- Load Port 1: allowed=3, used=5 → result=-2
- Load Port 2: allowed=2, used=1 → result=+1
- Load group: result_total = -2 + 1 = -1 → economic = -1 * 30000 = -30000
- Discharge Port 1: result=-3 → economic = -3 * 30000 = -90000
- Total: -30000 + (-90000) = -120000

### 3. DISCHARGE_ONLY

**REGRA DE NEGÓCIO**: Portos de descarga são reversíveis juntos, portos de carga calculam independente.

**Processo**:
1. **LOAD ports (não reversível)**:
   - Cada porto calcula independente com rate por sinal
   - `economic_load = sum(economic_load_port)`

2. **DISCHARGE group (reversível)**:
   - `result_discharge = sum(allowed_discharge) - sum(used_discharge)`
   - `economic_discharge = result_discharge * (DemurrageRate se result_discharge<0 else DespatchRate)`

3. **Total**: `total = economic_load + economic_discharge`

### 4. FULL

**REGRA DE NEGÓCIO**: Todos os portos são reversíveis juntos.

**Processo**:
1. `result_total = sum(allowed_all) - sum(used_all)`

2. **REGRA ESPECIAL - Fidelidade ao Excel** (contraintuitivo mas é a regra da planilha):
   - Se `once_on_demurrage_always_on_demurrage == false` ("NAO"):
     - `economic_total = result_total * DespatchRatePerDay` (mesmo se `result_total` for negativo)
   - Se `once_on_demurrage_always_on_demurrage == true` ("SIM"):
     - `economic_total = result_total * DemurrageRatePerDay` (mesmo se `result_total` for positivo)

**⚠️ IMPORTANTE**: Esta regra é contraintuitiva, mas é exatamente como está na planilha Excel. Quando `once_on_demurrage_always_on_demurrage = false`, sempre usa despatch rate, independente do sinal do resultado.

**Exemplo**:
- result_total = -5 dias
- once_on_demurrage = false
- economic_total = -5 * 15000 = -75000 (usa despatch mesmo sendo negativo!)

## ✅ Aplicabilidade por Counterparty

**REGRA DE NEGÓCIO**: Define quais scopes podem ser usados por cada counterparty.

### OWNER
- ✅ Todos os scopes são permitidos: `FULL`, `NON_REVERSIBLE`, `LOAD_ONLY`, `DISCHARGE_ONLY`

### SHIPPER
- ✅ `LOAD_ONLY`
- ✅ `NON_REVERSIBLE`
- ❌ `FULL` → NOT_APPLICABLE
- ❌ `DISCHARGE_ONLY` → NOT_APPLICABLE

### RECEIVER
- ✅ `DISCHARGE_ONLY`
- ✅ `NON_REVERSIBLE`
- ❌ `FULL` → NOT_APPLICABLE
- ❌ `LOAD_ONLY` → NOT_APPLICABLE

**Validação**: Se um scope não aplicável for usado, retorna erro 422 com mensagem clara.

## 🔍 Validações

### Validações de Entrada

1. **Campos obrigatórios**: Todos os campos devem estar presentes
2. **Rates > 0**: Evita divisão por zero
3. **qty >= 0**: Quantidades não podem ser negativas
4. **actual_rate > 0**: Taxas reais devem ser positivas
5. **Portos mínimos**: 
   - `LOAD_ONLY` ou `FULL` ou `NON_REVERSIBLE` → precisa de pelo menos 1 porto de carga
   - `DISCHARGE_ONLY` ou `FULL` ou `NON_REVERSIBLE` → precisa de pelo menos 1 porto de descarga

### Validações de Aplicabilidade

- Verifica se o scope é aplicável para o counterparty
- Retorna erro 422 se não aplicável

## 📐 Estrutura de Resposta

```json
{
  "result": {
    "economic_total": 12345.67,
    "currency": "USD"
  },
  "details": {
    "by_port": [
      {
        "port_name": "LOAD PORT 1",
        "type": "load",
        "allowed_days": 3.0,
        "used_days": 5.0,
        "result_days": -2.0,
        "economic": -60000.0
      }
    ],
    "by_group": {
      "load": {
        "total_allowed_days": 5.0,
        "total_used_days": 6.0,
        "result_days": -1.0,
        "economic": -30000.0
      }
    },
    "scope": "LOAD_ONLY",
    "rules": {
      "once_on_demurrage_always_on_demurrage": false,
      "rate_policy": "..."
    }
  },
  "meta": {
    "request_id": "uuid",
    "cached": false
  }
}
```

## 🔄 Fluxo de Cálculo

```
1. Recebe input_data (API)
   ↓
2. Valida entrada (_validate_input)
   - Campos obrigatórios
   - Rates > 0
   - qty >= 0
   - Portos mínimos
   ↓
3. Verifica aplicabilidade (ScopeApplicability.check_applicability)
   - Counterparty + Scope
   - Retorna erro 422 se NOT_APPLICABLE
   ↓
4. Calcula por porto (_calculate_port)
   - allowed = qty / contract_rate
   - used = qty / actual_rate
   - result = allowed - used
   ↓
5. Aplica regras por scope (_calculate_by_scope)
   - NON_REVERSIBLE: rate por sinal em cada porto
   - LOAD_ONLY: netting load, rate por sinal discharge
   - DISCHARGE_ONLY: rate por sinal load, netting discharge
   - FULL: netting total + regra especial once_on_demurrage
   ↓
6. Retorna resultado
```

## 🧪 Casos de Teste Implementados

1. ✅ NON_REVERSIBLE com sinais mistos
2. ✅ LOAD_ONLY com netting load e discharge por porto
3. ✅ DISCHARGE_ONLY
4. ✅ FULL com once_on_demurrage=false → usa despatch rate mesmo se negativo
5. ✅ FULL com once_on_demurrage=true → usa demurrage rate mesmo se positivo
6. ✅ Validação de NOT_APPLICABLE por counterparty
7. ✅ Rate por sinal (negativo = demurrage, positivo = despatch)

## 📌 Notas Importantes

1. **Todas as regras estão em `app/rules/reversibility_rules.py`**
2. **Cada regra está documentada** com comentários `REGRA DE NEGÓCIO:`
3. **Fidelidade ao Excel**: A regra especial do FULL foi implementada exatamente como na planilha, mesmo sendo contraintuitiva
4. **Validações rigorosas**: Todas as validações estão implementadas
5. **Testes completos**: Cada regra tem testes correspondentes

## 🔍 Como Adicionar uma Nova Regra

1. **Analise a planilha** para entender a regra
2. **Documente a regra** neste arquivo
3. **Implemente em `app/rules/reversibility_rules.py`**:
   - Adicione método `_calculate_*` se necessário
   - Atualize `_calculate_by_scope` se necessário
4. **Crie testes** em `app/tests/test_rules.py`
5. **Atualize este documento** com a descrição da regra

---

**Última atualização**: Implementação completa baseada na análise da planilha Excel
