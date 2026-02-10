# --- Configuración Visual Cute ---
Write-Host "🌸 Iniciando tu Asistente Financiero..." -ForegroundColor Magenta
Write-Host "    Por favor espera unos segundos." -ForegroundColor Cyan

# --- Paso 1: Iniciar el servidor Flask en segundo plano ---
# Esto abre una ventana minimizada para que no estorbe, pero siga corriendo.
Start-Process python -ArgumentList "app.py" -WindowStyle Minimized

# --- Paso 2: Esperar un poco a que arranque ---
Start-Sleep -Seconds 3

# --- Paso 3: Abrir el navegador ---
Start-Process "http://127.0.0.1:5000"

Write-Host "✨ ¡Listo! Ya puedes usar la App." -ForegroundColor Green
Write-Host "   (Cierra la ventana de Python minimizada cuando termines)" -ForegroundColor DarkGray