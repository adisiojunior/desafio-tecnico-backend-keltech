# 📊 Diagramas da Arquitetura

## 1. Arquitetura Geral

```
┌─────────────────────────────────────────────────────────────┐
│                        CLIENTE                               │
│                    (Frontend/Postman)                        │
└────────────────────────┬──────────────────────────────────────┘
                         │ HTTP/REST
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                    DJANGO REST FRAMEWORK                    │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  API Layer (app/api/)                                 │  │
│  │  - Serializers (validação)                            │  │
│  │  - Views (endpoints)                                  │  │
│  │  - Cache Redis (5min TTL)                            │  │
│  └───────────────┬──────────────────────────────────────┘  │
└──────────────────┼──────────────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────────┐
│              SERVICE Layer (app/services/)                  │
│  - Orquestração de regras                                  │
│  - Persistência no banco                                    │
│  - Gerenciamento de tarefas assíncronas                    │
└───────────────┬─────────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────────┐
│            RULES Engine (app/rules/)                        │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  ReversibilityRulesEngine                             │  │
│  │  - Validação de entrada                               │  │
│  │  - Cálculos por porto                                 │  │
│  │  - Aplicação de scopes                                │  │
│  │  - Regras de negócio PURAS (sem Django)               │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

## 2. Fluxo de Requisição Síncrona

```
Cliente
  │
  │ POST /api/v1/reversibility/calculate
  ▼
┌─────────────────┐
│  API View        │
│  (views.py)      │
└────────┬─────────┘
         │ 1. Validação (Serializer)
         ▼
┌─────────────────┐
│  Cache Redis?    │ ──SIM──> Retorna cacheado
└────────┬─────────┘
         │ NÃO
         ▼
┌─────────────────┐
│  Service Layer   │
│  (service.py)    │
└────────┬─────────┘
         │ 2. Chama Rules Engine
         ▼
┌─────────────────┐
│  Rules Engine    │
│  (rules.py)      │
│  - Valida input  │
│  - Calcula       │
│  - Aplica regras │
└────────┬─────────┘
         │ 3. Retorna resultado
         ▼
┌─────────────────┐
│  Service Layer   │
│  - Salva no BD   │
│  - Cache no Redis│
└────────┬─────────┘
         │ 4. Resposta
         ▼
┌─────────────────┐
│  API View        │
│  - Serializa     │
│  - Retorna JSON  │
└─────────────────┘
         │
         ▼
      Cliente
```

## 3. Fluxo de Requisição Assíncrona

```
Cliente
  │
  │ POST /api/v1/reversibility/calculate-async
  ▼
┌─────────────────┐
│  API View       │
│  (views.py)     │
└────────┬────────┘
         │ 1. Validação
         ▼
┌─────────────────┐
│  Service Layer   │
│  - Cria registro │
│    (status:      │
│     pending)     │
└────────┬─────────┘
         │ 2. Dispara tarefa Huey
         ▼
┌─────────────────┐
│  Huey Queue      │
│  (Redis)         │
└────────┬─────────┘
         │ 3. Task ID retornado
         ▼
┌─────────────────┐
│  API View        │
│  - Retorna       │
│    {task_id: X}  │
└─────────────────┘
         │
         ▼
      Cliente
         │
         │ GET /api/v1/reversibility/tasks/{task_id}
         ▼
┌─────────────────┐
│  Huey Worker    │
│  (processa)     │
│  - Service       │
│  - Rules Engine │
│  - Atualiza BD  │
└─────────────────┘
```

## 4. Estrutura de Camadas (Clean Architecture)

```
┌─────────────────────────────────────────────────────────────┐
│                    CAMADA DE APRESENTAÇÃO                   │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  app/api/                                            │  │
│  │  - views.py (endpoints)                              │  │
│  │  - serializers.py (validação/serialização)           │  │
│  │  - urls.py (roteamento)                              │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                    CAMADA DE APLICAÇÃO                       │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  app/services/                                        │  │
│  │  - reversibility_service.py                          │  │
│  │  - Orquestração                                      │  │
│  │  - Persistência                                      │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                    CAMADA DE DOMÍNIO                        │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  app/rules/                                          │  │
│  │  - reversibility_rules.py (REGRA DE NEGÓCIO)        │  │
│  │  - enums.py (domínios)                               │  │
│  │  - Lógica PURA (sem dependências externas)          │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                    CAMADA DE INFRAESTRUTURA                  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  app/models/ (Django ORM)                            │  │
│  │  app/tasks/ (Huey)                                   │  │
│  │  Redis (Cache)                                       │  │
│  │  PostgreSQL (Banco)                                  │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

## 5. Fluxo de Cálculo por Scope

```
Input: {scope, ports, rates, counterparty}
         │
         ▼
┌──────────────────────┐
│  Validação           │
│  - Rates > 0         │
│  - Portos mínimos     │
│  - Aplicabilidade     │
└──────────┬───────────┘
           │
           ▼
    ┌─────────────┐
    │   SCOPE?    │
    └─────┬───────┘
          │
    ┌─────┴─────┬──────────┬──────────┐
    │           │          │          │
    ▼           ▼          ▼          ▼
┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐
│  FULL  │ │  NON_  │ │  LOAD  │ │ DISCH. │
│        │ │  REV.  │ │  ONLY  │ │  ONLY  │
└───┬────┘ └───┬────┘ └───┬────┘ └───┬────┘
    │          │          │          │
    │          │          │          │
    ▼          ▼          ▼          ▼
┌─────────────────────────────────────────┐
│  Cálculo por Porto                      │
│  - allowed = qty / contract_rate         │
│  - used = qty / actual_rate             │
│  - result = allowed - used              │
└───────────────┬─────────────────────────┘
                │
                ▼
┌─────────────────────────────────────────┐
│  Agregação por Scope                    │
│  - NON_REVERSIBLE: soma por porto       │
│  - LOAD_ONLY: netting load, soma disch. │
│  - DISCHARGE_ONLY: soma load, netting   │
│    discharge                            │
│  - FULL: netting total (com regra Excel)│
└───────────────┬─────────────────────────┘
                │
                ▼
┌─────────────────────────────────────────┐
│  Rate por Sinal                         │
│  - result < 0 → DemurrageRate           │
│  - result >= 0 → DespatchRate          │
│  - FULL: regra especial (Excel)        │
└───────────────┬─────────────────────────┘
                │
                ▼
           Resultado
```

## 6. Infraestrutura Docker

```
┌─────────────────────────────────────────────────────────────┐
│                    Docker Compose                           │
│                                                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐   │
│  │     Web      │  │    Huey      │  │     DB       │   │
│  │  (Gunicorn)  │  │  (Worker)    │  │ (PostgreSQL) │   │
│  │   :8000      │  │              │  │   :5432      │   │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘   │
│         │                 │                 │           │
│         └─────────────────┼─────────────────┘           │
│                           │                               │
│                  ┌────────▼────────┐                     │
│                  │     Redis       │                     │
│                  │  (Cache/Queue)   │                     │
│                  │     :6379       │                     │
│                  └─────────────────┘                     │
│                                                           │
│  ┌──────────────┐                                        │
│  │   Mailpit    │                                        │
│  │  (Dev Email) │                                        │
│  │  :8025       │                                        │
│  └──────────────┘                                        │
└─────────────────────────────────────────────────────────────┘
```

## 7. Decisões Técnicas - Onde Está Cada Coisa

```
┌─────────────────────────────────────────────────────────────┐
│  VALIDAÇÃO DE ENTRADA                                       │
│  → app/api/serializers.py                                   │
│  → app/rules/reversibility_rules.py (_validate_input)      │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  REGRAS DE NEGÓCIO                                          │
│  → app/rules/reversibility_rules.py                        │
│  → app/rules/enums.py (domínios)                           │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  ORQUESTRAÇÃO                                               │
│  → app/services/reversibility_service.py                    │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  PERSISTÊNCIA                                               │
│  → app/models/reversibility.py                             │
│  → app/services/reversibility_service.py                   │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  PROCESSAMENTO ASSÍNCRONO                                  │
│  → app/tasks/reversibility_tasks.py                        │
│  → app/huey.py (configuração)                              │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  CACHE                                                      │
│  → app/api/views.py (_generate_cache_key)                  │
│  → Redis (via django-redis)                                │
└─────────────────────────────────────────────────────────────┘
```
