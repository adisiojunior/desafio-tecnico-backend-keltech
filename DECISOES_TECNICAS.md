# 🔧 Decisões Técnicas e Arquiteturais

Este documento explica as principais decisões técnicas tomadas durante o desenvolvimento, incluindo o "porquê" de cada escolha.

## 📋 Índice

1. [Arquitetura em Camadas](#arquitetura-em-camadas)
2. [Separação de Responsabilidades](#separação-de-responsabilidades)
3. [Escolha de Tecnologias](#escolha-de-tecnologias)
4. [Tratamento de Dados Numéricos](#tratamento-de-dados-numéricos)
5. [Cache e Performance](#cache-e-performance)
6. [Processamento Assíncrono](#processamento-assíncrono)
7. [Documentação da API](#documentação-da-api)
8. [Testes](#testes)

---

## 🏗 Arquitetura em Camadas

### Decisão: Clean Architecture (Simplificada)

**Por quê?**
- Separação clara de responsabilidades
- Facilita manutenção e testes
- Regras de negócio independentes de framework

**Estrutura:**
```
API Layer (app/api/)      → Validação, serialização, cache
Service Layer (app/services/) → Orquestração, persistência
Domain Layer (app/rules/) → Regras de negócio PURAS
Infrastructure (app/models/) → Django ORM, banco de dados
```

**Benefícios:**
- ✅ Rules Engine pode ser testado sem Django
- ✅ Fácil migração para outro framework se necessário
- ✅ Código mais legível e organizado

---

## 🔀 Separação de Responsabilidades

### 1. API Layer (`app/api/`)

**Responsabilidades:**
- Validação de entrada (via Serializers)
- Cache de resultados
- Tratamento de erros HTTP
- Serialização de resposta

**O que NÃO faz:**
- ❌ Lógica de negócio
- ❌ Cálculos
- ❌ Acesso direto ao banco (usa Service)

**Decisão:** Views são "finas", apenas coordenam chamadas.

---

### 2. Service Layer (`app/services/`)

**Responsabilidades:**
- Orquestração de regras
- Persistência no banco
- Gerenciamento de tarefas assíncronas
- Conversão de tipos (Decimal → String para JSONField)

**Decisão:** Service conhece Django, mas não contém regras de negócio.

**Exemplo:**
```python
# Service orquestra, mas delega cálculo para Rules
result = self.rules_engine.calculate(input_data)  # Rules faz o cálculo
calculation = ReversibilityCalculation.objects.create(...)  # Service persiste
```

---

### 3. Rules Engine (`app/rules/`)

**Responsabilidades:**
- **TODAS** as regras de negócio
- Validação de entrada
- Cálculos
- Aplicação de fórmulas

**Decisão:** Rules Engine é **PURO** (sem dependências de Django).

**Por quê?**
- ✅ Testável sem banco de dados
- ✅ Reutilizável em outros contextos
- ✅ Fácil de entender e manter

**Exemplo:**
```python
# Rules não importa django.*
from decimal import Decimal
from typing import Dict, Any

class ReversibilityRulesEngine:
    def calculate(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        # Lógica pura, sem Django
```

---

## 🛠 Escolha de Tecnologias

### 1. Decimal ao invés de float

**Decisão:** Usar `Decimal` para todos os cálculos financeiros.

**Por quê?**
```python
# Problema com float:
0.1 + 0.2  # = 0.30000000000000004 ❌

# Solução com Decimal:
Decimal('0.1') + Decimal('0.2')  # = Decimal('0.3') ✅
```

**Impacto:**
- ✅ Precisão garantida em cálculos de demurrage/despatch
- ✅ Evita erros de arredondamento
- ⚠️ Requer conversão para float ao serializar JSON

**Onde aplicamos:**
- `app/rules/reversibility_rules.py` - Todos os cálculos
- `app/api/views.py` - Conversão para cache (Decimal → float)
- `app/services/reversibility_service.py` - Conversão para JSONField (Decimal → string)

---

### 2. Huey para Processamento Assíncrono

**Decisão:** Usar Huey ao invés de Celery.

**Por quê?**
- ✅ Mais simples de configurar
- ✅ Menos dependências
- ✅ Suficiente para o escopo do projeto
- ✅ Funciona com Redis (já temos)

**Alternativa considerada:** Celery
- ❌ Mais complexo
- ❌ Requer broker separado (RabbitMQ ou Redis)
- ✅ Mais robusto para alta escala (não necessário aqui)

---

### 3. Redis para Cache

**Decisão:** Redis para cache e fila de tarefas.

**Por quê?**
- ✅ Já necessário para Huey
- ✅ Performance excelente
- ✅ TTL automático
- ✅ Suporta estruturas complexas

**Estratégia de Cache:**
- Cálculos síncronos: 5 minutos (TTL)
- Listagens: 60 segundos
- Chave baseada em hash MD5 do payload

---

### 4. PostgreSQL + SQLite

**Decisão:** Suportar ambos (PostgreSQL produção, SQLite dev).

**Por quê?**
- ✅ PostgreSQL: robusto para produção
- ✅ SQLite: rápido para desenvolvimento local
- ✅ Fácil alternar via `USE_SQLITE=true`

**Implementação:**
```python
# settings.py
if os.getenv('USE_SQLITE', 'False').lower() == 'true':
    DATABASES = {'default': {...SQLite...}}
else:
    DATABASES = {'default': {...PostgreSQL...}}
```

---

## 💾 Tratamento de Dados Numéricos

### Problema: JSONField não serializa Decimal

**Decisão:** Converter Decimal para string antes de salvar.

**Por quê?**
```python
# Django JSONField não aceita Decimal diretamente
calculation_details = {
    'economic_total': Decimal('123.45')  # ❌ TypeError
}

# Solução: converter para string
calculation_details = {
    'economic_total': str(Decimal('123.45'))  # ✅ '123.45'
}
```

**Onde aplicamos:**
- `app/services/reversibility_service.py` - Antes de salvar em `calculation_details`
- `app/api/views.py` - Para gerar chave de cache (Decimal → float)

---

## ⚡ Cache e Performance

### Estratégia de Cache

**Decisão:** Cache baseado em hash MD5 do payload.

**Por quê?**
- ✅ Identifica requisições idênticas
- ✅ Evita recálculo desnecessário
- ✅ TTL de 5 minutos (balance entre atualidade e performance)

**Implementação:**
```python
def _generate_cache_key(payload: dict) -> str:
    # Converte Decimal para float (serializável)
    payload_str = json.dumps(payload, cls=DecimalEncoder)
    payload_hash = hashlib.md5(payload_str.encode()).hexdigest()
    return f"reversibility_calc:{payload_hash}"
```

**Considerações:**
- ⚠️ Cache pode retornar dados "antigos" (5 min)
- ✅ Aceitável para cálculos de reversibilidade
- ✅ Pode ser invalidado manualmente se necessário

---

## 🔄 Processamento Assíncrono

### Decisão: Dois modos (síncrono e assíncrono)

**Por quê?**
- ✅ Síncrono: Resposta rápida para cálculos simples
- ✅ Assíncrono: Não bloqueia API para cálculos complexos

**Fluxo Assíncrono:**
```
1. Cliente → POST /calculate-async
2. API → Cria registro (status: pending)
3. API → Dispara tarefa Huey
4. API → Retorna task_id
5. Worker → Processa cálculo
6. Worker → Atualiza registro (status: completed)
7. Cliente → GET /tasks/{task_id} → Obtém resultado
```

**Decisão:** Usar ID do modelo ao invés de task_id do Huey.

**Por quê?**
- ✅ Mais simples de rastrear
- ✅ Persistência garantida (banco de dados)
- ✅ Histórico de cálculos

---

## 📚 Documentação da API

### Decisão: Swagger (drf-spectacular) + BrowsableAPIRenderer

**Por quê duas opções?**

1. **BrowsableAPIRenderer (DRF nativo)**
   - ✅ Já vem com Django REST Framework
   - ✅ Interface web simples
   - ✅ Teste rápido de endpoints
   - ❌ Menos "profissional" visualmente

2. **Swagger (drf-spectacular)**
   - ✅ Documentação OpenAPI padrão
   - ✅ Interface moderna e interativa
   - ✅ Gera schema exportável
   - ✅ Melhor para documentação formal

**Decisão:** Oferecer ambos.
- BrowsableAPIRenderer: http://localhost:8000/api/v1/reversibility/calculate
- Swagger: http://localhost:8000/api/docs/

---

## 🧪 Testes

### Decisão: Testes focados em Rules Engine

**Por quê?**
- ✅ Rules contém toda lógica de negócio
- ✅ Testável sem Django (mais rápido)
- ✅ Cobertura de regras críticas

**Estrutura:**
```
app/tests/
├── test_rules.py      # Testes das regras de negócio
├── test_services.py   # Testes da camada de serviço
├── test_api.py        # Testes dos endpoints
└── test_models.py     # Testes dos modelos
```

**Foco:**
- ✅ Regras de cálculo (NON_REVERSIBLE, LOAD_ONLY, etc.)
- ✅ Validações
- ✅ Aplicabilidade de scopes
- ✅ Regra especial FULL (fidelidade ao Excel)

---

## 🔒 Segurança

### Decisão: django-axes para proteção brute force

**Por quê?**
- ✅ Proteção nativa contra ataques de força bruta
- ✅ Fácil de configurar
- ✅ Logs de tentativas suspeitas

**Configuração:**
```python
INSTALLED_APPS = [
    ...
    'axes',  # Proteção brute force
]

MIDDLEWARE = [
    ...
    'axes.middleware.AxesMiddleware',
]
```

---

## 📊 Observabilidade

### Decisão: Sentry SDK (opcional via ENV)

**Por quê?**
- ✅ Captura erros em produção
- ✅ Stack traces completos
- ✅ Opcional (não obrigatório para desenvolvimento)

**Configuração:**
```python
if os.getenv('SENTRY_DSN'):
    sentry_sdk.init(...)
```

---

## 🐳 Dockerização

### Decisão: Multi-stage não necessário

**Por quê?**
- ✅ Aplicação simples
- ✅ Imagem final já otimizada (python:3.12-slim)
- ✅ Build rápido suficiente

**Estrutura:**
```
Dockerfile
├── Base: python:3.12-slim
├── Dependências do sistema (apt-get)
├── Dependências Python (pip)
└── Código da aplicação
```

**Otimizações:**
- ✅ Cache de layers (requirements.txt primeiro)
- ✅ Remoção de cache apt (`rm -rf /var/lib/apt/lists/*`)
- ✅ Healthchecks configurados

---

## 📝 Resumo das Decisões

| Decisão | Alternativa Considerada | Razão da Escolha |
|---------|------------------------|-------------------|
| Decimal | float | Precisão financeira |
| Huey | Celery | Simplicidade |
| Redis Cache | Memcached | Já necessário para Huey |
| PostgreSQL + SQLite | Apenas PostgreSQL | Flexibilidade dev/prod |
| Rules Engine Puro | Rules com Django | Testabilidade |
| Swagger + BrowsableAPI | Apenas um | Melhor experiência |
| Cache 5min | 1min ou 10min | Balance performance/atualidade |

---

## 🎯 Princípios Guia

1. **Simplicidade**: Escolher a solução mais simples que atenda o requisito
2. **Testabilidade**: Código testável sem dependências pesadas
3. **Manutenibilidade**: Código claro e bem documentado
4. **Performance**: Cache e async onde faz sentido
5. **Flexibilidade**: Suportar diferentes ambientes (dev/prod)

---

**Última atualização:** 2026-01-05
