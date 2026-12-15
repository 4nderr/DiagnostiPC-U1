@echo off
rem Abre DiagnostiPC en Windows con doble clic (sin la ventana negra de consola).
cd /d "%~dp0"
where pyw >nul 2>nul
if %errorlevel%==0 (
    start "" pyw -3 app.py
    exit /b
)
where pythonw >nul 2>nul
if %errorlevel%==0 (
    start "" pythonw app.py
    exit /b
)
echo No se encontro Python en esta computadora.
echo Instale Python 3 desde https://www.python.org/downloads/
echo y marque la casilla "Add python.exe to PATH".
pause
