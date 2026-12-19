from flask import Flask, render_template, request, redirect, session, flash, abort, send_file
from database import baglanti, oku, yaz
from werkzeug.security import check_password_hash, generate_password_hash
from decimal import Decimal, InvalidOperation
from datetime import datetime, timedelta
import os
import io
import qrcode
import pyodbc

app = Flask(__name__)
app.secret_key = os.urandom(32)

# Personel sayfalarının erişim kontrolü
@app.before_request
def kontrol():
    if request.endpoint in ('giris', 'static', 'musteri_menu', 'siparis_olustur', None):
        return
    rol = session.get('rol')
    if not rol:
        return redirect('/giris')
    if rol == 'Admin' or request.endpoint == 'cikis':
        return
    if rol == 'Mutfak' and request.endpoint in ('mutfak', 'siparis_durum'):
        return
    if rol == 'Kasa' and request.endpoint in ('index', 'masalar', 'siparisler', 'ode', 'qr',
                                               'raporlar', 'rezervasyonlar', 'rezervasyon_sil'):
        return
    abort(403)

@app.route('/giris', methods=['GET', 'POST'])
def giris():
    if request.method == 'POST':
        kullanici = request.form['kullanici']
        sifre = request.form['sifre']
        kayit = oku("SELECT kullaniciID, sifre, rol, adSoyad FROM kullanicilar WHERE kullaniciAdi=?", kullanici)
        if kayit:
            k = kayit[0]
            eski = not k[1].startswith(('pbkdf2:', 'scrypt:'))
            dogru = k[1] == sifre if eski else check_password_hash(k[1], sifre)
            if dogru:
                if eski:
                    yeni = generate_password_hash(sifre, method='pbkdf2:sha256:600000', salt_length=8)
                    yaz("UPDATE kullanicilar SET sifre=? WHERE kullaniciID=?", yeni, k[0])
                session.clear()
                session['rol'] = k[2]
                session['ad'] = k[3]
                if k[2] == 'Mutfak':
                    return redirect('/mutfak.html')
                if k[2] == 'Kasa':
                    return redirect('/siparisler.html')
                return redirect('/')
        flash('Kullanıcı adı veya şifre yanlış.')
    return render_template('giris.html')

@app.post('/cikis')
def cikis():
    session.clear()
    return redirect('/giris')

# Ana sayfa ve masalar
def masa_listesi():
    return oku("""
        SELECT m.masaID, m.masaNo, m.kapasite,
            CASE
                WHEN m.durum='Dolu' THEN 'Dolu'
                WHEN EXISTS (
                    SELECT 1 FROM masarezervasyonlari r
                    WHERE r.masaID=m.masaID
                    AND GETDATE() BETWEEN r.rezervasyonTarihi
                    AND DATEADD(hour,2,r.rezervasyonTarihi)
                ) THEN 'Rezerve'
                ELSE 'Bos'
            END, m.qrKod
        FROM masalar m ORDER BY m.masaNo
    """)

def gunluk_ciro():
    return oku("""
        SELECT COALESCE(SUM(tutar),0) FROM odemeler
        WHERE CAST(odemeTarihi AS date)=CAST(GETDATE() AS date)
    """)[0][0]

@app.route('/')
@app.route('/index.html')
def index():
    aktif = oku("SELECT COUNT(*) FROM siparisler WHERE siparisDurumu IN ('Bekliyor','Hazirlaniyor','Hazir')")[0][0]
    masalar = masa_listesi()
    dolu = 0
    for masa in masalar:
        if masa[3] == 'Dolu':
            dolu += 1
    return render_template('index.html', masalar=masalar, ciro=gunluk_ciro(), aktif=aktif, dolu=dolu)

@app.route('/masalar.html')
def masalar():
    liste = masa_listesi()
    bos = dolu = rezerve = 0
    for masa in liste:
        if masa[3] == 'Bos':
            bos += 1
        elif masa[3] == 'Dolu':
            dolu += 1
        else:
            rezerve += 1
    adres = os.environ.get('RESTORAN_ADRES', request.host_url.rstrip('/'))
    return render_template('masalar.html', masalar=liste, toplam=len(liste),
                           bos=bos, dolu=dolu, rezerve=rezerve, ag_adresi=adres)

# Menü ve ürün işlemleri
@app.route('/menu.html')
def menu():
    kategoriler = oku("SELECT kategoriID, kategoriAdi, aciklama FROM kategoriler")
    urunler = oku("""
        SELECT u.urunID, u.urunAdi, k.kategoriAdi, u.fiyat, u.aciklama, u.fotoUrl
        FROM urunler u JOIN kategoriler k ON u.kategoriID=k.kategoriID
        ORDER BY u.urunID
    """)
    return render_template('menu.html', kategoriler=kategoriler, urunler=urunler)

def urun_bilgileri():
    ad = request.form['urun_adi'].strip()
    fiyat = Decimal(request.form['urun_fiyati'])
    if not ad or not fiyat.is_finite() or fiyat <= 0 or fiyat > Decimal('99999999.99'):
        raise ValueError('Ürün bilgileri geçersiz.')
    return (request.form['kategori'], ad, fiyat,
            request.form.get('urun_aciklamasi', ''), request.form.get('foto', ''))

@app.post('/urun_ekle')
def urun_ekle():
    try:
        yaz("INSERT INTO urunler(kategoriID,urunAdi,fiyat,aciklama,fotoUrl) VALUES(?,?,?,?,?)",
            *urun_bilgileri())
        flash('Ürün eklendi.')
    except (ValueError, InvalidOperation, pyodbc.Error):
        flash('Ürün eklenemedi. Bilgileri kontrol edin.')
    return redirect('/menu.html')

@app.route('/urun_duzenle/<int:urunID>', methods=['GET','POST'])
def urun_duzenle(urunID):
    if request.method == 'POST':
        try:
            yaz("UPDATE urunler SET kategoriID=?,urunAdi=?,fiyat=?,aciklama=?,fotoUrl=? WHERE urunID=?",
                *urun_bilgileri(), urunID)
            return redirect('/menu.html')
        except (ValueError, InvalidOperation, pyodbc.Error):
            flash('Ürün bilgileri geçersiz.')
    urun = oku("SELECT urunID,kategoriID,urunAdi,fiyat,aciklama,fotoUrl FROM urunler WHERE urunID=?", urunID)
    if not urun:
        abort(404)
    return render_template('urun_duzenle.html', urun=urun[0],
                           kategoriler=oku("SELECT kategoriID,kategoriAdi FROM kategoriler"))

@app.post('/urun_sil/<int:urunID>')
def urun_sil(urunID):
    try:
        yaz("DELETE FROM urunler WHERE urunID=?", urunID)
    except pyodbc.IntegrityError:
        flash('Siparişte kullanılan ürün silinemez.')
    return redirect('/menu.html')

@app.post('/kategori_kaydet')
def kategori_kaydet():
    ad = request.form['ad'].strip()
    aciklama = request.form.get('aciklama', '')
    if ad:
        if request.form.get('id'):
            yaz("UPDATE kategoriler SET kategoriAdi=?,aciklama=? WHERE kategoriID=?",
                ad, aciklama, request.form['id'])
        else:
            yaz("INSERT INTO kategoriler(kategoriAdi,aciklama) VALUES(?,?)", ad, aciklama)
    return redirect('/menu.html')

@app.post('/kategori_sil/<int:id>')
def kategori_sil(id):
    try:
        yaz("DELETE FROM kategoriler WHERE kategoriID=?", id)
    except pyodbc.IntegrityError:
        flash('Ürün içeren kategori silinemez.')
    return redirect('/menu.html')

# Müşteri menüsü ve sipariş oluşturma
@app.route('/musteri/<int:masaID>')
def musteri_menu(masaID):
    masalar = oku("SELECT masaID,masaNo FROM masalar WHERE masaID=?", masaID)
    if not masalar:
        abort(404)
    kategoriler = oku("SELECT kategoriID,kategoriAdi FROM kategoriler")
    urunler = oku("SELECT urunID,kategoriID,urunAdi,fiyat,aciklama,fotoUrl FROM urunler ORDER BY urunID")
    return render_template('musteri_menu.html', masa=masalar[0],
                           kategoriler=kategoriler, urunler=urunler)

@app.post('/siparis_olustur/<int:masaID>')
def siparis_olustur(masaID):
    conn = baglanti()
    try:
        c = conn.cursor()
        masa = c.execute("SELECT masaID FROM masalar WITH (UPDLOCK,HOLDLOCK) WHERE masaID=?", masaID).fetchone()
        if not masa:
            abort(404)
        urunler = c.execute("SELECT urunID,fiyat FROM urunler").fetchall()
        secilenler = []
        toplam = 0
        for urun in urunler:
            adet = int(request.form.get('adet_' + str(urun[0]), '0') or '0')
            if adet < 0 or adet > 99:
                raise ValueError('Adet 0 ile 99 arasında olmalı.')
            if adet > 0:
                secilenler.append((urun[0], adet, urun[1]))
                toplam += adet * urun[1]
        if not secilenler:
            raise ValueError('Sepetiniz boş.')
        siparisID = c.execute("""
            INSERT INTO siparisler(masaID,toplamTutar,siparisDurumu)
            OUTPUT INSERTED.siparisID VALUES(?,?,'Bekliyor')
        """, masaID, toplam).fetchone()[0]
        for urunID, adet, fiyat in secilenler:
            c.execute("INSERT INTO siparisdetaylari(siparisID,urunID,adet,birimfiyat) VALUES(?,?,?,?)",
                      siparisID, urunID, adet, fiyat)
        c.execute("UPDATE masalar SET durum='Dolu' WHERE masaID=?", masaID)
        conn.commit()
        flash('Siparişiniz alındı!')
    except (ValueError, pyodbc.Error):
        conn.rollback()
        flash('Sipariş kaydedilemedi. Sepetinizi kontrol edin.')
    finally:
        conn.close()
    return redirect('/musteri/' + str(masaID))

# Mutfak ve kasa
def siparis_listesi():
    return oku("""
        SELECT s.siparisID,m.masaNo,s.toplamTutar,s.siparisDurumu,s.olusturmaTarihi
        FROM siparisler s JOIN masalar m ON s.masaID=m.masaID
        WHERE s.siparisDurumu IN ('Bekliyor','Hazirlaniyor','Hazir')
        ORDER BY s.siparisID
    """)

def siparis_detaylari():
    return oku("""
        SELECT d.siparisID,u.urunAdi,d.adet,d.birimfiyat
        FROM siparisdetaylari d JOIN urunler u ON d.urunID=u.urunID
    """)

@app.route('/mutfak.html')
def mutfak():
    liste = []
    for siparis in siparis_listesi():
        if siparis[3] != 'Hazir':
            liste.append(siparis)
    return render_template('mutfak.html', siparisler=liste, detaylar=siparis_detaylari())

@app.post('/siparis_durum/<int:id>')
def siparis_durum(id):
    durum = request.form['durum']
    if durum == 'Hazirlaniyor':
        yaz("UPDATE siparisler SET siparisDurumu='Hazirlaniyor' WHERE siparisID=? AND siparisDurumu='Bekliyor'", id)
    elif durum == 'Hazir':
        yaz("UPDATE siparisler SET siparisDurumu='Hazir' WHERE siparisID=? AND siparisDurumu='Hazirlaniyor'", id)
    return redirect('/mutfak.html')

@app.route('/siparisler.html')
def siparisler():
    return render_template('siparisler.html', siparisler=siparis_listesi(), detaylar=siparis_detaylari())

@app.post('/ode/<int:id>')
def ode(id):
    tur = request.form['odeme']
    if tur not in ('Nakit','KrediKarti','Online'):
        abort(400)
    conn = baglanti()
    try:
        c = conn.cursor()
        siparis = c.execute("SELECT masaID FROM siparisler WHERE siparisID=?", id).fetchone()
        if not siparis:
            abort(404)
        masaID = siparis[0]
        c.execute("SELECT masaID FROM masalar WITH (UPDLOCK,HOLDLOCK) WHERE masaID=?", masaID).fetchone()
        siparis = c.execute("SELECT toplamTutar FROM siparisler WHERE siparisID=? AND siparisDurumu='Hazir'", id).fetchone()
        if not siparis or c.execute("SELECT odemeID FROM odemeler WHERE siparisID=?", id).fetchone():
            flash('Sipariş hazır değil veya daha önce ödenmiş.')
        else:
            c.execute("INSERT INTO odemeler(siparisID,tutar,odemeTuru) VALUES(?,?,?)", id, siparis[0], tur)
            c.execute("UPDATE siparisler SET siparisDurumu='TeslimEdildi' WHERE siparisID=?", id)
            aktif = c.execute("SELECT COUNT(*) FROM siparisler WHERE masaID=? AND siparisDurumu IN ('Bekliyor','Hazirlaniyor','Hazir')", masaID).fetchone()[0]
            if aktif == 0:
                c.execute("UPDATE masalar SET durum='Bos' WHERE masaID=?", masaID)
            flash('Ödeme alındı.')
        conn.commit()
    except pyodbc.Error:
        conn.rollback()
        flash('Ödeme kaydedilemedi.')
    finally:
        conn.close()
    return redirect('/siparisler.html')

# QR kod
@app.route('/qr/<int:id>')
def qr(id):
    if not oku("SELECT masaID FROM masalar WHERE masaID=?", id):
        abort(404)
    adres = os.environ.get('RESTORAN_ADRES', request.host_url.rstrip('/'))
    resim = qrcode.make(adres.rstrip('/') + '/musteri/' + str(id))
    dosya = io.BytesIO()
    resim.save(dosya, format='PNG')
    dosya.seek(0)
    return send_file(dosya, mimetype='image/png')

# Rezervasyon
@app.route('/rezervasyonlar', methods=['GET','POST'])
def rezervasyonlar():
    if request.method == 'POST':
        conn = baglanti()
        try:
            c = conn.cursor()
            masaID = int(request.form['masa'])
            kisi = int(request.form['kisi'])
            tarih = datetime.fromisoformat(request.form['tarih'])
            ad = request.form['ad'].strip()
            telefon = request.form['telefon'].strip()
            masa = c.execute("SELECT kapasite FROM masalar WITH (UPDLOCK,HOLDLOCK) WHERE masaID=?", masaID).fetchone()
            if not masa or not ad or not telefon or kisi < 1 or kisi > masa[0] or tarih <= datetime.now():
                raise ValueError('Rezervasyon bilgileri geçersiz.')
            dolu = c.execute("""
                SELECT rezervasyonID FROM masarezervasyonlari
                WHERE masaID=? AND rezervasyonTarihi<?
                AND DATEADD(hour,2,rezervasyonTarihi)>?
            """, masaID, tarih + timedelta(hours=2), tarih).fetchone()
            if dolu:
                raise ValueError('Masa o saatlerde rezerve.')
            c.execute("INSERT INTO masarezervasyonlari(masaID,musteriAd,telefon,rezervasyonTarihi,kisiSayisi) VALUES(?,?,?,?,?)",
                      masaID, ad, telefon, tarih, kisi)
            conn.commit()
            flash('Rezervasyon eklendi.')
        except (ValueError, pyodbc.Error) as hata:
            conn.rollback()
            flash(str(hata) if isinstance(hata, ValueError) else 'Rezervasyon kaydedilemedi.')
        finally:
            conn.close()
        return redirect('/rezervasyonlar')
    kayitlar = oku("""
        SELECT r.rezervasyonID,m.masaNo,r.musteriAd,r.telefon,r.rezervasyonTarihi,r.kisiSayisi
        FROM masarezervasyonlari r JOIN masalar m ON r.masaID=m.masaID
        ORDER BY r.rezervasyonTarihi
    """)
    return render_template('rezervasyonlar.html', masalar=masa_listesi(), kayitlar=kayitlar)

@app.post('/rezervasyon_sil/<int:id>')
def rezervasyon_sil(id):
    yaz("DELETE FROM masarezervasyonlari WHERE rezervasyonID=?", id)
    return redirect('/rezervasyonlar')

# Raporlar
@app.route('/raporlar.html')
def raporlar():
    toplam = oku("SELECT COUNT(*) FROM siparisler WHERE CAST(olusturmaTarihi AS date)=CAST(GETDATE() AS date)")[0][0]
    satislar = oku("""
        SELECT u.urunAdi,SUM(d.adet),SUM(d.adet*d.birimfiyat)
        FROM siparisdetaylari d JOIN urunler u ON d.urunID=u.urunID
        JOIN siparisler s ON d.siparisID=s.siparisID
        WHERE s.siparisDurumu='TeslimEdildi' AND EXISTS (
            SELECT 1 FROM odemeler o WHERE o.siparisID=s.siparisID
            AND YEAR(o.odemeTarihi)=YEAR(GETDATE()) AND MONTH(o.odemeTarihi)=MONTH(GETDATE())
        )
        GROUP BY u.urunID,u.urunAdi ORDER BY SUM(d.adet) DESC
    """)
    gecmis = oku("""
        SELECT s.siparisID,m.masaNo,o.tutar,o.odemeTuru,o.odemeTarihi
        FROM odemeler o JOIN siparisler s ON o.siparisID=s.siparisID
        JOIN masalar m ON s.masaID=m.masaID ORDER BY o.odemeTarihi DESC
    """)
    return render_template('raporlar.html', ciro=gunluk_ciro(), toplam=toplam,
                           satislar=satislar, gecmis=gecmis)

if __name__ == '__main__':
    app.run(host='0.0.0.0' if os.environ.get('RESTORAN_ADRES') else '127.0.0.1', port=5000)
