# 🧮 Calculadora de Reversibilidade - Backend

API backend desenvolvida em Django para cálculo de reversibilidade baseado em regras de negócio definidas em planilha Excel.

## 📋 Visão Geral

Esta aplicação processa cálculos de reversibilidade seguindo regras de negócio extraídas de uma planilha Excel. A solução foi desenvolvida com foco em:

- **Clareza das regras de negócio**: Todas as regras estão documentadas e implementadas de forma clara
- **Arquitetura escalável**: Separação entre API, serviços, regras de negócio e infraestrutura
- **Qualidade do código**: Seguindo boas práticas do Django e Python
- **Dockerização completa**: Aplicação 100% containerizada

## 🏗 Arquitetura

```
project/
├── app/                    # App principal
│   ├── models/            # Modelos Django (ReversibilityCalculation, ReversibilityParameter)
│   ├── services/          # Camada de serviços (orquestração de regras)
│   ├── rules/             # Motor de regras de negócio (ReversibilityRulesEngine)
│   ├── tasks/             # Tarefas assíncronas (Huey)
│   └── api/               # Endpoints REST (Django REST Framework)
├── user/                  # App de usuários
├── portscope/             # Configurações do projeto Django
├── docker/                # Arquivos Docker adicionais
├── scripts/               # Scripts auxiliares
├── docker-compose.yaml    # Orquestração de containers
└── requirements.txt       # Dependências Python
```

### Separação de Responsabilidades

- **API** (`app/api/`): Endpoints REST, serialização, validação de entrada
- **Services** (`app/services/`): Orquestração de regras, persistência, processamento
- **Rules** (`app/rules/`): **TODAS AS REGRAS DE NEGÓCIO** estão aqui, documentadas
- **Tasks** (`app/tasks/`): Processamento assíncrono com Huey
- **Models** (`app/models/`): Estrutura de dados (Django ORM)

## 🚀 Como Subir o Projeto

### Pré-requisitos

- Docker e Docker Compose instalados
- Git (para clonar o repositório)

### Passo a Passo

1. **Clone o repositório** (ou navegue até a pasta do projeto)

2. **Crie o arquivo `.env`** baseado no `.env.example`:
```bash
cp .env.example .env
```

3. **Edite o `.env`** e configure as variáveis necessárias:
```env
SECRET_KEY=sua-chave-secreta-aqui
DEBUG=False
POSTGRES_PASSWORD=senha-segura
```

4. **Suba os containers**:
```bash
docker compose up -d
```

5. **Aguarde os serviços iniciarem** (verifique os logs):
```bash
docker compose logs -f
```

6. **Execute as migrações** (se necessário):
```bash
docker compose exec web python manage.py migrate
```

7. **Crie um superusuário** (opcional):
```bash
docker compose exec web python manage.py createsuperuser
```

8. **Processe a planilha Excel** para carregar as regras:
```bash
docker compose exec web python manage.py load_excel_rules --file "REVERSIBILITY EXEMPLO.xlsx"
```

### Acesso

- **API**: http://localhost:8000
- **Admin Django**: http://localhost:8000/admin
- **Health Check**: http://localhost:8000/health/
- **Swagger UI**: http://localhost:8000/api/docs/
- **ReDoc**: http://localhost:8000/api/redoc/
- **Browsable API** (DRF nativo): Acesse qualquer endpoint `/api/v1/...` no navegador
- **Mailpit** (dev): http://localhost:8025

> **Nota:** O Django REST Framework já fornece uma interface web nativa (BrowsableAPIRenderer) para testar endpoints. O Swagger é uma adição opcional para documentação OpenAPI mais formal.

## 📚 Documentação das Regras de Negócio

### Onde as Regras Estão Implementadas

**TODAS AS REGRAS DE NEGÓCIO** estão implementadas e documentadas em:

📁 `app/rules/reversibility_rules.py`

📄 **Documentação completa**: Veja `REGRAS_DE_NEGOCIO.md` para detalhes de todas as regras.

### Resumo das Regras Implementadas

1. **Cálculos por Porto**:
   - `allowed_days = qty_mt / contract_rate`
   - `used_days = qty_mt / actual_rate_mt_day`
   - `result_days = allowed_days - used_days`

2. **Rate por Sinal**:
   - Se `result_days < 0`: `economic = result_days * DemurrageRatePerDay`
   - Senão: `economic = result_days * DespatchRatePerDay`
   - DespatchRate = DemurrageRate / 2

3. **Scopes Implementados**:
   - **NON_REVERSIBLE**: Cada porto calcula independente
   - **LOAD_ONLY**: Load reversível, discharge por porto
   - **DISCHARGE_ONLY**: Load por porto, discharge reversível
   - **FULL**: Todos reversíveis (com regra especial do Excel)

4. **Aplicabilidade por Counterparty**:
   - **OWNER**: Todos os scopes
   - **SHIPPER**: Apenas LOAD_ONLY e NON_REVERSIBLE
   - **RECEIVER**: Apenas DISCHARGE_ONLY e NON_REVERSIBLE

5. **Regra Especial FULL** (fidelidade ao Excel):
   - Se `once_on_demurrage_always_on_demurrage = false`: usa DespatchRate sempre (mesmo se negativo)
   - Se `once_on_demurrage_always_on_demurrage = true`: usa DemurrageRate sempre (mesmo se positivo)

### Validações Implementadas

- ✅ Campos obrigatórios
- ✅ Rates > 0 (evita divisão por zero)
- ✅ qty >= 0
- ✅ actual_rate > 0
- ✅ Portos mínimos por scope
- ✅ Aplicabilidade de scope por counterparty (retorna 422 se não aplicável)

## 🔌 API Endpoints

### POST `/api/v1/reversibility/calculate`

Calcula a reversibilidade de forma síncrona.

**Request:**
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
      {"name": "LOAD PORT 1", "qty_mt": 30000, "actual_rate_mt_day": 1000}
    ],
    "discharge": [
      {"name": "DISCHARGE PORT 1", "qty_mt": 15000, "actual_rate_mt_day": 7200}
    ]
  }
}
```

**Response:**
```json
{
  "result": {
    "economic_total": 12345.67,
    "currency": "USD"
  },
  "details": {
    "by_port": [...],
    "by_group": {...},
    "scope": "FULL",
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

**Cache**: Resultados são cacheados por 5 minutos (baseado em hash do payload).

### POST `/api/v1/reversibility/calculate-async`

Inicia cálculo assíncrono. Retorna `task_id` para consulta posterior.

**Response:**
```json
{
  "task_id": 123,
  "status": "pending",
  "message": "Cálculo iniciado..."
}
```

### GET `/api/v1/reversibility/tasks/<task_id>`

Consulta status e resultado de tarefa assíncrona.

**Response (completo):**
```json
{
  "result": {...},
  "details": {...},
  "meta": {...}
}
```

**Response (em processamento):**
```json
{
  "task_id": 123,
  "status": "processing",
  "message": "Cálculo ainda em processamento"
}
```

### GET `/api/v1/reversibility/calculations/<id>`

Retorna os detalhes de um cálculo específico.

### GET `/api/v1/reversibility/calculations`

Lista cálculos com filtros opcionais:
- `?status=completed`
- `?is_reversible=true`
- `?limit=50`

### GET `/api/v1/reversibility/parameters`

Lista todos os parâmetros carregados da planilha.

### GET `/health/`

Health check da aplicação.

## 🧪 Testes

Para executar os testes:

```bash
docker compose exec web python manage.py test
```

## 🔧 Tecnologias Utilizadas

### Backend
- **Python 3.12+**
- **Django 5.2.1**
- **Django REST Framework**

### Banco de Dados
- **PostgreSQL 16** (produção)
- **SQLite3** (desenvolvimento, via `USE_SQLITE=true`)

### Cache e Sessões
- **Redis 7**
- **django-redis**

### Processamento Assíncrono
- **Huey 2.5.3**
- **PriorityRedisHuey**

### Servidores
- **Gunicorn** (WSGI)
- **Uvicorn** (ASGI)

### Segurança
- **django-axes** (proteção contra brute force)

### Observabilidade
- **sentry-sdk** (configurável via ENV)

### Processamento de Arquivos
- **pandas** + **openpyxl** (leitura Excel)
- **WeasyPrint** (geração PDF - extra)

## 📝 Variáveis de Ambiente

Principais variáveis (veja `.env.example` para lista completa):

- `SECRET_KEY`: Chave secreta do Django
- `DEBUG`: Modo debug (True/False)
- `USE_SQLITE`: Usar SQLite ao invés de PostgreSQL
- `POSTGRES_*`: Configurações do PostgreSQL
- `REDIS_*`: Configurações do Redis
- `SENTRY_DSN`: DSN do Sentry (opcional)

## 🐳 Docker

### Estrutura de Containers

- **web**: Aplicação Django (Gunicorn)
- **db**: PostgreSQL 16
- **redis**: Redis 7
- **huey**: Consumer de tarefas assíncronas
- **mailpit**: Servidor de email para desenvolvimento

### Comandos Úteis

```bash
# Ver logs
docker compose logs -f web

# Executar comandos Django
docker compose exec web python manage.py <comando>

# Reiniciar serviços
docker compose restart

# Parar tudo
docker compose down

# Parar e remover volumes
docker compose down -v
```

## 📊 Decisões Arquiteturais

> **Documentação completa:** Veja `DECISOES_TECNICAS.md` para explicações detalhadas de cada decisão.

### 1. Separação de Camadas

- **API**: Apenas validação e serialização
- **Services**: Orquestração e persistência
- **Rules**: Lógica de negócio pura (sem dependências de Django)
- **Models**: Estrutura de dados

**Por quê?** Facilita testes, manutenção e migração futura.

### 2. Processamento Assíncrono

- Cálculos podem ser processados de forma assíncrona via Huey
- Útil para cálculos complexos ou alta carga
- Logs assíncronos para não bloquear resposta da API

**Decisão:** Huey ao invés de Celery (mais simples, suficiente para o escopo).

### 3. Cache

- Redis usado para cache de parâmetros e sessões
- Cache de 5 minutos para cálculos síncronos
- Cache de 60 segundos para listagem de cálculos
- Chave baseada em hash MD5 do payload

**Por quê?** Evita recálculo de requisições idênticas.

### 4. Banco de Dados

- PostgreSQL em produção
- SQLite para desenvolvimento rápido (via `USE_SQLITE=true`)
- Migrações versionadas

**Por quê?** Flexibilidade entre dev e produção.

### 5. Tratamento Numérico

- **Decimal** ao invés de float para cálculos financeiros
- Precisão garantida (evita erros de arredondamento)
- Conversão para string/float apenas ao serializar JSON

**Por quê?** Cálculos financeiros exigem precisão absoluta.

### 6. Documentação da API

- **BrowsableAPIRenderer** (DRF nativo): Interface web simples
- **Swagger** (drf-spectacular): Documentação OpenAPI formal

**Por quê?** Oferecer ambas as opções para diferentes necessidades.

## ⚠️ Limitações Conhecidas

1. **Performance**: Para volumes muito altos, considerar cache mais agressivo ou processamento sempre assíncrono
2. **Rate Limiting**: Configurado para 100 req/h (síncrono) e 50 req/h (assíncrono) - ajustar conforme necessidade

## 🔒 Segurança e Rate Limiting

- **Rate Limiting**: Implementado via `django-ratelimit`
  - Cálculo síncrono: 100 requisições/hora por IP
  - Cálculo assíncrono: 50 requisições/hora por IP
  - Retorna HTTP 429 quando excedido

- **Proteção Brute Force**: `django-axes` configurado
- **Validação de Entrada**: Múltiplas camadas (Serializer + Rules Engine)

## 📞 Suporte

Para dúvidas ou problemas, consulte:
- Logs: `docker compose logs -f`
- Admin Django: http://localhost:8000/admin
- Documentação das regras: `app/rules/reversibility_rules.py`

---

**Desenvolvido seguindo as especificações do desafio técnico Keltech**
