@echo off
chcp 65001 >nul
cd /d "%~dp0"

set "SUPABASE_URL=https://bwbbchtyrjuapmgffwnb.supabase.co"
set "SUPABASE_ANON_KEY=sb_publishable_QN5a5daGNsZSsj8jG7kUTA_RA3osyNZ"
set "SUPABASE_SERVICE_ROLE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImJ3YmJjaHR5cmp1YXBtZ2Zmd25iIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc5NTE0MzUxMSwiZXhwIjoyMTEwNzE5NTExfQ.EhCauKKKA_IMri8A5zeKzybKzY6T41rnuelCNdFOTBk"

set "DATAPORT_SUPABASE_URL=https://ogopbpmxpxjzvzktxder.supabase.co"
set "DATAPORT_SUPABASE_SERVICE_ROLE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9nb3BicG14cHhqenZ6a3R4ZGVyIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc5NDk5MDMyNywiZXhwIjoyMTEwNTY2MzI3fQ.ZTnJM54ZZlhBXiwVxqU8j1xt-vH6j-taUWX3ovLUpHc"

python sync_script.py
if errorlevel 1 (
  echo.
  echo [ПОМИЛКА] Якщо "python" не знайдено, спробуйте "py sync_script.py".
)
pause