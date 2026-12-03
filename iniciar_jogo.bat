@echo off
REM Abre o jogo Caminho das Cinzas. Basta dar dois cliques neste arquivo.
REM 1a vez: cria o ambiente e instala o pygame-ce (pode levar 1 ou 2 minutos).
REM Depois: so abre o jogo.
setlocal
cd /d "%~dp0"
title Caminho das Cinzas

python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
if errorlevel 1 (
    echo.
    echo [ERRO] Python 3.10 ou mais novo nao encontrado.
    echo Instale em https://www.python.org/downloads/ e marque "Add python.exe to PATH".
    goto fim
)

if not exist ".venv\Scripts\python.exe" (
    echo Criando o ambiente virtual .venv ...
    python -m venv .venv || goto erro
)

if not exist ".venv\instalado.ok" (
    echo Instalando o pygame-ce ...
    ".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r requirements.txt || goto erro
    echo ok> ".venv\instalado.ok"
)

echo Abrindo o jogo... (para sair, feche a janela do jogo)
".venv\Scripts\python.exe" main.py || goto erro
goto :eof

:erro
echo.
echo [ERRO] Algo deu errado no passo acima.
echo Se a mensagem fala em "Long Path" ou "No such file or directory", mova a pasta do projeto
echo para um caminho curto (ex.: C:\projetos\caminho-das-cinzas), apague a pasta .venv e rode de novo.

:fim
echo.
pause
