# Kargo Rota Planlama Sistemi - Hızlı Başlangıç

Write-Host "====================================" -ForegroundColor Cyan
Write-Host "Kargo Rota Planlama Sistemi" -ForegroundColor Cyan
Write-Host "====================================" -ForegroundColor Cyan
Write-Host ""

# Check Python installation
Write-Host "[0/5] Python kontrolü..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    Write-Host "Python bulundu: $pythonVersion" -ForegroundColor Green
    Write-Host ""
} catch {
    Write-Host "HATA: Python bulunamadı! Lütfen Python 3.8+ yükleyin." -ForegroundColor Red
    exit 1
}

# Create virtual environment
if (!(Test-Path "venv")) {
    Write-Host "[1/5] Sanal ortam oluşturuluyor..." -ForegroundColor Yellow
    python -m venv venv
    Write-Host "Sanal ortam oluşturuldu." -ForegroundColor Green
    Write-Host ""
} else {
    Write-Host "[1/5] Sanal ortam mevcut." -ForegroundColor Green
    Write-Host ""
}

# Activate virtual environment
Write-Host "[2/5] Sanal ortam aktifleştiriliyor..." -ForegroundColor Yellow
& ".\venv\Scripts\Activate.ps1"
Write-Host "Sanal ortam aktif." -ForegroundColor Green
Write-Host ""

# Install requirements
Write-Host "[3/5] Bağımlılıklar yükleniyor..." -ForegroundColor Yellow
pip install -r requirements.txt --quiet --disable-pip-version-check
Write-Host "Bağımlılıklar yüklendi." -ForegroundColor Green
Write-Host ""

# Check .env file
if (!(Test-Path ".env")) {
    Write-Host "[4/5] .env dosyası oluşturuluyor..." -ForegroundColor Yellow
    Copy-Item .env.example .env
    Write-Host "UYARI: Lütfen .env dosyasını düzenleyin ve PostgreSQL bilgilerinizi girin!" -ForegroundColor Red
    Write-Host ""
    Write-Host ".env dosyasını düzenledikten sonra devam etmek için bir tuşa basın..." -ForegroundColor Yellow
    $null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
} else {
    Write-Host "[4/5] .env dosyası mevcut." -ForegroundColor Green
    Write-Host ""
}

# Initialize database
Write-Host "[5/5] Veritabanı kontrol ediliyor..." -ForegroundColor Yellow
try {
    python -c "from app import create_app; from models import db; app = create_app(); app.app_context().push(); db.create_all(); print('Veritabanı hazır!')" 2>&1 | Out-Null
    Write-Host "Veritabanı hazır!" -ForegroundColor Green
} catch {
    Write-Host ""
    Write-Host "Veritabanı başlatılamıyor. Lütfen:" -ForegroundColor Red
    Write-Host "1. PostgreSQL servisinin çalıştığından emin olun" -ForegroundColor Yellow
    Write-Host "2. .env dosyasındaki DATABASE_URL'i kontrol edin" -ForegroundColor Yellow
    Write-Host "3. 'python init_db.py' komutunu çalıştırın" -ForegroundColor Yellow
    Write-Host ""
    exit 1
}
Write-Host ""

Write-Host "====================================" -ForegroundColor Cyan
Write-Host "Başlatma tamamlandı!" -ForegroundColor Green
Write-Host "Uygulama başlatılıyor..." -ForegroundColor Cyan
Write-Host "====================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Uygulama: http://localhost:5000" -ForegroundColor Green
Write-Host ""
Write-Host "Admin Giriş:" -ForegroundColor Yellow
Write-Host "  Kullanıcı Adı: admin" -ForegroundColor White
Write-Host "  Şifre: admin123" -ForegroundColor White
Write-Host ""
Write-Host "Durdurmak için Ctrl+C basın" -ForegroundColor Yellow
Write-Host ""

# Start the application
python app.py
