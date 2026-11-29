# Starts the Telegram bot (/btc + H1/H4 signals) hidden, with logs in logs\. Used by the Windows Task Scheduler task
# "bottrade-bot" (runs at logon). Telegram token and chat id come from the user environment variables (setx).
# Does nothing if a bot is already running (two bots would both poll Telegram and answer /btc twice).
$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
$running = Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -like "*bot.py loop*" }
if ($running) { exit 0 }
New-Item -ItemType Directory -Force (Join-Path $dir "logs") | Out-Null
Start-Process -FilePath "C:\Users\mbban\AppData\Local\Programs\Python\Python311\python.exe" `
    -ArgumentList "-u", "bot.py", "loop" -WorkingDirectory $dir -WindowStyle Hidden `
    -RedirectStandardOutput (Join-Path $dir "logs\bot.out.log") -RedirectStandardError (Join-Path $dir "logs\bot.err.log")
# The bot's loop logs and survives its own errors; the task only has to start it once per logon.
