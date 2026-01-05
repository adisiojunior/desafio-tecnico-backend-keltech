# 📋 Exemplos JSON para Testar no Swagger

## 🎯 Como Usar

1. Acesse: http://localhost:8000/api/docs/
2. Escolha o endpoint
3. Clique em "Try it out"
4. Cole o JSON abaixo no campo de requisição
5. Clique em "Execute"

---

## 1️⃣ POST /api/v1/reversibility/calculate (Síncrono)

### Exemplo 1: FULL com OWNER
```json
{
  "counterparty": "OWNER",
  "scope": "FULL",
  "once_on_demurrage_always_on_demurrage": false,
  "rates": {
    "load_contract": 10000,
    "discharge_contract": 5000,
    "demurrage_per_day": 30000
  },
  "ports": {
    "load": [
      {
        "name": "LOAD PORT 1",
        "qty_mt": 30000,
        "actual_rate_mt_day": 1000
      },
      {
        "name": "LOAD PORT 2",
        "qty_mt": 20000,
        "actual_rate_mt_day": 2000
      }
    ],
    "discharge": [
      {
        "name": "DISCHARGE PORT 1",
        "qty_mt": 15000,
        "actual_rate_mt_day": 7200
      },
      {
        "name": "DISCHARGE PORT 2",
        "qty_mt": 35000,
        "actual_rate_mt_day": 11500
      }
    ]
  }
}
```

### Exemplo 2: FULL com once_on_demurrage=true
```json
{
  "counterparty": "OWNER",
  "scope": "FULL",
  "once_on_demurrage_always_on_demurrage": true,
  "rates": {
    "load_contract": 10000,
    "discharge_contract": 5000,
    "demurrage_per_day": 30000
  },
  "ports": {
    "load": [
      {
        "name": "LOAD PORT 1",
        "qty_mt": 30000,
        "actual_rate_mt_day": 1000
      }
    ],
    "discharge": [
      {
        "name": "DISCHARGE PORT 1",
        "qty_mt": 15000,
        "actual_rate_mt_day": 7200
      }
    ]
  }
}
```

### Exemplo 3: NON_REVERSIBLE
```json
{
  "counterparty": "OWNER",
  "scope": "NON_REVERSIBLE",
  "once_on_demurrage_always_on_demurrage": false,
  "rates": {
    "load_contract": 10000,
    "discharge_contract": 5000,
    "demurrage_per_day": 30000
  },
  "ports": {
    "load": [
      {
        "name": "LOAD PORT 1",
        "qty_mt": 30000,
        "actual_rate_mt_day": 10000
      }
    ],
    "discharge": [
      {
        "name": "DISCHARGE PORT 1",
        "qty_mt": 15000,
        "actual_rate_mt_day": 7500
      }
    ]
  }
}
```

### Exemplo 4: LOAD_ONLY com SHIPPER
```json
{
  "counterparty": "SHIPPER",
  "scope": "LOAD_ONLY",
  "once_on_demurrage_always_on_demurrage": false,
  "rates": {
    "load_contract": 10000,
    "discharge_contract": 5000,
    "demurrage_per_day": 30000
  },
  "ports": {
    "load": [
      {
        "name": "LOAD PORT 1",
        "qty_mt": 30000,
        "actual_rate_mt_day": 15000
      },
      {
        "name": "LOAD PORT 2",
        "qty_mt": 20000,
        "actual_rate_mt_day": 20000
      }
    ],
    "discharge": [
      {
        "name": "DISCHARGE PORT 1",
        "qty_mt": 15000,
        "actual_rate_mt_day": 7500
      }
    ]
  }
}
```

### Exemplo 5: DISCHARGE_ONLY com RECEIVER
```json
{
  "counterparty": "RECEIVER",
  "scope": "DISCHARGE_ONLY",
  "once_on_demurrage_always_on_demurrage": false,
  "rates": {
    "load_contract": 10000,
    "discharge_contract": 5000,
    "demurrage_per_day": 30000
  },
  "ports": {
    "load": [
      {
        "name": "LOAD PORT 1",
        "qty_mt": 30000,
        "actual_rate_mt_day": 10000
      }
    ],
    "discharge": [
      {
        "name": "DISCHARGE PORT 1",
        "qty_mt": 15000,
        "actual_rate_mt_day": 7500
      },
      {
        "name": "DISCHARGE PORT 2",
        "qty_mt": 35000,
        "actual_rate_mt_day": 7000
      }
    ]
  }
}
```

---

## 2️⃣ POST /api/v1/reversibility/calculate-async (Assíncrono)

### Exemplo: FULL com OWNER
```json
{
  "counterparty": "OWNER",
  "scope": "FULL",
  "once_on_demurrage_always_on_demurrage": false,
  "rates": {
    "load_contract": 10000,
    "discharge_contract": 5000,
    "demurrage_per_day": 30000
  },
  "ports": {
    "load": [
      {
        "name": "LOAD PORT 1",
        "qty_mt": 30000,
        "actual_rate_mt_day": 1000
      }
    ],
    "discharge": [
      {
        "name": "DISCHARGE PORT 1",
        "qty_mt": 15000,
        "actual_rate_mt_day": 7200
      }
    ]
  }
}
```

**Resposta esperada:**
```json
{
  "task_id": 1,
  "status": "pending",
  "message": "Cálculo iniciado. Use GET /api/v1/reversibility/tasks/{task_id} para consultar o resultado."
}
```

---

## 3️⃣ GET /api/v1/reversibility/tasks/{task_id}

**Não precisa de body**, apenas use o `task_id` retornado no endpoint assíncrono.

**Exemplo de URL:**
```
/api/v1/reversibility/tasks/1
```

**Respostas possíveis:**

**Se ainda processando:**
```json
{
  "task_id": 1,
  "status": "pending",
  "message": "Cálculo ainda em processamento"
}
```

**Se completo:**
```json
{
  "result": {
    "economic_total": 15000.0,
    "currency": "USD"
  },
  "details": {
    "scope": "FULL",
    "by_group": {
      "all_ports_group": {
        "allowed_days": 6.0,
        "used_days": 5.0,
        "result_days": 1.0,
        "economic": 15000.0
      }
    }
  },
  "meta": {
    "request_id": "calc_1",
    "cached": false
  }
}
```

---

## 4️⃣ GET /api/v1/reversibility/calculations (Lista)

**Não precisa de body**, mas aceita query parameters:

**Exemplos de URLs:**
```
/api/v1/reversibility/calculations
/api/v1/reversibility/calculations?status=completed
/api/v1/reversibility/calculations?status=completed&limit=50
/api/v1/reversibility/calculations?is_reversible=true
/api/v1/reversibility/calculations?status=completed&is_reversible=true&limit=100
```

**Resposta esperada:**
```json
[
  {
    "id": 1,
    "input_data": {
      "counterparty": "OWNER",
      "scope": "FULL"
    },
    "result": "15000.00",
    "status": "completed",
    "created_at": "2026-01-05T10:00:00Z"
  },
  {
    "id": 2,
    "input_data": {
      "counterparty": "SHIPPER",
      "scope": "LOAD_ONLY"
    },
    "result": "25000.00",
    "status": "completed",
    "created_at": "2026-01-05T10:05:00Z"
  }
]
```

---

## 5️⃣ GET /api/v1/reversibility/calculations/{id} (Detalhes)

**Não precisa de body**, apenas use o `id` do cálculo.

**Exemplo de URL:**
```
/api/v1/reversibility/calculations/1
```

**Resposta esperada:**
```json
{
  "id": 1,
  "input_data": {
    "counterparty": "OWNER",
    "scope": "FULL",
    "once_on_demurrage_always_on_demurrage": false,
    "rates": {
      "load_contract": 10000,
      "discharge_contract": 5000,
      "demurrage_per_day": 30000
    },
    "ports": {
      "load": [
        {
          "name": "LOAD PORT 1",
          "qty_mt": 30000,
          "actual_rate_mt_day": 1000
        }
      ],
      "discharge": [
        {
          "name": "DISCHARGE PORT 1",
          "qty_mt": 15000,
          "actual_rate_mt_day": 7200
        }
      ]
    }
  },
  "result": "15000.00",
  "is_reversible": true,
  "rule_applied": "FULL",
  "status": "completed",
  "calculation_details": {
    "api_response": {
      "result": {
        "economic_total": 15000.0,
        "currency": "USD"
      }
    }
  },
  "created_at": "2026-01-05T10:00:00Z",
  "updated_at": "2026-01-05T10:00:05Z",
  "completed_at": "2026-01-05T10:00:05Z"
}
```

---

## 6️⃣ GET /api/v1/reversibility/parameters

**Não precisa de body**, apenas faça GET.

**Resposta esperada:**
```json
[
  {
    "id": 1,
    "name": "default_load_rate",
    "value": "10000.0000000000",
    "description": "Taxa padrão de carga",
    "category": "rates",
    "created_at": "2026-01-05T10:00:00Z"
  }
]
```

---

## ⚠️ Casos de Teste de Erro

### Erro 422: Scope não aplicável
**SHIPPER tentando usar FULL (não permitido):**
```json
{
  "counterparty": "SHIPPER",
  "scope": "FULL",
  "once_on_demurrage_always_on_demurrage": false,
  "rates": {
    "load_contract": 10000,
    "discharge_contract": 5000,
    "demurrage_per_day": 30000
  },
  "ports": {
    "load": [
      {
        "name": "LOAD PORT 1",
        "qty_mt": 30000,
        "actual_rate_mt_day": 1000
      }
    ],
    "discharge": [
      {
        "name": "DISCHARGE PORT 1",
        "qty_mt": 15000,
        "actual_rate_mt_day": 7200
      }
    ]
  }
}
```
**Esperado:** Status 422 com mensagem de erro

### Erro 400: Validação (rate negativo)
```json
{
  "counterparty": "OWNER",
  "scope": "FULL",
  "once_on_demurrage_always_on_demurrage": false,
  "rates": {
    "load_contract": -100,
    "discharge_contract": 5000,
    "demurrage_per_day": 30000
  },
  "ports": {
    "load": [
      {
        "name": "LOAD PORT 1",
        "qty_mt": 30000,
        "actual_rate_mt_day": 1000
      }
    ],
    "discharge": [
      {
        "name": "DISCHARGE PORT 1",
        "qty_mt": 15000,
        "actual_rate_mt_day": 7200
      }
    ]
  }
}
```
**Esperado:** Status 400 com erros de validação

---

## 📝 Dicas

1. **Teste primeiro o endpoint síncrono** para ver resultados imediatos
2. **Use o endpoint assíncrono** para testar o fluxo completo (criar tarefa → consultar)
3. **Teste diferentes scopes** para ver como os cálculos mudam
4. **Teste casos de erro** para validar validações
5. **Use o endpoint de listagem** para ver todos os cálculos salvos

---

**Boa sorte com os testes! 🚀**
