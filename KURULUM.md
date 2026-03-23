# Kargo Rota Planlama Sistemi - Kurulum Kılavuzu

## Gereksinimler

- Python 3.8 veya üzeri
- PostgreSQL 12 veya üzeri
- pip (Python paket yöneticisi)

## Kurulum Adımları

### 1. PostgreSQL Kurulumu ve Veritabanı Oluşturma

Windows için:
```powershell
# PostgreSQL'i https://www.postgresql.org/download/windows/ adresinden indirin ve kurun

# PostgreSQL servisini başlatın
# PgAdmin veya komut satırından veritabanı oluşturun
psql -U postgres
CREATE DATABASE kargo_db;
\q
```

### 2. Projeyi Klonlama / İndirme

Projenin bulunduğu dizine gidin:
```powershell
cd C:\kargo-rota-planlama
```

### 3. Sanal Ortam Oluşturma (Önerilen)

```powershell
# Sanal ortam oluştur
python -m venv venv

# Sanal ortamı aktifleştir
.\venv\Scripts\Activate.ps1

# PowerShell execution policy hatası alırsanız:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### 4. Bağımlılıkları Yükleme

```powershell
pip install -r requirements.txt
```

### 5. Ortam Değişkenlerini Ayarlama

`.env.example` dosyasını `.env` olarak kopyalayın:
```powershell
Copy-Item .env.example .env
```

`.env` dosyasını düzenleyin ve PostgreSQL bilgilerinizi girin:
```
DATABASE_URL=postgresql://postgres:your_password@localhost:5432/kargo_db
SECRET_KEY=your-secret-key-here
FLASK_ENV=development
FLASK_DEBUG=True
```

### 6. Veritabanını Başlatma

```powershell
python init_db.py
```

Bu komut:
- Tüm tabloları oluşturur
- Kocaeli ilçelerini istasyon olarak ekler
- Kocaeli Üniversitesi'ni hedef istasyon olarak ekler
- 3 varsayılan aracı oluşturur
- Admin ve test kullanıcısı oluşturur

### 7. Uygulamayı Başlatma

```powershell
python app.py
```

Uygulama çalışacak ve şu adreste erişilebilir olacak:
```
http://localhost:5000
```

## Varsayılan Giriş Bilgileri

### Admin Hesabı
- Kullanıcı Adı: `admin`
- Şifre: `admin123`

### Test Kullanıcı Hesabı
- Kullanıcı Adı: `kullanici`
- Şifre: `kullanici123`

## Kullanım

### Kullanıcı İşlemleri

1. **Kayıt Olma**: Ana sayfadan "Kayıt Ol" butonuna tıklayın
2. **Giriş Yapma**: Kullanıcı adı ve şifre ile giriş yapın
3. **Kargo Gönderme**: 
   - Dashboard'dan "Yeni Kargo" butonuna tıklayın
   - İstasyon seçin ve kargo ağırlığını girin
   - Takip numaranız verilecektir
4. **Kargo Takibi**: 
   - Takip numaranız ile kargonuzun durumunu kontrol edin
   - Rota bilgilerini görüntüleyin

### Admin İşlemleri

1. **İstasyon Yönetimi**:
   - "İstasyonlar" menüsünden yeni istasyon ekleyin
   - Mevcut istasyonları aktif/pasif yapın

2. **Rota Planlama**:
   - "Rota Planlama" menüsüne gidin
   - Bekleyen kargoları görüntüleyin
   - Senaryo tipini seçin:
     - **Sınırsız Araç**: Minimum maliyetle kaç araç gerekir?
     - **Belirli Araç - Max Ağırlık**: Mevcut araçlarla max ağırlık
     - **Belirli Araç - Max Sayı**: Mevcut araçlarla max kargo sayısı
   - "Planlamayı Başlat" butonuna tıklayın

3. **Senaryo İnceleme**:
   - "Senaryolar" menüsünden oluşturulan tüm senaryoları görün
   - Detay butonuna tıklayarak:
     - Her aracın rotasını görün
     - Maliyet analizini inceleyin
     - Taşınan kargoları listeleyin

4. **Harita Görünümü**:
   - "Harita" menüsünden tüm istasyonları görün
   - Senaryo seçerek araç rotalarını harita üzerinde görüntüleyin

## Senaryo Tipleri

### 1. Sınırsız Araç (Unlimited Vehicles)
- Minimum maliyetle tüm kargoları taşıyacak optimum araç sayısını hesaplar
- Gerektiğinde araç kiralama yapar
- Her araç en verimli rotayı kullanır

### 2. Belirli Araç - Maksimum Ağırlık
- Sadece mevcut 3 araç kullanılır
- Maksimum toplam ağırlık taşınmaya çalışılır
- Ağır kargolara öncelik verir

### 3. Belirli Araç - Maksimum Sayı
- Sadece mevcut 3 araç kullanılır
- Maksimum kargo sayısı taşınmaya çalışılır
- Hafif kargolara öncelik verir

## Maliyet Hesaplaması

- **Yol Maliyeti**: 1 ₺/km
- **Araç Kiralama**: 200 ₺ (500 kg kapasiteli)
- **Toplam Maliyet**: Yol Maliyeti + Kiralama Maliyeti

## Araç Kapasiteleri

1. **Araç 1**: 500 kg
2. **Araç 2**: 750 kg
3. **Araç 3**: 1000 kg

## Kocaeli İstasyonları

Sistem başlangıçta şu istasyonları içerir:
- Başiskele
- Çayırova
- Darıca
- Derince
- Dilovası
- Gebze
- Gölcük
- Kandıra
- Karamürsel
- Kartepe
- Körfez
- İzmit
- Kocaeli Üniversitesi (Hedef)

## Sorun Giderme

### PostgreSQL Bağlantı Hatası
```
SQLALCHEMY_DATABASE_URI kontrol edin
PostgreSQL servisinin çalıştığından emin olun
Veritabanı adı, kullanıcı adı ve şifresini doğrulayın
```

### Port Zaten Kullanımda
```powershell
# Farklı port kullanın
python app.py --port 8000
```

veya `app.py` dosyasında port numarasını değiştirin:
```python
app.run(debug=True, host='0.0.0.0', port=8000)
```

### Modül Bulunamadı Hatası
```powershell
pip install -r requirements.txt --upgrade
```

## Geliştirme Notları

- Debug modu varsayılan olarak aktiftir
- Production ortamında `FLASK_DEBUG=False` ve güçlü `SECRET_KEY` kullanın
- PostgreSQL kullanıcı şifrenizi güvenli tutun
- Parametreleri `config.py` dosyasından değiştirebilirsiniz

## Destek

Sorularınız için proje dokümantasyonunu inceleyin veya geliştirici ile iletişime geçin.
