@echo off
REM Script de inicialização rápida do projeto (Windows)

echo 🚀 Iniciando Calculadora de Reversibilidade...

REM Verifica se o arquivo .env existe
if not exist .env (
    echo 📝 Criando arquivo .env a partir do .env.example...
    copy .env.example .env
    echo ⚠️  IMPORTANTE: Edite o arquivo .env e configure SECRET_KEY antes de continuar!
    pause
    exit /b 1
)

REM Sobe os containers
echo 🐳 Subindo containers Docker...
docker compose up -d

REM Aguarda os serviços ficarem prontos
echo ⏳ Aguardando serviços ficarem prontos...
timeout /t 10 /nobreak >nul

REM Executa migrações
echo 📊 Executando migrações...
docker compose exec -T web python manage.py migrate

REM Carrega regras da planilha
echo 📋 Processando planilha Excel...
docker compose exec -T web python manage.py load_excel_rules --file "REVERSIBILITY EXEMPLO.xlsx" || echo ⚠️  Planilha não encontrada ou erro ao processar. Execute manualmente depois.

echo.
echo ✅ Projeto iniciado com sucesso!
echo.
echo 📍 Acessos:
echo    - API: http://localhost:8000
echo    - Admin: http://localhost:8000/admin
echo    - Health: http://localhost:8000/health/
echo    - Mailpit: http://localhost:8025
echo.
echo 📚 Para criar um superusuário:
echo    docker compose exec web python manage.py createsuperuser
echo.
echo 📖 Consulte o README.md para mais informações
pause
