@echo off
echo Starting Commando Networks RAG Bot...
echo.

:: Terminal 1 - Start ngrok
start "ngrok" cmd /k "cd /d C:\Users\bhaiy\Downloads\commando-rag-bot && ngrok http 8001 --domain=armanda-superglorious-ana.ngrok-free.dev"

:: Wait 3 seconds for ngrok to start
timeout /t 3 /nobreak

:: Terminal 2 - Start FastAPI
start "FastAPI" cmd /k "cd /d C:\Users\bhaiy\Downloads\commando-rag-bot && venv\Scripts\activate && python api/main.py"

echo.
echo Both servers starting...
echo ngrok: https://armanda-superglorious-ana.ngrok-free.dev
echo FastAPI: http://localhost:8001
echo.
pause