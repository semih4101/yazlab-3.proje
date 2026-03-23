@echo off
echo ====================================
echo Kargo Rota Planlama Sistemi
echo ====================================
echo.

REM Check if virtual environment exists
if not exist "venv\" (
    echo [1/5] Sanal ortam olusturuluyor...
    python -m venv venv
    echo Sanal ortam olusturuldu.
    echo.
) else (
    echo [1/5] Sanal ortam mevcut.
    echo.
)

REM Activate virtual environment
echo [2/5] Sanal ortam aktifle¸stiriliyor...
call venv\Scripts\activate.bat
echo.

REM Install requirements
echo [3/5] Bagimliliklar yukleniyor...
pip install -r requirements.txt --quiet
echo Bagimliliklar yuklendi.
echo.

REM Check if .env exists
if not exist ".env" (
    echo [4/5] .env dosyasi olusturuluyor...
    copy .env.example .env
    echo UYARI: Lutfen .env dosyasini duzenleyin ve PostgreSQL bilgilerinizi girin!
    echo.
    pause
) else (
    echo [4/5] .env dosyasi mevcut.
    echo.
)

REM Initialize database
echo [5/5] Veritabani kontrol ediliyor...
python -c "from app import create_app; from models import db; app = create_app(); app.app_context().push(); db.create_all(); print('Veritabani hazir!')" 2>nul
if errorlevel 1 (
    echo.
    echo Veritabani baslatilamiyor. Lutfen:
    echo 1. PostgreSQL servisinin calistigindan emin olun
    echo 2. .env dosyasindaki DATABASE_URL'i kontrol edin
    echo 3. "python init_db.py" komutunu calistirin
    echo.
    pause
    exit /b 1
)
echo.

echo ====================================
echo Baslatma tamamlandi!
echo Uygulama baslatiliyor...
echo ====================================
echo.
echo Uygulama: http://localhost:5000
echo.
echo Admin Giris:
echo   Kullanici Adi: admin
echo   Sifre: admin123
echo.
echo Durdurmak icin Ctrl+C basin
echo.

REM Start the application
python app.py
