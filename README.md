# Kargo Rota Planlama Sistemi

Kocaeli ilçelerinden Kocaeli Üniversitesi'ne gelen kargo araçları için yük ve rota planlama web uygulaması.

## Özellikler

### Kullanıcı Paneli
- Kargo gönderimi için istasyon seçimi
- Kargo takip sistemi
- Araç güzergah bilgilerini görüntüleme

### Yönetici Paneli
- Yeni istasyon ekleme/düzenleme
- Rota planlaması yapma
- Tüm araçların rota bilgilerini harita üzerinde görüntüleme
- Maliyet analizi ve raporlama
- Senaryo bazlı özet tablo/grafik oluşturma

## Teknik Özellikler

- **Backend**: Flask (Python)
- **Veritabanı**: PostgreSQL
- **Frontend**: HTML, CSS, JavaScript
- **Harita**: Leaflet.js
- **Rota Optimizasyonu**: Custom VRP (Vehicle Routing Problem) algoritması

## Kocaeli İlçeleri
- Başiskele, Çayırova, Darıca, Derince, Dilovası, Gebze
- Gölcük, Kandıra, Karamürsel, Kartepe, Körfez, İzmit

## Araç Bilgileri

### Mevcut Araçlar (3 adet)
- Araç 1: 500 kg kapasite
- Araç 2: 750 kg kapasite  
- Araç 3: 1000 kg kapasite

### Kiralama
- Kiralama maliyeti: 200 birim
- Kiralanan araç kapasitesi: 500 kg

## Maliyet Parametreleri
- Yol maliyeti: 1 birim/km
- Araç kiralama: 200 birim

## Kurulum

### Gereksinimler
```bash
pip install -r requirements.txt
```

### Veritabanı Kurulumu
```bash
# PostgreSQL veritabanı oluştur
createdb kargo_db

# Tabloları oluştur
python init_db.py
```

### Uygulamayı Başlatma
```bash
python app.py
```

Uygulama http://localhost:5000 adresinde çalışacaktır.

## Kullanım

1. Admin paneline giriş yapın (varsayılan: admin/admin123)
2. İstasyonları ve araçları kontrol edin
3. Kullanıcılar kargo gönderimi yapabilir
4. Admin rota planlaması yapabilir
5. Harita üzerinde rotaları görüntüleyin

## Problemler

### 1. Sınırsız Sayıda Araç Problemi
Minimum maliyetle kaç araç ile taşıma işlemleri tamamlanabilir?

### 2. Belirli Sayıda Kargo Aracı
- Minimum maliyet maksimum kargo ile araçların güzergahları nasıl olmalıdır?
- Hangi kargolar kabul edilmelidir?
