@echo off
REM Backup database gold_dwh dengan pg_dump (format custom, bisa dipulihkan dengan pg_restore).
REM Password dibaca dari file .env (tidak ditulis di sini).
REM Ubah PGBIN bila versi/lokasi PostgreSQL berbeda.
set "PGBIN=C:\Program Files\PostgreSQL\17\bin"

cd /d "%~dp0"
if not exist backup mkdir backup
for /f "usebackq tokens=1,* delims==" %%a in (".env") do (
  if /i "%%a"=="PGPASSWORD" set "PGPASSWORD=%%b"
  if /i "%%a"=="PGUSER" set "PGUSER_ENV=%%b"
  if /i "%%a"=="PGDATABASE" set "PGDB_ENV=%%b"
)
if "%PGUSER_ENV%"=="" set "PGUSER_ENV=postgres"
if "%PGDB_ENV%"=="" set "PGDB_ENV=gold_dwh"
for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmm"') do set "STAMP=%%i"

"%PGBIN%\pg_dump.exe" -h localhost -p 5432 -U %PGUSER_ENV% -Fc -f "backup\%PGDB_ENV%_%STAMP%.dump" %PGDB_ENV%
if errorlevel 1 (
  echo Backup GAGAL. Cek PGBIN, password di .env, dan apakah PostgreSQL berjalan.
  exit /b 1
)
echo Backup selesai: backup\%PGDB_ENV%_%STAMP%.dump
REM Pemulihan:  "%PGBIN%\pg_restore.exe" -h localhost -U postgres -d gold_dwh --clean --if-exists backup\NAMA_FILE.dump
REM Retensi: hapus file backup yang lebih lama dari 30 hari (aktifkan baris berikut bila perlu)
REM forfiles /p backup /m *.dump /d -30 /c "cmd /c del @path"
exit /b 0
