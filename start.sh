#!/bin/bash

# Script de inicialização rápida do projeto

echo "🚀 Iniciando Calculadora de Reversibilidade..."

# Verifica se o arquivo .env existe
if [ ! -f .env ]; then
    echo "📝 Criando arquivo .env a partir do .env.example..."
    cp .env.example .env
    echo "⚠️  IMPORTANTE: Edite o arquivo .env e configure SECRET_KEY antes de continuar!"
    exit 1
fi

# Sobe os containers
echo "🐳 Subindo containers Docker..."
docker compose up -d

# Aguarda os serviços ficarem prontos
echo "⏳ Aguardando serviços ficarem prontos..."
sleep 10

# Executa migrações
echo "📊 Executando migrações..."
docker compose exec -T web python manage.py migrate

# Carrega regras da planilha
echo "📋 Processando planilha Excel..."
docker compose exec -T web python manage.py load_excel_rules --file "REVERSIBILITY EXEMPLO.xlsx" || echo "⚠️  Planilha não encontrada ou erro ao processar. Execute manualmente depois."

echo ""
echo "✅ Projeto iniciado com sucesso!"
echo ""
echo "📍 Acessos:"
echo "   - API: http://localhost:8000"
echo "   - Admin: http://localhost:8000/admin"
echo "   - Health: http://localhost:8000/health/"
echo "   - Mailpit: http://localhost:8025"
echo ""
echo "📚 Para criar um superusuário:"
echo "   docker compose exec web python manage.py createsuperuser"
echo ""
echo "📖 Consulte o README.md para mais informações"
