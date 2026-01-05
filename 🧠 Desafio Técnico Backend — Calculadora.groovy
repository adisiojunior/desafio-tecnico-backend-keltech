🧠 Desafio Técnico Backend — Calculadora de Reversibilidade
🎯 Objetivo
Desenvolver uma API backend responsável por calcular reversibilidade com base em uma planilha de referência fornecida, respeitando regras de negócio, estrutura escalável e boas práticas de engenharia.
O foco principal é:
Backend


Arquitetura


Clareza das regras de negócio


Qualidade do código


Capacidade de entrega em curto prazo



⏱ Prazo de Entrega
🕛 Até o final do dia de hoje

📦 Entregáveis Obrigatórios
Repositório Git (GitHub, GitLab ou similar)


Aplicação 100% dockerizada


Inicialização da aplicação com um único comando, por exemplo:

 docker compose up -d
 Pode utilizar scripts auxiliares (bash/SSH), se desejar



API funcional


README claro com instruções



⭐ Entregáveis Extras (Diferencial)
Documentação das regras de negócio


Diagramas simples (opcional)


Testes automatizados


Comentários explicando decisões técnicas



🧩 Contexto do Negócio
Você deverá desenvolver uma Calculadora de Reversibilidade, cuja lógica deve ser derivada exclusivamente da planilha fornecida:
📎 Arquivo: REVERSIBILITY EXEMPLO.xlsx
A planilha define:
Parâmetros de entrada


Fórmulas


Condições


Regras de cálculo


Cenários de reversibilidade


⚠️ Importante:
 Não existe documentação pronta das regras.
 O objetivo é avaliar sua capacidade de:
Ler a planilha


Interpretar o negócio


Traduzir regras para código


Documentar essas regras



🧮 Funcionalidade Principal
A API deve:
Receber dados de entrada via API (JSON)


Processar os dados com base nas regras da planilha


Retornar:


Resultado do cálculo de reversibilidade


Detalhamento do cálculo (se aplicável)


Exemplo de Endpoint (sugestão)
POST /api/v1/reversibility/calculate

{
  "parametro_a": 100,
  "parametro_b": 5,
  "data_operacao": "2026-01-05"
}

{
  "resultado": 42.75,
  "reversivel": true,
  "detalhes": {
    "regra_aplicada": "Regra X",
    "formula": "(A * B) / Y"
  }
}

O formato final fica a seu critério, desde que seja bem documentado.

🏗 Tecnologias Obrigatórias
🔧 Backend
Python 3.12+


Django 5.2.1


Django REST Framework (implícito / recomendado)



🗄 Banco de Dados
PostgreSQL 16 (principal)


SQLite3 como alternativa de desenvolvimento


Controlado por variável de ambiente:

 USE_SQLITE=true



⚡ Cache e Sessões
Redis 7


django-redis


Cache configurado corretamente no Django



🔄 Processamento Assíncrono
Huey 2.5.3


Backend Redis (PriorityRedisHuey)


Uso mínimo esperado:


Ex: processamento assíncrono do cálculo


Ou geração de relatório / log



🌐 Servidores
Gunicorn (WSGI)


Uvicorn (ASGI)


uvloop, httptools, websockets



🔐 Segurança e Observabilidade
django-axes (proteção contra brute force)


sentry-sdk (configurável via ENV)



📄 Processamento de Arquivos
Leitura da planilha Excel


(Extra) Geração de PDF com:


WeasyPrint



🧰 Infraestrutura (Docker)
Obrigatório:
PostgreSQL 16 (Alpine)


Redis 7 (Alpine)


Mailpit (ambiente dev)


Docker Compose bem organizado



🧱 Estrutura da Aplicação
Estrutura esperada (sugestão):
project/
├── app/
├── portscope/
│   ├── models/
│   ├── services/
│   ├── rules/
│   ├── tasks/
│   └── api/
├── user/
├── docker/
├── compose.yaml
├── .env.example
└── README.md


📐 Arquitetura e Padrões Esperados
Django ORM


Managers customizados


Services para regras de negócio


Tasks assíncronas com Huey


Uso consciente de Signals


Separação clara entre:


API


Regra de negócio


Infraestrutura



🧪 Testes (Opcional, mas Valorizado)
Testes unitários das regras de cálculo


Testes de API



📘 README (Obrigatório)
O README deve conter:
Visão geral da solução


Como subir o projeto


Variáveis de ambiente


Decisões arquiteturais


Explicação das regras de reversibilidade


Limitações conhecidas



🏁 Critérios de Avaliação
Critério
Peso
Clareza das regras de negócio
⭐⭐⭐⭐⭐
Organização do código
⭐⭐⭐⭐⭐
Arquitetura
⭐⭐⭐⭐
Uso correto do Django
⭐⭐⭐⭐
Dockerização
⭐⭐⭐⭐
Documentação
⭐⭐⭐⭐
Extras
⭐⭐⭐


🧠 Observação Final
Este desafio não avalia apenas código, mas:
Capacidade de entendimento de negócio


Tomada de decisão técnica


Comunicação


Maturidade como backend engineer



