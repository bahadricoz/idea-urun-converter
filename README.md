# Ideasoft → ikas Dönüştürücü

Ideasoft ürün dışa aktarım dosyasını ikas e-ticaret platformunun ürün içe aktarım formatına dönüştüren Python Streamlit uygulaması.

## 🚀 Kurulum

### Gereksinimler

- Python 3.8 veya üzeri
- pip (Python paket yöneticisi)

### Adımlar

1. **Bağımlılıkları yükleyin:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Uygulamayı çalıştırın:**
   ```bash
   streamlit run app.py
   ```

3. **Tarayıcıda açın:**
   Uygulama otomatik olarak `http://localhost:8501` adresinde açılacaktır.

## 📋 Kullanım

### 1. Ideasoft'tan Dosya Dışa Aktarma

- Ideasoft yönetim panelinizde **Entegrasyonlar > Idea Output Çıktı Sistemi** bölümüne gidin
- "Standart IdeaOutput Katalog Çıktısı v3 (EXCEL)" seçeneğini kullanarak dosyayı indirin

### 2. Dosya Yükleme ve Dönüştürme

1. Uygulamada "Ideasoft dışa aktarım dosyasını yükleyin" alanına tıklayın
2. İndirdiğiniz Excel veya CSV dosyasını seçin
3. "Dönüştür" butonuna tıklayın
4. Sonuçları önizleyin
5. CSV veya Excel formatında indirin

### 3. ikas'a Yükleme

- ikas yönetim panelinizde **Ürünler > Toplu İçe Aktarım** bölümünden indirdiğiniz dosyayı yükleyin

## 🔄 Dönüşüm Kuralları

### Ana Satır (Vitrin) Kuralları

- **İsim:** Ürünün ilk satırındaki (ana satır) Label/Ürün Adı sütunundan alınır
- **Barkod Listesi:** Ürünün ilk satırındaki barkod/stok kodu bilgisinden alınır
- **Satır Yapısı:** Ideasoft'ta 1 ana + N varyant satırı varsa, ikas çıktısı sadece N varyant satırından oluşur

### Varyant Kuralları

- **Varyant Tip ve Değer:** Ideasoft'taki varyant sütunları (Renk, Beden, vb.) otomatik tespit edilir ve ikas formatına dönüştürülür
- **Varyant Tip Tekrarı:** Her varyant satırında varyant tip ve değer bilgileri tekrarlanır
- **Grup ID:** Varyantlı ürünlerde otomatik oluşturulur, basit ürünlerde boş kalır

### Görsel İşleme

- Ürüne ait tüm satırlardaki görsel URL'leri toplanır
- Noktalı virgül (;) ile birleştirilir
- Aynı ürün grubundaki tüm satırlarda aynı görsel listesi tekrarlanır

### Diğer Özellikler

- **Slug:** Ürün adından otomatik oluşturulur (Türkçe karakterler dönüştürülür)
- **Satış Kanalı:** Varsayılan olarak "VISIBLE" değeri atanır
- **Varyant Aktiflik:** Boş bırakılır (ikas kurallarına uygun)

## 📊 Desteklenen Sütunlar

### Ideasoft Giriş Formatı (Otomatik Tespit)

Uygulama aşağıdaki sütun isimlerini otomatik olarak tespit eder:

- **Ürün Adı:** Label, Ürün Adı, Product Name, İsim, Name, Başlık, Title
- **Barkod:** Barkod, Barcode, Stok Kodu, Stock Code, SKU
- **Fiyat:** Fiyat, Price, Satış Fiyatı, Sale Price, Fiyat 1, Price 1
- **İndirimli Fiyat:** İndirimli Fiyat, Discounted Price, Fiyat 2, Price 2, Kampanya Fiyatı
- **Stok:** Stok, Stock, Stok Adedi, Stock Quantity, Miktar, Quantity
- **KDV:** KDV, VAT, KDV Oranı, VAT Rate, Vergi, Tax
- **Açıklama:** Açıklama, Description, Ürün Açıklaması, Product Description
- **Kategori:** Kategori, Category, Kategoriler, Categories
- **Marka:** Marka, Brand, Üretici, Manufacturer
- **Etiketler:** Etiket, Tag, Etiketler, Tags
- **Varyantlar:** Renk, Color, Beden, Size, Ebat, Dimension, Varyant, Variant
- **Görseller:** Resim, Image, Görsel, Foto, Photo, URL

### ikas Çıkış Formatı

- İsim
- Slug
- Barkod Listesi
- Barkod
- Ürün Grup ID
- Varyant ID
- Varyant Tip 1, Varyant Değer 1
- Varyant Tip 2, Varyant Değer 2
- Varyant Tip 3, Varyant Değer 3
- Satış Fiyatı
- İndirimli Fiyatı
- Stok Adedi
- KDV Oranı
- Açıklama
- Kategoriler
- Marka
- Etiketler
- Resim URL
- Satış Kanalı:belix
- Varyant Aktiflik

## ⚠️ Önemli Notlar

1. **Ana Satır Tespiti:** Uygulama, Ideasoft dosyasındaki ana satırları otomatik tespit etmeye çalışır. Eğer ana satırlar doğru tespit edilmezse, dosya yapısını kontrol edin.

2. **Varyant Tespiti:** Varyant sütunları otomatik tespit edilir. Eğer varyantlar doğru eşleşmezse, sütun isimlerini kontrol edin.

3. **Görsel URL'leri:** Görsel URL'leri noktalı virgül (;) ile ayrılmış olmalıdır.

4. **Dosya Formatı:** Excel (.xlsx, .xls) ve CSV dosyaları desteklenir.

## 🐛 Sorun Giderme

### Dosya yüklenmiyor
- Dosya formatının Excel veya CSV olduğundan emin olun
- Dosya boyutunun çok büyük olmadığından emin olun

### Dönüşüm hatası
- Ideasoft dosyasının standart formatında olduğundan emin olun
- Sütun başlıklarının doğru olduğunu kontrol edin
- Hata mesajını inceleyin ve gerekirse dosya yapısını düzenleyin

### Varyantlar doğru eşleşmiyor
- Varyant sütun isimlerinin standart isimlerle uyumlu olduğundan emin olun
- Gerekirse Ideasoft dosyasındaki sütun isimlerini düzenleyin

## 📝 Lisans

Bu proje özel kullanım için geliştirilmiştir.

## 🤝 Katkıda Bulunma

Sorun bildirimi veya öneriler için lütfen iletişime geçin.

