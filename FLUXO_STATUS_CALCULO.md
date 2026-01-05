# 🔄 Fluxo de Mudança de Status do Cálculo

## 📊 Estados do Status

O cálculo pode ter os seguintes status:

1. **`pending`** - Aguardando processamento
2. **`processing`** - Em processamento
3. **`completed`** - Concluído com sucesso
4. **`error`** - Erro no processamento

---

## 🔄 Fluxo Completo de Mudança de Status

### 1️⃣ Criação (Status: `pending`)

**Quando:** Ao chamar `POST /api/v1/reversibility/calculate-async`

**Código:**
```python
# app/services/reversibility_service.py - calculate_async()
calculation = ReversibilityCalculation.objects.create(
    input_data=input_data_serializable,
    status='pending',  # ← Status inicial
    rule_applied=input_data['scope']
)
```

**Resposta da API:**
```json
{
  "task_id": 1,
  "status": "pending",
  "message": "Cálculo iniciado..."
}
```

---

### 2️⃣ Processamento (Status: `pending` → `processing`)

**Quando:** O worker Huey pega a task da fila e começa a processar

**Código:**
```python
# app/services/reversibility_service.py - _process_calculation()
calculation.status = 'processing'  # ← Muda para processing
calculation.save()
```

**O que acontece:**
- Worker Huey executa `process_reversibility_calculation_async(calculation_id)`
- Service chama `_process_calculation()`
- Status muda de `pending` para `processing`

---

### 3️⃣ Conclusão (Status: `processing` → `completed`)

**Quando:** Cálculo é concluído com sucesso

**Código:**
```python
# app/services/reversibility_service.py - _process_calculation()
calculation.result = Decimal(str(result['result']['economic_total']))
calculation.calculation_details = {...}
calculation.status = 'completed'  # ← Muda para completed
calculation.completed_at = timezone.now()
calculation.save()
```

**O que acontece:**
- Regras de negócio são aplicadas
- Resultado é calculado
- Status muda para `completed`
- `completed_at` é preenchido

---

### 4️⃣ Erro (Status: `processing` → `error`)

**Quando:** Ocorre um erro durante o processamento

**Código:**
```python
# app/services/reversibility_service.py - _process_calculation()
except Exception as e:
    calculation.status = 'error'  # ← Muda para error
    calculation.error_message = str(e)
    calculation.save()
```

**O que acontece:**
- Erro é capturado
- Status muda para `error`
- `error_message` é preenchido

---

## 📋 Diagrama de Fluxo

```
POST /calculate-async
    ↓
Criação no DB
    ↓
status = 'pending'  ← Estado inicial
    ↓
Task agendada no Huey (.s())
    ↓
Worker Huey pega task
    ↓
process_reversibility_calculation_async()
    ↓
_process_calculation()
    ↓
status = 'processing'  ← Começa processamento
    ↓
Aplica regras de negócio
    ↓
    ├─→ Sucesso
    │       ↓
    │   status = 'completed'  ← Concluído
    │       ↓
    │   Salva resultado
    │
    └─→ Erro
            ↓
        status = 'error'  ← Erro
            ↓
        Salva mensagem de erro
```

---

## 🔍 Como Consultar o Status

### Via API

**GET `/api/v1/reversibility/tasks/{task_id}`**

**Respostas possíveis:**

1. **Status `pending`:**
```json
{
  "task_id": 1,
  "status": "pending",
  "message": "Cálculo ainda em processamento"
}
```

2. **Status `processing`:**
```json
{
  "task_id": 1,
  "status": "processing",
  "message": "Cálculo ainda em processamento"
}
```

3. **Status `completed`:**
```json
{
  "result": {
    "economic_total": 15000.0,
    "currency": "USD"
  },
  "details": {...},
  "meta": {...}
}
```

4. **Status `error`:**
```json
{
  "task_id": 1,
  "status": "error",
  "error": "Mensagem de erro aqui"
}
```

---

## ⏱️ Tempo de Processamento

- **Tempo típico:** < 1 segundo
- **Depende de:**
  - Complexidade do cálculo
  - Número de portos
  - Carga do worker Huey

---

## 🔧 Verificar Status Manualmente

### Via Django Shell

```python
from app.models import ReversibilityCalculation

# Ver status de um cálculo
calc = ReversibilityCalculation.objects.get(id=1)
print(f"Status: {calc.status}")
print(f"Criado: {calc.created_at}")
print(f"Completado: {calc.completed_at}")
```

### Via API

```bash
# Consultar status
GET /api/v1/reversibility/tasks/1

# Ver todos os cálculos
GET /api/v1/reversibility/calculations?status=completed
```

---

## 📝 Observações Importantes

1. **Status `pending`** - Cálculo foi criado mas ainda não foi processado pelo worker
2. **Status `processing`** - Worker está processando (pode ser muito rápido, difícil de ver)
3. **Status `completed`** - Cálculo finalizado com sucesso
4. **Status `error`** - Algo deu errado, verifique `error_message`

---

## 🐛 Troubleshooting

### Status fica em `pending`?

- Verifique se o worker Huey está rodando: `docker compose ps huey`
- Verifique logs: `docker compose logs huey`

### Status fica em `processing`?

- Pode ser que o cálculo esteja demorando
- Verifique logs do worker: `docker compose logs huey --tail 50`

### Status `error`?

- Verifique `error_message` no banco ou na resposta da API
- Verifique logs: `docker compose logs huey --tail 50`

---

**Última atualização:** 2026-01-05
