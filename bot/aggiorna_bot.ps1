# Ricostruisce e riavvia il bot con il codice e il .env attuali.
# Uso: tasto destro -> Esegui con PowerShell, oppure da PowerShell: .\aggiorna_bot.ps1
Set-Location $PSScriptRoot
docker compose build --no-cache
docker compose up -d --force-recreate
Start-Sleep -Seconds 5
docker compose logs --tail 5
