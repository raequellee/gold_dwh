@echo off
REM Menjalankan ETL Toko Emas Nusantara (Extract -> Transform -> Load -> Validasi).
REM Cocok dipanggil dari Windows Task Scheduler. Aman untuk folder yang mengandung spasi.
REM Ganti PY dengan hasil perintah:  where python   (salin baris pertama, tetap pakai tanda kutip)
set "PY=C:\Users\LENOVO\AppData\Local\Programs\Python\Python313\python.exe"

cd /d "%~dp0"
if not exist logs mkdir logs
echo [%date% %time%] mulai ETL >> logs\scheduler.log
"%PY%" run_etl.py >> logs\scheduler.log 2>&1
echo [%date% %time%] selesai, kode keluar %errorlevel% >> logs\scheduler.log
exit /b %errorlevel%
