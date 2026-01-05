# 🚀 Guia de Execução - Calculadora de Reversibilidade

## ✅ Status Atual

**✅ PROJETO FUNCIONANDO!**

- ✅ Containers Docker rodando
- ✅ Migrações aplicadas
- ✅ API respondendo
- ✅ Health check funcionando
- ✅ Cálculos sendo processados

## 📋 Passos para Executar

### 1. Preparar Ambiente

```bash
# Criar arquivo .env (se não existir)
# O arquivo já foi criado automaticamente, mas você pode editá-lo se necessário
```

### 2. Subir os Containers

```bash
docker compose up -d --build
```

### 3. Aguardar Serviços Iniciarem

```bash
# Verificar status
docker compose ps

# Ver logs
docker compose logs -f web
```

### 4. Executar Migrações (se necessário)

```bash
docker compose exec web python manage.py migrate
```

### 5. Testar a API

#### Health Check
```bash
curl http://localhost:8000/health/
```

#### Calcular Reversibilidade (FULL)
```bash
curl -X POST http://localhost:8000/api/v1/reversibility/calculate \
  -H "Content-Type: application/json" \
  -d '{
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
  }'
```

#### Calcular Assíncrono
```bash
curl -X POST http://localhost:8000/api/v1/reversibility/calculate-async \
  -H "Content-Type: application/json" \
  -d '{...mesmo payload...}'
```

#### Consultar Tarefa
```bash
curl http://localhost:8000/api/v1/reversibility/tasks/1
```

## 🔧 Comandos Úteis

### Ver Logs
```bash
# Todos os serviços
docker compose logs -f

# Apenas web
docker compose logs -f web

# Apenas huey
docker compose logs -f huey
```

### Reiniciar Serviços
```bash
# Reiniciar tudo
docker compose restart

# Reiniciar apenas web
docker compose restart web
```

### Parar Tudo
```bash
docker compose down
```

### Parar e Remover Volumes
```bash
docker compose down -v
```

### Executar Comandos Django
```bash
# Criar superusuário
docker compose exec web python manage.py createsuperuser

# Shell Django
docker compose exec web python manage.py shell

# Testes
docker compose exec web python manage.py test
```

## 📊 Endpoints Disponíveis

- `GET /health/` - Health check
- `POST /api/v1/reversibility/calculate` - Cálculo síncrono
- `POST /api/v1/reversibility/calculate-async` - Cálculo assíncrono
- `GET /api/v1/reversibility/tasks/<task_id>` - Status da tarefa
- `GET /api/v1/reversibility/calculations` - Lista cálculos
- `GET /api/v1/reversibility/calculations/<id>` - Detalhes do cálculo
- `GET /api/v1/reversibility/parameters` - Lista parâmetros
- `GET /admin/` - Admin Django

## 🐛 Troubleshooting

### Container não inicia
```bash
# Ver logs
docker compose logs web

# Verificar se banco está pronto
docker compose ps db
```

### Erro de migração
```bash
# Recriar banco (CUIDADO: apaga dados!)
docker compose down -v
docker compose up -d db
docker compose exec web python manage.py migrate
```

### Erro de import circular
✅ **Já corrigido!** O import circular foi resolvido.

### Erro de serialização JSON
✅ **Já corrigido!** Decimals são convertidos para float antes de serializar.

## ✅ Testes Realizados

- ✅ Health check funcionando
- ✅ Cálculo FULL funcionando
- ✅ API retornando resultados corretos
- ✅ Cache funcionando
- ✅ Migrações aplicadas

## 🎯 Próximos Passos

1. Testar todos os scopes (NON_REVERSIBLE, LOAD_ONLY, DISCHARGE_ONLY)
2. Testar validações (counterparty + scope)
3. Testar processamento assíncrono
4. Processar planilha Excel (opcional)

---

**Projeto está funcionando e pronto para uso!** 🎉
