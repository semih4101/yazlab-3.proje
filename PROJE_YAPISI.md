# Proje Dizin Yapısı

```
kargo-rota-planlama/
│
├── app.py                      # Ana uygulama dosyası
├── config.py                   # Konfigürasyon ayarları
├── models.py                   # Veritabanı modelleri
├── route_optimizer.py          # Rota optimizasyon algoritmaları
├── init_db.py                  # Veritabanı başlatma scripti
├── test_api.py                 # API test scripti
│
├── routes/                     # Route handlers
│   ├── auth.py                # Kimlik doğrulama
│   ├── admin.py               # Admin paneli
│   ├── user.py                # Kullanıcı paneli
│   └── api.py                 # REST API
│
├── templates/                  # HTML şablonları
│   ├── base.html              # Ana şablon
│   ├── auth/
│   │   ├── login.html
│   │   └── register.html
│   ├── admin/
│   │   ├── dashboard.html
│   │   ├── stations.html
│   │   ├── vehicles.html
│   │   ├── shipments.html
│   │   ├── route_planning.html
│   │   ├── scenarios.html
│   │   ├── scenario_detail.html
│   │   └── map.html
│   └── user/
│       ├── dashboard.html
│       ├── new_shipment.html
│       ├── track.html
│       └── my_shipments.html
│
├── requirements.txt            # Python bağımlılıkları
├── .env.example               # Örnek ortam değişkenleri
├── .gitignore                 # Git ignore dosyası
├── README.md                  # Proje açıklaması
├── KURULUM.md                 # Kurulum kılavuzu
├── TEST_SCENARIOS.md          # Test senaryoları
├── start.bat                  # Windows başlatma scripti
└── start.ps1                  # PowerShell başlatma scripti
```

## Dosya Açıklamaları

### Backend Dosyaları

**app.py**
- Flask uygulamasının ana dosyası
- Blueprint'leri kaydetme
- Ana route tanımları

**models.py**
- SQLAlchemy ORM modelleri
- User, Station, Vehicle, Shipment, Route, Scenario, DistanceMatrix

**route_optimizer.py**
- VRP (Vehicle Routing Problem) çözüm algoritmaları
- Nearest Neighbor algoritması
- Dijkstra shortest path
- 3 farklı optimizasyon stratejisi

**config.py**
- Uygulama konfigürasyonu
- İlçe koordinatları
- Araç ve maliyet parametreleri

### Route Handlers

**routes/auth.py**
- Kullanıcı kayıt
- Giriş/Çıkış işlemleri

**routes/admin.py**
- Admin dashboard
- İstasyon yönetimi
- Araç yönetimi
- Rota planlama
- Senaryo görüntüleme

**routes/user.py**
- Kullanıcı dashboard
- Kargo gönderimi
- Kargo takibi

**routes/api.py**
- REST API endpoints
- JSON response'lar
- Rota planlama API

### Template Dosyaları

**base.html**
- Ana layout
- Bootstrap 5
- Leaflet.js entegrasyonu
- Sidebar navigasyon

**admin/*** 
- Admin paneli sayfaları
- Harita görünümü
- Senaryo detayları

**user/***
- Kullanıcı paneli sayfaları
- Kargo gönderimi formu
- Takip sayfası

## Veritabanı Şeması

### users
- Kullanıcı bilgileri
- Admin/normal kullanıcı ayrımı

### stations
- İstasyon konumları
- Latitude/Longitude

### vehicles
- Araç kapasiteleri
- Kiralama bilgileri

### shipments
- Kargo bilgileri
- Durum takibi
- Route ilişkisi

### routes
- Araç rotaları
- Mesafe ve maliyet
- Path koordinatları

### scenarios
- Planlama senaryoları
- Toplam istatistikler

### distance_matrix
- İstasyonlar arası mesafeler
- Path koordinatları (cache)

## Algoritma Detayları

### 1. Sınırsız Araç Optimizasyonu
```python
- Nearest Neighbor ile rota oluştur
- Araç kapasitesi doldukça yeni araç ekle
- Gerekirse araç kirala
- Toplam maliyeti minimize et
```

### 2. Belirli Araç - Max Ağırlık
```python
- Kargoları ağırlığa göre sırala (ağırdan hafife)
- Best-fit algoritması ile araçlara dağıt
- Maksimum ağırlık taşınsın
```

### 3. Belirli Araç - Max Sayı
```python
- Kargoları ağırlığa göre sırala (hafiften ağıra)
- Worst-fit algoritması ile araçlara dağıt
- Maksimum sayıda kargo taşınsın
```

## API Endpoints

```
GET  /api/stations                    # Tüm istasyonlar
GET  /api/stations/<id>               # Belirli istasyon
GET  /api/vehicles                    # Tüm araçlar
GET  /api/shipments/pending           # Bekleyen kargolar (admin)
POST /api/plan-routes                 # Rota planlaması (admin)
GET  /api/scenarios                   # Tüm senaryolar
GET  /api/scenarios/<id>              # Senaryo detayı
GET  /api/scenarios/<id>/routes       # Senaryo rotaları
GET  /api/routes/<id>                 # Rota detayı
GET  /api/stats                       # İstatistikler (admin)
```

## Özellikler

✅ Kullanıcı kayıt ve giriş sistemi
✅ Admin ve kullanıcı panelleri
✅ Kargo gönderimi ve takibi
✅ 3 farklı rota optimizasyon stratejisi
✅ Harita üzerinde görselleştirme
✅ Mesafe cache sistemi
✅ Maliyet analizi ve raporlama
✅ Responsive tasarım
✅ PostgreSQL veritabanı
✅ RESTful API

## Teknolojiler

**Backend:**
- Python 3.8+
- Flask 3.0
- SQLAlchemy
- PostgreSQL
- NumPy & SciPy
- GeoPy

**Frontend:**
- HTML5/CSS3
- Bootstrap 5
- JavaScript (ES6+)
- Leaflet.js
- Chart.js
- Font Awesome

## Güvenlik

- Şifre hashleme (Werkzeug)
- Flask-Login oturum yönetimi
- CSRF koruması
- SQL Injection koruması (ORM)
- Admin route koruması
- Kullanıcı yetkilendirme
