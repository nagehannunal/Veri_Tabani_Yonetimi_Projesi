# Veri Tabanı Yönetimi Projesi - Restoran Yönetim ve Sipariş Otomasyon Sistemi
Restoran işletmelerindeki masaların, ürün kategorilerinin, menülerin, siparişlerin ve ödeme süreçlerinin dijital ortamda yönetilebildiği, ilişkisel bir veritabanı altyapısına sahip web tabanlı bir otomasyon sistemidir. 

Amaç:
Günümüz restoran yönetiminde hız ve veri bütünlüğünün öneminden yola çıkarak; müşterilere QR kod tabanlı pratik ve hızlı bir deneyim sunmak, arka planda ise güçlü bir veritabanı mimarisiyle siparişlerin mutfak ve kasa süreçlerini anlık olarak eşzamanlı şekilde yönetmek ve raporlamaktır.

Temel Özellikler:
Müşteri Paneli (QR Menü):
Masaya özel üretilen QR kodlar ile tarayıcı üzerinden hızlı erişim.
Kategorize edilmiş ürün listesi (Çorbalar, Ana Yemekler, Tatlılar vb.).
Kolay sepet yönetimi ve anlık sipariş oluşturma.

Mutfak Paneli:
Masalardan gelen siparişlerin mutfak ekranına anlık olarak düşmesi.
Sipariş durumlarının güncellenmesi (Hazırlanıyor / Hazır).

Yönetici ve Kasa Paneli:
Menü, ürün fiyatları ve kategori yönetimi.
Masa durumlarının takibi (Boş / Dolu).
Günlük ciro, ödeme takibi ve geçmiş sipariş raporlama.

Rezervasyon Yönetimi:
İleri tarihli masa rezervasyonlarının alınması ve takibi.

Veri Tabanı: Proje veri tabanı 8 tablodan oluşmaktadır.

1. **kategoriler:** Menüde bulunan ürün kategorilerinin ad ve açıklama bilgilerini tutar.
2. **urunler:** Restoranda satışa sunulan ürünlerin ad, fiyat, açıklama ve görsel bilgilerini tutar.
3. **masalar:** Restorandaki masaların numara, kapasite, durum ve QR kod bilgilerini tutar.
4. **kullanicilar:** Sistemde görev alan kullanıcıların ad, kullanıcı adı, şifre ve rol bilgilerini tutar.
5. **siparisler:** Masalara ait siparişlerin toplam tutar, durum ve oluşturulma tarihi bilgilerini tutar.
6. **siparisdetaylari:** Siparişlerde bulunan ürünlerin adet ve birim fiyat bilgilerini tutar.
7. **odemeler:** Siparişlere ait ödeme tutarı, ödeme türü ve ödeme tarihi bilgilerini tutar.
8. **masarezervasyonlari:** Masa rezervasyonlarına ait müşteri adı, telefon, rezervasyon tarihi ve kişi sayısı bilgilerini tutar.


## ER Diyagramı:

<p align="center">
  <img width="750" alt="ER Diyagramı" src="https://github.com/user-attachments/assets/f2c3b31f-959d-403d-9469-62e8c83a9b69" />
</p>

### Uygulama Arayüzü

### Personel Giriş Ekranı

<p align="center">
  <img width="750" alt="Personel Giriş Ekranı" src="https://github.com/user-attachments/assets/50c16849-7585-4e9c-a77f-1e193f4e2e01" />
</p>

### Genel Bakış

<p align="center">
  <img width="750" alt="Genel Bakış" src="https://github.com/user-attachments/assets/0caa21fe-9945-4633-94c6-5a2e11c46943" />
</p>

### Masa Yönetimi Ekranı

<p align="center">
  <img width="750" alt="Masa Yönetimi" src="https://github.com/user-attachments/assets/ab55b9b2-5bcc-4142-9720-97da7b80d3da" />
</p>

### Mutfak Paneli

<p align="center">
  <img width="750" alt="Mutfak Paneli" src="https://github.com/user-attachments/assets/a25dde21-dca7-488c-aa05-cebcc2d9ee5f" />
</p>

### Müşteri QR Menü

<p align="center">
  <img width="750" alt="Müşteri QR Menü" src="https://github.com/user-attachments/assets/1968eaae-b5f0-4107-8f84-1209818bc27f" />
</p>

