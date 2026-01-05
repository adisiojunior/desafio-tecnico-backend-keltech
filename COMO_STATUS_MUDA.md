# 🔄 Como o Status do Cálculo Muda

## 📊 Fluxo Completo de Status

### 1️⃣ **Criação** → Status: `pending`

**Quando:** Você chama `POST /api/v1/reversibility/calculate-async`

**O que acontece:**
```python
# app/services/reversibility_service.py
calculation = ReversibilityCalculation.objects.create(
    status='pending',  # ← Status inicial
    ...
)
process_reversibility_calculation_async.s(calculation.id)  # Agenda task
```

**Status no banco:** `pending`

---

### 2️⃣ **Worker Pega a Task** → Status: `processing`

**Quando:** O worker Huey pega a task da fila Redis

**O que acontece:**
```python
# app/tasks/reversibility_tasks.py
@huey.task()
def process_reversibility_calculation_async(calculation_id: int):
    calculation = ReversibilityCalculation.objects.get(id=calculation_id)
    service = ReversibilityService()
    service._process_calculation(calculation)  # ← Aqui muda o status
```

**Dentro de `_process_calculation()`:**
```python
# app/services/reversibility_service.py
calculation.status = 'processing'  # ← Muda para processing
calculation.save()
```

**Status no banco:** `processing`

---

### 3️⃣ **Processamento** → Status: `completed` ou `error`

**Se sucesso:**
```python
# app/services/reversibility_service.py
result = self.rules_engine.calculate(...)  # Calcula
calculation.result = Decimal(...)
calculation.status = 'completed'  # ← Muda para completed
calculation.completed_at = timezone.now()
calculation.save()
```

**Se erro:**
```python
except Exception as e:
    calculation.status = 'error'  # ← Muda para error
    calculation.error_message = str(e)
    calculation.save()
```

**Status no banco:** `completed` ou `error`

---

## 🔍 Como Verificar o Status

### Via API (Recomendado)

```bash
# Consultar status de uma task
GET /api/v1/reversibility/tasks/1
```

**Respostas:**

**Se `pending` ou `processing`:**
```json
{
  "task_id": 1,
  "status": "pending",  // ou "processing"
  "message": "Cálculo ainda em processamento"
}
```

**Se `completed`:**
```json
{
  "result": {
    "economic_total": 15000.0,
    "currency": "USD"
  },
  "details": {...}
}
```

**Se `error`:**
```json
{
  "task_id": 1,
  "status": "error",
  "error": "Mensagem de erro"
}
```

---

### Via Swagger

1. Acesse: http://localhost:8000/api/docs/
2. Vá para `GET /api/v1/reversibility/tasks/{task_id}`
3. Cole o `task_id` retornado no endpoint assíncrono
4. Execute e veja o status

---

## ⚙️ Verificar se Worker Está Rodando

```bash
# Ver status do worker
docker compose ps huey

# Ver logs do worker
docker compose logs huey --tail 20

# Ver se há tasks na fila
docker compose exec redis redis-cli KEYS "huey:*"
```

---

## 🐛 Problema: Status Fica em `pending`

**Possíveis causas:**

1. **Worker não está rodando:**
   ```bash
   docker compose ps huey
   # Se não estiver rodando, inicie:
   docker compose up -d huey
   ```

2. **Worker não está processando:**
   ```bash
   docker compose logs huey --tail 50
   # Verifique se há erros
   ```

3. **Task não foi agendada:**
   - Verifique se `.s()` foi chamado corretamente
   - Verifique logs da API: `docker compose logs web --tail 20`

---

## ✅ Teste Rápido

1. **Criar cálculo assíncrono:**
   ```bash
   POST /api/v1/reversibility/calculate-async
   # Retorna: {"task_id": 1, "status": "pending"}
   ```

2. **Aguardar alguns segundos** (worker processa)

3. **Consultar status:**
   ```bash
   GET /api/v1/reversibility/tasks/1
   # Deve retornar status "completed" com resultado
   ```

---

## 📝 Resumo

| Ação | Status Antes | Status Depois |
|------|--------------|---------------|
| Criar cálculo assíncrono | - | `pending` |
| Worker começa processar | `pending` | `processing` |
| Cálculo concluído | `processing` | `completed` |
| Erro no cálculo | `processing` | `error` |

**Tempo típico:** < 1 segundo do `pending` ao `completed`

---

**Documentação completa:** Veja `FLUXO_STATUS_CALCULO.md`
