# 📖 Acesso ao Swagger/OpenAPI

## URLs Disponíveis

### Swagger UI (Interface Interativa)
**URL**: http://localhost:8000/api/docs/

Esta é a interface principal para testar os endpoints da API. Você pode:
- Ver todos os endpoints disponíveis
- Testar requisições diretamente no navegador
- Ver exemplos de requisição e resposta
- Executar chamadas POST, GET, etc.

### ReDoc (Documentação Alternativa)
**URL**: http://localhost:8000/api/redoc/

Interface alternativa de documentação com visual mais limpo e focado em leitura.

### Schema OpenAPI (JSON/YAML)
**URL**: http://localhost:8000/api/schema/

Retorna o schema OpenAPI em formato JSON ou YAML (dependendo do Accept header).

## Como Usar o Swagger

1. **Acesse**: http://localhost:8000/api/docs/
2. **Explore os Endpoints**:
   - **Reversibility**: Endpoints para cálculo de reversibilidade
   - **Health**: Health check da aplicação

3. **Teste um Endpoint**:
   - Clique em um endpoint (ex: `POST /api/v1/reversibility/calculate`)
   - Clique em "Try it out"
   - Preencha o JSON de exemplo ou edite conforme necessário
   - Clique em "Execute"
   - Veja a resposta abaixo

## Exemplo de Requisição no Swagger

### POST /api/v1/reversibility/calculate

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

## Endpoints Disponíveis

### Reversibility
- `POST /api/v1/reversibility/calculate` - Cálculo síncrono
- `POST /api/v1/reversibility/calculate-async` - Cálculo assíncrono (retorna task_id)
- `GET /api/v1/reversibility/tasks/{task_id}` - Consultar status de tarefa assíncrona
- `GET /api/v1/reversibility/calculations` - Listar cálculos
- `GET /api/v1/reversibility/calculations/{id}` - Detalhes de um cálculo
- `GET /api/v1/reversibility/parameters` - Listar parâmetros

### Health
- `GET /health/` - Health check

## Dicas

- Use o botão "Authorize" se a API exigir autenticação (não necessário no momento)
- Os exemplos já estão pré-preenchidos, mas você pode editá-los
- A resposta mostra o código HTTP, headers e body completo
- Use o ReDoc para uma visualização mais limpa da documentação
