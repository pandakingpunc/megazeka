# Zorluk kümesi: v4

Tam eşleşme: **53/80 = %66.2**

Gereksiz düzeltme (zaten doğru 20 cümle): **5/20 = %25.0**

| Kategori | Doğru | Toplam | Tam eşleşme |
|---|---:|---:|---:|
| fonetik_yeni | 20 | 30 | %66.7 |
| koruma_modern | 15 | 20 | %75.0 |
| bitisik_caps | 11 | 15 | %73.3 |
| karisik_gercek | 7 | 15 | %46.7 |

## Başarısızlıklar (27)

```text
[fonetik_yeni]
GİRDİ: Salondaki kılima sabaha kadar sessiz çalıştı.
MODEL: Salondaki kılıma sabaha kadar sessiz çalıştı.
HEDEF: Salondaki klima sabaha kadar sessiz çalıştı.
```

```text
[fonetik_yeni]
GİRDİ: Yoğun iş sıtresi yüzünden hafta sonu şehir dışına çıktık.
MODEL: Yoğun iş sıtresi yüzünden hafta sonu şehir dışına çıktık.
HEDEF: Yoğun iş stresi yüzünden hafta sonu şehir dışına çıktık.
```

```text
[fonetik_yeni]
GİRDİ: Yokuş aşağı inerken bisikletin fıreni birden boşaldı.
MODEL: Yokuş aşağı inerken bisikletin fıreni birden boşaldı.
HEDEF: Yokuş aşağı inerken bisikletin freni birden boşaldı.
```

```text
[fonetik_yeni]
GİRDİ: Çocuklar bahçede büyük bir çenber oluşturup oyun oynadı.
MODEL: Çocuklar bahçede büyük bir çenber oluşturup oyun oynadı.
HEDEF: Çocuklar bahçede büyük bir çember oluşturup oyun oynadı.
```

```text
[fonetik_yeni]
GİRDİ: Kış gecelerinde sıcak bir bataniye olmadan uyuyamıyorum.
MODEL: Kış gecelerinde sıcak bir bataniye olmadan uyuyamıyorum.
HEDEF: Kış gecelerinde sıcak bir battaniye olmadan uyuyamıyorum.
```

```text
[fonetik_yeni]
GİRDİ: Gezide çektiğimiz fotoraf albümünü akşam bilgisayara aktardım.
MODEL: Gezide çektiğimiz fotoraf albümünü akşam bilgisayara aktardım.
HEDEF: Gezide çektiğimiz fotoğraf albümünü akşam bilgisayara aktardım.
```

```text
[fonetik_yeni]
GİRDİ: Sunum sırasında mikrafon bozulunca yüksek sesle konuştuk.
MODEL: Sunum sırasında mikrafon bozulunca yüksek sesle konuştuk.
HEDEF: Sunum sırasında mikrofon bozulunca yüksek sesle konuştuk.
```

```text
[fonetik_yeni]
GİRDİ: Evdeki eski kalorüfer petekleri bu kış yeterince ısıtmıyor.
MODEL: Evdeki eski kalorüfer petekleri bu kış yeterince ısıtmıyor.
HEDEF: Evdeki eski kalorifer petekleri bu kış yeterince ısıtmıyor.
```

```text
[fonetik_yeni]
GİRDİ: Sınav haftasında fakültenin kütüpanesi gece yarısına kadar açık.
MODEL: Sınav haftasında fakültenin kütüpanesi gece yarısına kadar açık.
HEDEF: Sınav haftasında fakültenin kütüphanesi gece yarısına kadar açık.
```

```text
[fonetik_yeni]
GİRDİ: Ağaçtan düşen sarı yaprag rüzgârla sokağın sonuna savruldu.
MODEL: Ağaçtan düşen sarı yaprağ rüzgârla sokağın sonuna savruldu.
HEDEF: Ağaçtan düşen sarı yaprak rüzgârla sokağın sonuna savruldu.
```

```text
[koruma_modern]
GİRDİ: Ders videosunu akşam YouTube'da baştan sona izledim.
MODEL: Ders videosunu akşam Youtube'da baştan sonra izledim.
HEDEF: Ders videosunu akşam YouTube'da baştan sona izledim.
```

```text
[koruma_modern]
GİRDİ: Toplantıya Murat Bey de katılıp fikirlerini paylaştı.
MODEL: Toplantıya Murat Bey'de katılıp fikirlerini paylaştı.
HEDEF: Toplantıya Murat Bey de katılıp fikirlerini paylaştı.
```

```text
[koruma_modern]
GİRDİ: Tadilat için gelen Kemal Usta da duvarları inceledi.
MODEL: Tadilat için gelen Kemal Ustada duvarları inceledi.
HEDEF: Tadilat için gelen Kemal Usta da duvarları inceledi.
```

```text
[koruma_modern]
GİRDİ: Havaalanında valizimi ve el bagajımı hemen teslim aldım.
MODEL: Havalanında valizimi ve el bağajımı hemen teslim aldım.
HEDEF: Havaalanında valizimi ve el bagajımı hemen teslim aldım.
```

```text
[koruma_modern]
GİRDİ: Excel'de hazırladığım bütçe tablosunu yöneticilere sundum.
MODEL: Ecel'de hazırladığım bütçe tablosunu yöneticilere sundum.
HEDEF: Excel'de hazırladığım bütçe tablosunu yöneticilere sundum.
```

```text
[bitisik_caps]
GİRDİ: bEN YARINSABAH ERKENKALKACAĞIM
MODEL: bEN YARINSABAH ERKENKALKACAĞIM
HEDEF: Ben yarın sabah erken kalkacağım.
```

```text
[bitisik_caps]
GİRDİ: aNAHTARI MASADABIRAKTIM
MODEL: aNAHTARI MASADABIRAKTIM
HEDEF: Anahtarı masada bıraktım.
```

```text
[bitisik_caps]
GİRDİ: çAYI OCAKTAUNUTMUŞUM
MODEL: çAYI OCAKTAUNUTMUŞUM
HEDEF: Çayı ocakta unutmuşum.
```

```text
[bitisik_caps]
GİRDİ: eVDE HİÇEKMEK KALMAMIŞ
MODEL: eVDE HİÇEKMEK KALMAMIŞ
HEDEF: Evde hiç ekmek kalmamış.
```

```text
[karisik_gercek]
GİRDİ: bende akşam youtubeda o pırogramı izlicem
MODEL: Ben de akşam youtube'da o programı izleyeceğim.
HEDEF: Ben de akşam YouTube'da o programı izleyeceğim.
```

```text
[karisik_gercek]
GİRDİ: murat beyde yarınki pıroje toplantısına katılcak
MODEL: Murat Beyde yarınki proje toplantısına katılacak.
HEDEF: Murat Bey de yarınki proje toplantısına katılacak.
```

```text
[karisik_gercek]
GİRDİ: dikatli ol yoksa bisikletin fıreni tutmaz
MODEL: Dikkatli ol yoksa bisikletin fıreni tutmaz.
HEDEF: Dikkatli ol, yoksa bisikletin freni tutmaz.
```

```text
[karisik_gercek]
GİRDİ: sıcak bi bataniye alıp salonda televzyon izledik
MODEL: Sıcak bir bataniye alıp salonda televizyon izledik.
HEDEF: Sıcak bir battaniye alıp salonda televizyon izledik.
```

```text
[karisik_gercek]
GİRDİ: instagramda paylaştığın fotoraf gerçekten çok güzel olmuş
MODEL: İnstagramda paylaştığın fotoraf gerçekten çok güzel olmuş.
HEDEF: Instagram'da paylaştığın fotoğraf gerçekten çok güzel olmuş.
```

```text
[karisik_gercek]
GİRDİ: kılima bozulunca odada duramadık ve balkona cıktık
MODEL: Kılıma bozulunca odada duramadık ve balkona çıktık.
HEDEF: Klima bozulunca odada duramadık ve balkona çıktık.
```

```text
[karisik_gercek]
GİRDİ: sunumda mikrafon çalışmadı ama yinede iyi anlattık
MODEL: Sunumda mikrafon çalışmadı ama yine de iyi anlattık.
HEDEF: Sunumda mikrofon çalışmadı ama yine de iyi anlattık.
```

```text
[karisik_gercek]
GİRDİ: githubda yeni bi depo açıp kodları oraya koyucaz
MODEL: Githunda yeni bir depo açıp kodları oraya koyacağız.
HEDEF: GitHub'da yeni bir depo açıp kodları oraya koyacağız.
```
