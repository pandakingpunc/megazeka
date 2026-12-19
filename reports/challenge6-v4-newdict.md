# Zorluk kümesi: v4

Tam eşleşme: **61/80 = %76.2**

Gereksiz düzeltme (zaten doğru 20 cümle): **5/20 = %25.0**

| Kategori | Doğru | Toplam | Tam eşleşme |
|---|---:|---:|---:|
| fonetik_yeni | 26 | 30 | %86.7 |
| koruma_modern | 15 | 20 | %75.0 |
| bitisik_caps | 11 | 15 | %73.3 |
| karisik_gercek | 9 | 15 | %60.0 |

## Başarısızlıklar (19)

```text
[fonetik_yeni]
GİRDİ: Salondaki kılima sabaha kadar sessiz çalıştı.
MODEL: Salondaki kılıma sabaha kadar sessiz çalıştı.
HEDEF: Salondaki klima sabaha kadar sessiz çalıştı.
```

```text
[fonetik_yeni]
GİRDİ: Lisede en çok sevdiğim ders matamatik ve fizikti.
MODEL: Lisede en çok sevdiğim ders matematik ve fiziktir.
HEDEF: Lisede en çok sevdiğim ders matematik ve fizikti.
```

```text
[fonetik_yeni]
GİRDİ: Sunum sırasında mikrafon bozulunca yüksek sesle konuştuk.
MODEL: Sunum sırasında mikrafon bozulunca yüksek sesle konuştuk.
HEDEF: Sunum sırasında mikrofon bozulunca yüksek sesle konuştuk.
```

```text
[fonetik_yeni]
GİRDİ: Ağaçtan düşen sarı yaprag rüzgârla sokağın sonuna savruldu.
MODEL: Ağaçtan düşen sarı yaprağa rüzgârla sokağın sonuna savruldu.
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
MODEL: Dikkatli ol yoksa bisikletin freni tutmaz.
HEDEF: Dikkatli ol, yoksa bisikletin freni tutmaz.
```

```text
[karisik_gercek]
GİRDİ: instagramda paylaştığın fotoraf gerçekten çok güzel olmuş
MODEL: İnstagramda paylaştığın fotoğraf gerçekten çok güzel olmuş.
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
GİRDİ: githubda yeni bi depo açıp kodları oraya koyucaz
MODEL: Githunda yeni bir depo açıp kodları oraya koyacağız.
HEDEF: GitHub'da yeni bir depo açıp kodları oraya koyacağız.
```
