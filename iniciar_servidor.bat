@echo off
REM ==========================================
REM Bingo Pirámide 777 - Servicio Windows
REM Ejecuta el servidor de forma persistente
REM ==========================================

cd /d \"C:\\Users\\sa\\Desktop\\bingopiramide777\"

REM Cargar variables de entorno desde .env
for /f \"tokens=1,2 delims==\" %%A in (.env) do (
    if not \"%%A\"==\"\" if not \"%%A\"=="#" set \"%%A=%%B\"
)

REM Iniciar servidor Python
python -m web.servidor

pause