"""Original modern Turkish sentences and explicit correction/preservation pairs for v5 training.

All sentences and pairs are authored specifically for Megazeka and released under CC0-1.0.
No external corpora or evaluation files are referenced.

Public API:
    sentences(seed=5000) -> list[dict[str, str]]
        Keys: 'target', 'kind', 'focus'
        Kinds: 'modern_gunluk', 'modern_teknoloji', 'koruma_modern',
               'koruma_cift_unlu', 'koruma_baglac'
    explicit_pairs(seed=5001) -> list[dict[str, str]]
        Keys: 'target', 'input', 'kind', 'focus'
"""
from __future__ import annotations

import random
import re
import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parents[1] / 'src'
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from megazeka.text import canonical, upper_first

_VALID_START = re.compile(r'^[A-ZÇĞİÖŞÜ]')
_BAD_CHARS = ('"', '<', '>', 'http')


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_KEEP_CASE_PREFIXES = (
    'WhatsApp', 'YouTube', 'Instagram', 'Netflix', 'Spotify', 'GitHub',
    'Discord', 'Telegram', 'Google', 'iPhone', 'Android', 'Wi-Fi',
    'PDF', 'Excel', 'Zoom', 'Linux', 'Windows', 'Python', 'USB', 'SSD',
    'HDMI', 'QR', 'GPS', 'Bluetooth',
)


def _lower_first_tr(text: str) -> str:
    if not text:
        return text
    if any(text.startswith(p) for p in _KEEP_CASE_PREFIXES):
        return text
    return text[0].translate(str.maketrans({'I': 'ı', 'İ': 'i'})).lower() + text[1:]


def _is_valid_sentence(text: str) -> bool:
    if not text or text != text.strip():
        return False
    if not _VALID_START.match(text):
        return False
    if text[-1] not in '.?!':
        return False
    if any(bad in text for bad in _BAD_CHARS):
        return False
    words = text.split()
    if not (3 <= len(words) <= 24):
        return False
    byte_len = len(text.encode('utf-8'))
    if not (18 <= byte_len <= 155):
        return False
    if '  ' in text:
        return False
    return True


def _add_unique(bucket: list[dict[str, str]], seen: set[str], target: str, kind: str, focus: str) -> bool:
    target = target.strip()
    if not _is_valid_sentence(target):
        return False
    key = canonical(target)
    if not key or key in seen:
        return False
    seen.add(key)
    bucket.append({'target': target, 'kind': kind, 'focus': focus})
    return True


def _add_pair(
    bucket: list[dict[str, str]],
    seen: set[tuple[str, str]],
    target: str,
    inp: str,
    kind: str,
    focus: str,
) -> bool:
    target = target.strip()
    inp = inp.strip()
    if not _is_valid_sentence(target) or not inp:
        return False
    if any(bad in inp for bad in _BAD_CHARS):
        return False
    sig = (inp, target)
    if sig in seen:
        return False
    seen.add(sig)
    bucket.append({'target': target, 'input': inp, 'kind': kind, 'focus': focus})
    return True


def _expand(
    bucket: list[dict[str, str]],
    seen: set[str],
    templates: list[str],
    slots: dict[str, list[str]],
    kind: str,
    focus: str,
    rng: random.Random,
    limit: int | None = None,
) -> None:
    """Expand templates over slot lists cleanly, shuffling before optional limit."""
    keys = list(slots.keys())
    candidates: list[str] = []
    if not keys:
        candidates = list(templates)
    else:
        for tpl in templates:
            used = [k for k in keys if '{' + k + '}' in tpl]
            if not used:
                candidates.append(tpl)
                continue
            combos = [{}]
            for k in used:
                nxt = []
                for c in combos:
                    for val in slots[k]:
                        nc = dict(c)
                        nc[k] = val
                        nxt.append(nc)
                combos = nxt
            for c in combos:
                sent = tpl.format(**c)
                if sent and not _VALID_START.match(sent):
                    sent = upper_first(sent)
                candidates.append(sent)
    rng.shuffle(candidates)
    added = 0
    for s in candidates:
        if _add_unique(bucket, seen, s, kind, focus):
            added += 1
            if limit is not None and added >= limit:
                break


def _da_de(phrase: str) -> str:
    """Backness vowel harmony for bağlaç de/da (never assimilates to te/ta)."""
    for ch in reversed(phrase.translate(str.maketrans({'I': 'ı', 'İ': 'i'})).lower()):
        if ch in 'aıou':
            return 'da'
        if ch in 'eiöü':
            return 'de'
    return 'de'


# ---------------------------------------------------------------------------
# Brand / app suffix specs (Turkish pronunciation-based apostrophe suffixes)
# ---------------------------------------------------------------------------

# (canonical, focus, category, loc, abl, dat, acc, gen, w_loc, w_abl, w_dat, w_acc)
_BRANDS = [
    ("YouTube", "youtube", "video",
     "YouTube'da", "YouTube'dan", "YouTube'a", "YouTube'u", "YouTube'un",
     "youtubeda", "youtubedan", "youtubea", "youtubeu"),
    ("Netflix", "netflix", "video",
     "Netflix'te", "Netflix'ten", "Netflix'e", "Netflix'i", "Netflix'in",
     "netflixte", "netflixten", "netflixe", "netflixi"),
    ("Instagram", "instagram", "social",
     "Instagram'da", "Instagram'dan", "Instagram'a", "Instagram'ı", "Instagram'ın",
     "instagramda", "instagramdan", "instagrama", "instagramı"),
    ("Spotify", "spotify", "music",
     "Spotify'da", "Spotify'dan", "Spotify'a", "Spotify'ı", "Spotify'ın",
     "spotifyda", "spotifydan", "spotifya", "spotifyı"),
    ("WhatsApp", "whatsapp", "msg",
     "WhatsApp'ta", "WhatsApp'tan", "WhatsApp'a", "WhatsApp'ı", "WhatsApp'ın",
     "whatsappta", "whatsaptan", "whatsapa", "whatsappı"),
    ("Discord", "discord", "msg",
     "Discord'da", "Discord'dan", "Discord'a", "Discord'u", "Discord'un",
     "discordda", "discorddan", "discorda", "discordu"),
    ("Telegram", "telegram", "msg",
     "Telegram'da", "Telegram'dan", "Telegram'a", "Telegram'ı", "Telegram'ın",
     "telegramda", "telegramdan", "telegrama", "telegramı"),
    ("Zoom", "zoom", "meeting",
     "Zoom'da", "Zoom'dan", "Zoom'a", "Zoom'u", "Zoom'un",
     "zoomda", "zoomdan", "zooma", "zoomu"),
    ("Google", "google", "search",
     "Google'da", "Google'dan", "Google'a", "Google'ı", "Google'ın",
     "googleda", "googledan", "googlea", "googleı"),
    ("GitHub", "github", "dev",
     "GitHub'da", "GitHub'dan", "GitHub'a", "GitHub'ı", "GitHub'ın",
     "githubda", "githubdan", "githuba", "githubı"),
    ("Python", "python", "lang",
     "Python'da", "Python'dan", "Python'a", "Python'u", "Python'un",
     "pythonda", "pythondan", "pythona", "pythonu"),
    ("Linux", "linux", "os",
     "Linux'ta", "Linux'tan", "Linux'a", "Linux'u", "Linux'un",
     "linuxta", "linuxtan", "linuxa", "linuxu"),
    ("Windows", "windows", "os",
     "Windows'ta", "Windows'tan", "Windows'a", "Windows'u", "Windows'un",
     "windowsta", "windowstan", "windowsa", "windowsu"),
    ("iPhone", "iphone", "device",
     "iPhone'da", "iPhone'dan", "iPhone'a", "iPhone'u", "iPhone'un",
     "iphoneda", "iphonedan", "iphonea", "iphoneu"),
    ("Android", "android", "device",
     "Android'de", "Android'den", "Android'e", "Android'i", "Android'in",
     "androidde", "androidden", "androide", "androidi"),
    ("Wi-Fi", "wifi", "net",
     "Wi-Fi'de", "Wi-Fi'den", "Wi-Fi'ye", "Wi-Fi'yi", "Wi-Fi'nin",
     "wifide", "wifiden", "wifiye", "wifiyi"),
    ("PDF", "pdf", "doc",
     "PDF'de", "PDF'den", "PDF'ye", "PDF'yi", "PDF'nin",
     "pdfde", "pdfden", "pdfye", "pdfyi"),
    ("Excel", "excel", "doc",
     "Excel'de", "Excel'den", "Excel'e", "Excel'i", "Excel'in",
     "excelde", "excelden", "excele", "exceli"),
    ("USB", "usb", "storage",
     "USB'de", "USB'den", "USB'ye", "USB'yi", "USB'nin",
     "usbde", "usbden", "usbye", "usbyi"),
    ("SSD", "ssd", "storage",
     "SSD'de", "SSD'den", "SSD'ye", "SSD'yi", "SSD'nin",
     "ssdde", "ssdden", "ssdye", "ssdyi"),
]


# ---------------------------------------------------------------------------
# 1. modern_teknoloji
# ---------------------------------------------------------------------------

def _build_tech_sentences(bucket: list[dict[str, str]], seen: set[str], rng: random.Random) -> None:
    brand_direct = [
        ("WhatsApp'tan bana konum atabilir misin?", "whatsapp"),
        ("Akşamki grup toplantısının bağlantısı WhatsApp'ta paylaşıldı.", "whatsapp"),
        ("WhatsApp'a gelen sesli mesajı henüz dinleyemedim.", "whatsapp"),
        ("Yeni fotoğrafları WhatsApp'tan göndermek yerine buluta yükledim.", "whatsapp"),
        ("Annem WhatsApp'ı güncelledikten sonra yazıları daha büyük görmeye başladı.", "whatsapp"),
        ("Müşteri hizmetleriyle WhatsApp'tan yazıştım, hemen dönüş yaptılar.", "whatsapp"),
        ("O önemli adresi WhatsApp'ta sabitle, kaybolmasın!", "whatsapp"),
        ("Eski mesajları WhatsApp'ta arattım ama silinmiş olabilirler.", "whatsapp"),
        ("Sınıf grubu WhatsApp'ta çok hareketli, bildirimleri sessize aldım.", "whatsapp"),
        ("WhatsApp'ın yedekleme saatini gece üç olarak ayarladık.", "whatsapp"),
        ("YouTube'da izlediğim belgesel gerçekten çok sürükleyiciydi.", "youtube"),
        ("Mutfak dolabını nasıl tamir edeceğimizi YouTube'dan öğrendik.", "youtube"),
        ("Yeni yüklediğin video YouTube'a ne zaman düşecek?", "youtube"),
        ("Çocuklar YouTube'u televizyondan açıp çizgi film izliyorlar.", "youtube"),
        ("YouTube'da reklamlar uzayınca izlemeyi bıraktım.", "youtube"),
        ("Bu yemek tarifini YouTube'dan buldum, malzemeleri şimdiden aldım.", "youtube"),
        ("Kanalımızın abone sayısı YouTube'da beş bini geçti!", "youtube"),
        ("İngilizce telaffuz çalışırken YouTube'un altyazı özelliği çok işe yarıyor.", "youtube"),
        ("Kardeşim YouTube'da gitar derslerini takip ediyor.", "youtube"),
        ("Gece yarısı YouTube'da eski konser kayıtlarına daldık.", "youtube"),
        ("Instagram'da paylaştığın sergi fotoğraflarına bayıldım!", "instagram"),
        ("Kafenin güncel çalışma saatlerini Instagram'dan kontrol ettim.", "instagram"),
        ("Dün çektiğimiz gökkuşağı videosunu Instagram'a yükledin mi?", "instagram"),
        ("Instagram'ı gün içinde yalnızca iki kez açmaya çalışıyorum.", "instagram"),
        ("Küçük esnaflar ürünlerini Instagram'da tanıtıp satış yapıyor.", "instagram"),
        ("Instagram'ın yeni arayüzü bana biraz karmaşık geldi.", "instagram"),
        ("Tatilden döndüğümüzden beri Instagram'a tek bir hikâye bile atmadım.", "instagram"),
        ("Bu fotoğrafçı Instagram'da harika sokak kareleri paylaşıyor.", "instagram"),
        ("Mesaj kutunu kontrol et, sana Instagram'dan bir gönderi yolladım.", "instagram"),
        ("Hesabımı gizliye alınca Instagram'da kendimi daha rahat hissettim.", "instagram"),
        ("Bu akşam Netflix'te hangi filmi izleyelim?", "netflix"),
        ("Tavsiye ettiğin dizi Netflix'ten bu ay kaldırılacakmış.", "netflix"),
        ("Hafta sonu yağmur yağınca Netflix'e yeni eklenen belgeseli bitirdik.", "netflix"),
        ("Netflix'i tablette çevrim dışı izlemek için bölümleri önceden indirdim.", "netflix"),
        ("Abonelik ücreti değişince Netflix'te farklı bir pakete geçtik.", "netflix"),
        ("Klasik filmlerin çoğu artık Netflix'te bulunmuyor.", "netflix"),
        ("Yolculuk uzun sürecekse Netflix'ten birkaç bölüm indirsen iyi olur.", "netflix"),
        ("Ailecek izlemeye uygun bir komedi Netflix'te bulabilir miyiz?", "netflix"),
        ("Mısır patlatıp Netflix'te eski bir polisiye açtık.", "netflix"),
        ("Netflix'in öneri listesi son günlerde oldukça isabetli.", "netflix"),
        ("Sabah koşusunda Spotify'dan yeni listeyi dinledim.", "spotify"),
        ("En sevdiğin şarkıları Spotify'da tek bir listede toplar mısın?", "spotify"),
        ("Spotify'a yüklenen son podcast bölümünü otobüste bitirdim.", "spotify"),
        ("Çalışırken dikkatim dağılmasın diye Spotify'ı sessiz moda aldım.", "spotify"),
        ("Yıllık özet Spotify'da yayımlanınca herkes sonuçlarını paylaştı.", "spotify"),
        ("İnternet çekmediğinde Spotify'daki çevrim dışı albümler hayat kurtarıyor.", "spotify"),
        ("Arabada yolculuk yaparken müziği Spotify'dan açıyoruz.", "spotify"),
        ("Spotify'ın ses kalitesi ayarını en yükseğe çektim.", "spotify"),
        ("Kodları GitHub'da paylaştım, inceleyip yorum bırakabilirsin.", "github"),
        ("Hatanın çözümünü GitHub'dan bulup projeye ekledik.", "github"),
        ("Son değişiklikleri GitHub'a göndermeden önce testleri çalıştır!", "github"),
        ("Yeni katılan geliştirici GitHub'ı ilk kez kullanıyormuş.", "github"),
        ("Açık kaynak kütüphanenin belgeleri GitHub'da oldukça düzenli.", "github"),
        ("Sürüm notlarını GitHub'dan takip ederek güncellemeyi yaptık.", "github"),
        ("Ekip arkadaşlarımızla GitHub'da haftalık görev listesini güncelliyoruz.", "github"),
        ("Projeyi GitHub'a aktardığımızda yedekleme derdimiz kalmadı.", "github"),
        ("Akşam sekizde Discord'da sesli odada buluşuyoruz.", "discord"),
        ("Turnuva kuralları Discord'dan duyuruldu, göz atmayı unutma.", "discord"),
        ("Mikrofon ayarını yapamadığı için Discord'a biraz geç katıldı.", "discord"),
        ("Oyundan sonra Discord'da bir saat sohbet ettik.", "discord"),
        ("Yeni üyeleri Discord'da doğru kanala yönlendirdik.", "discord"),
        ("Ekran paylaşımı Discord'da bazen bulanık görünüyor.", "discord"),
        ("Ders notlarını Telegram'dan indirdim, hepsi düzenli görünüyor.", "telegram"),
        ("Büyük dosyaları Telegram'da sıkıştırmadan gönderebiliyoruz.", "telegram"),
        ("Topluluk duyuruları için ayrı bir kanal Telegram'da açıldı.", "telegram"),
        ("Telegram'a gelen son mesajda toplantı saati değişmiş.", "telegram"),
        ("Telegram'ın arama çubuğunda eski belgeler çabuk bulunuyor.", "telegram"),
        ("Gruptaki anketi Telegram'da yanıtlamayı unutmayın!", "telegram"),
        ("Adres tarifini Google'dan açıp navigasyonu başlattım.", "google"),
        ("Restoranın yorumlarına Google'da göz attık, puanı yüksekti.", "google"),
        ("Bu kelimenin kökenini Google'da aratınca ilginç bilgiler çıktı.", "google"),
        ("Google'a giriş yaparken iki aşamalı doğrulama istiyor.", "google"),
        ("Belgeleri Google'ın bulut depolama alanında güvenle saklıyoruz.", "google"),
        ("Yol durumuna Google'dan baktım, köprüde yoğun trafik varmış.", "google"),
        ("Gece modu iPhone'da fotoğrafları çok net çekiyor.", "iphone"),
        ("Eski numaralarımı yeni iPhone'a kablosuz olarak aktardım.", "iphone"),
        ("Bu uygulama iPhone'dan ziyade tablette daha kullanışlı.", "iphone"),
        ("Şarj kablosu bozulunca iPhone'u arkadaşımın adaptörüyle şarj ettim.", "iphone"),
        ("Son güncellemeden sonra iPhone'da pil ömrü biraz uzadı.", "iphone"),
        ("Fotoğrafları iPhone'dan bilgisayara kabloyla kopyaladık.", "iphone"),
        ("Yeni sürüm Android'de bildirim yönetimini çok kolaylaştırmış.", "android"),
        ("Aynı eklentiyi Android'de kurmak oldukça basit.", "android"),
        ("Dosyaları Android'den doğrudan tablete Bluetooth ile yolladım.", "android"),
        ("Eski telefonumuz Android'e geçince daha hızlı çalışmaya başladı.", "android"),
        ("Ayarlar menüsü Android'de biraz farklı yerde duruyor.", "android"),
        ("Uygulamayı Android'in resmi mağazasından indirmen daha güvenli.", "android"),
        ("Modemi yeniden başlatınca Wi-Fi'yi tekrar görebildik.", "wifi"),
        ("Misafir odasında Wi-Fi'de sinyal zayıflıyor.", "wifi"),
        ("Kafenin girişinde Wi-Fi'nin şifresi küçük bir kartta yazıyor.", "wifi"),
        ("Elektrik gidince telefonum Wi-Fi'den otomatik olarak koptu.", "wifi"),
        ("Lütfen tableti üst kattaki Wi-Fi'ye bağlar mısın?", "wifi"),
        ("Yönetim kurulu raporu PDF'de çok düzenli duruyor.", "pdf"),
        ("İmzalanan sözleşmeyi PDF'den kontrol edip arşive kaldırdım.", "pdf"),
        ("Tarayıcıdan çıktıyı alıp PDF'yi bana gönderebilir misin?", "pdf"),
        ("Sunum slaytlarını PDF'ye çevirince sayfa düzeni bozulmadı.", "pdf"),
        ("Formu doldurduktan sonra PDF'nin bir kopyasını saklayın.", "pdf"),
        ("Bütçe tablosunu Excel'de hazırlayıp müdüre teslim ettim.", "excel"),
        ("Verileri Excel'den kopyalarken tarih sütunu kaymış.", "excel"),
        ("Aylık harcamaları Excel'e düzenli olarak işliyoruz.", "excel"),
        ("Formülleri Excel'de kontrol etmeden raporu gönderme!", "excel"),
        ("Stok listesini Excel'in son sayfasında bulabilirsin.", "excel"),
        ("Müşteri sunumu Zoom'da tam saatinde başladı.", "zoom"),
        ("Bağlantı koptuğu için Zoom'dan çıkıp tekrar girdim.", "zoom"),
        ("Yarınki röportajı Zoom'da yapmaya karar verdik.", "zoom"),
        ("Ekip üyeleri Zoom'a bağlanırken kameralarını açtı.", "zoom"),
        ("Eğitim kaydı Zoom'un bulut klasörüne otomatik düşmüş.", "zoom"),
        ("Sunucu bilgisayarların çoğu Linux'ta sorunsuz çalışıyor.", "linux"),
        ("Yazılım ekibi test ortamını Linux'tan yeni bir makineye taşıdı.", "linux"),
        ("Terminali kullanmayı Linux'ta çalışırken kısa sürede öğrendim.", "linux"),
        ("Uygulamayı Linux'a kurmak için birkaç komut yeterli oldu.", "linux"),
        ("Eski dizüstü bilgisayarım Linux'ta şaşırtıcı derecede hızlandı.", "linux"),
        ("Güncelleme sonrasında Windows'ta ses sürücüsü yeniden kuruldu.", "windows"),
        ("Eski dosyalara Windows'tan kolayca erişip yedek aldık.", "windows"),
        ("Ofisteki bütün bilgisayarlar Windows'u güncel sürümde kullanıyor.", "windows"),
        ("Yeni yazı tipini Windows'a yükleyince tasarım düzeldi.", "windows"),
        ("Otomasyon betiğini Python'da yazıp sunucuya yükledik.", "python"),
        ("Veri temizleme işini Python'dan hızlıca halledebiliriz.", "python"),
        ("Yeni öğrenciler ilk derste Python'da basit bir hesap makinesi yaptı.", "python"),
        ("Hata ayıklarken Python'un uyarı mesajlarını dikkatle okumak gerekiyor.", "python"),
        ("Yedek dosyaları USB'de tutmak bazen yeterli olmuyor.", "usb"),
        ("Fotoğrafları USB'den bilgisayara aktarırken elektrik kesildi.", "usb"),
        ("Sunum dosyasını USB'ye kopyaladın mı, yoksa buluta mı attın?", "usb"),
        ("Eski belleği çıkarıp yeni USB'yi taktık.", "usb"),
        ("İşletim sistemi SSD'de yüklü olunca bilgisayar saniyeler içinde açılıyor.", "ssd"),
        ("Büyük video projelerini SSD'den okumak çok zaman kazandırıyor.", "ssd"),
        ("Bilgisayarcı eski diski söküp yerine hızlı bir SSD'yi taktı.", "ssd"),
        ("Yedekleme için harici SSD'ye geçmek mantıklı bir karar oldu.", "ssd"),
        ("Televizyona HDMI kablosuyla bağlanıp sunumu başlattık.", "hdmi"),
        ("Eski monitörde HDMI girişi olmadığı için dönüştürücü aldık.", "hdmi"),
        ("Yeni HDMI kablosu ses ve görüntüyü tek seferde taşıyor.", "hdmi"),
        ("Konferans salonundaki HDMI bağlantısını prova sırasında test ettik.", "hdmi"),
        ("Menüyü görmek için masadaki QR kodu telefonunla okutabilirsin.", "qr_kod"),
        ("Müze girişinde QR kodlu biletler sırayı bayağı hızlandırdı.", "qr_kod"),
        ("Kargo teslim alırken telefondaki QR kodu görevliye gösterdim.", "qr_kod"),
        ("Ödeme ekranında QR kod okunmayınca ekran parlaklığını açtık.", "qr_kod"),
        ("Dağ yolunda GPS sinyali birkaç dakikalığına kayboldu.", "gps"),
        ("Kurye GPS verilerine göre beş dakika içinde kapımızda olacak.", "gps"),
        ("Bisiklet rotamızı GPS ile kaydedip arkadaşlarla paylaştık.", "gps"),
        ("Bluetooth kulaklığım telefona otomatik olarak bağlandı.", "bluetooth"),
        ("Eski hoparlörde Bluetooth olmadığı için kablo kullandık.", "bluetooth"),
        ("Dosyayı Bluetooth üzerinden göndermek oldukça pratik oldu.", "bluetooth"),
        ("Otomobildeki Bluetooth bağlantısı aramaları güvenle yanıtlamamızı sağlıyor.", "bluetooth"),
        ("Şifre değiştirme uyarısını dikkate alıp daha güçlü bir şifre belirledim.", "sifre"),
        ("Ortak bilgisayarlarda şifreyi tarayıcıya kaydetmemek gerekiyor.", "sifre"),
        ("Gece yarısı başlayan güncelleme sabah erkenden tamamlandı.", "guncelleme"),
        ("Güvenlik güncellemesi yapılmadığı için bazı eklentiler çalışmadı.", "guncelleme"),
        ("Haftalık yedekleme işlemi otomatik olarak gece yarısı başlıyor.", "yedekleme"),
        ("Tarayıcı geçmişini temizleyince sayfalar daha çabuk yüklendi.", "tarayici"),
        ("Yeni reklam engelleyici eklenti tarayıcıyı epey rahatlattı.", "eklenti"),
        ("Sunucu bakım çalışması nedeniyle site yarım saat kapalı kaldı.", "sunucu"),
        ("Sessiz çalışan mekanik klavye ofiste herkesin beğenisini topladı.", "klavye"),
        ("İkinci monitör kurunca rapor yazmak çok kolaylaştı.", "monitör"),
        ("Gürültü önleyici kulaklık metroda müzik dinlerken harika oluyor.", "kulaklık"),
        ("Seyahate çıkarken yedek adaptörü çantama koymayı unutmuşum.", "adaptör"),
        ("Telefonun şarjı yüzde beşe düşünce güç tasarrufu modunu açtım.", "sarj"),
        ("Batarya sağlığı düşünce serviste yenisiyle değiştirdiler.", "batarya"),
        ("Toplantıdan önce kamera ve mikrofon ayarlarını kontrol et!", "kamera"),
        ("Konuşmacının mikrofonu kapalı kalınca salon bir süre ses alamadı.", "mikrofon"),
    ]
    for s, foc in brand_direct:
        _add_unique(bucket, seen, s, 'modern_teknoloji', foc)

    openers_past = [
        "Dün akşam", "Sabah erkenden", "Öğle arasında", "Toplantıdan sonra",
        "Hafta başında", "Geçen cuma", "İşteyken", "Evde çalışırken",
        "Yolculuk sırasında", "Biraz önce", "Okuldan dönünce", "Gece geç saatte",
        "Mola verince", "Dersten çıkınca", "Kahve içerken", "Kütüphanede otururken",
        "Bilgisayarı açınca", "Hatırlayınca", "Eve gelir gelmez", "Sınavdan sonra",
    ]
    tech_actions_past = [
        "yeni güvenlik şifremi güncelledim.",
        "ekran görüntüsünü WhatsApp'tan gönderdim.",
        "eğitim videosunu YouTube'dan indirdim.",
        "paylaştığın fotoğrafı Instagram'da beğendim.",
        "tavsiye edilen belgeseli Netflix'te açtım.",
        "sabah yürüyüş listesini Spotify'da oluşturdum.",
        "proje klasörünü GitHub'da inceledim.",
        "sunum bağlantısını Discord'da paylaştım.",
        "sınav takvimini Telegram'dan aldım.",
        "yakındaki nöbetçi eczaneyi Google'da arattım.",
        "fotoğrafları iPhone'dan bilgisayara aktardım.",
        "yeni sürümü Android'de test ettim.",
        "ofisteki Wi-Fi'ye telefonumu bağladım.",
        "imzalı faturayı PDF'de kontrol ettim.",
        "gider tablosunu Excel'de düzenledim.",
        "müşteriyle Zoom'da kısa bir görüşme yaptım.",
        "sunucu günlüğünü Linux'ta inceledim.",
        "yazıcı sürücüsünü Windows'ta yeniledim.",
        "veri dosyasını Python'da analiz ettim.",
        "yedek arşivi USB'ye kopyaladım.",
        "video dosyalarını harici SSD'ye taşıdım.",
        "televizyonu HDMI kablosuyla dizüstü bilgisayara bağladım.",
        "otopark ücretini QR kod okutarak ödedim.",
        "dağ kulübesinin yerini GPS ile işaretledim.",
        "kulaklığımı Bluetooth üzerinden tablete eşleştirdim.",
        "bilgisayarın yedekleme ayarlarını gözden geçirdim.",
        "tarayıcıdaki gereksiz eklentileri kaldırdım.",
        "klavye ile monitörün tozunu sildim.",
        "yedek adaptörü ve şarj kablosunu çantama koydum.",
        "kamerayı temizleyip mikrofon sesini denedim.",
    ]
    _expand(
        bucket, seen,
        ["{op} {act}"],
        {'op': openers_past, 'act': tech_actions_past},
        'modern_teknoloji', 'tek_gunluk_gecmis', rng, limit=300,
    )

    # Semantically matched future sentences by team type
    dev_subjects = ["Yazılımcılar", "Teknik ekip", "Geliştiriciler", "Stajyerler", "Mühendisler"]
    dev_acts = [
        "son sürümü GitHub'a gönderecek.",
        "yedek sunucuyu Linux'a kuracak.",
        "yeni güncellemeyi Windows'ta deneyecek.",
        "otomasyon betiğini Python'da geliştirecek.",
        "kayıtları şifreli USB'de saklayacak.",
        "verileri yeni SSD'ye aktaracak.",
        "testi hem iPhone'da hem Android'de çalıştıracak.",
        "misafir ağındaki Wi-Fi'yi güncelleyecek.",
    ]
    _expand(bucket, seen, ["{s} {a}"], {'s': dev_subjects, 'a': dev_acts},
            'modern_teknoloji', 'tek_gelecek', rng, limit=40)

    office_subjects = ["Ekibimiz", "Yöneticiler", "Meslektaşlarım", "Organizasyon ekibi", "Tasarımcılar", "Proje grubu"]
    office_acts = [
        "dosyaları WhatsApp'tan paylaşacak.",
        "raporu PDF'ye dönüştürüp arşivleyecek.",
        "tabloları Excel'de birleştirecek.",
        "değerlendirme toplantısını Zoom'da gerçekleştirecek.",
        "projektörü HDMI kablosuyla bağlayacak.",
        "etkinlik afişini Instagram'a yükleyecek.",
        "canlı yayını YouTube'da başlatacak.",
        "rota bilgisini Google'da kontrol edecek.",
    ]
    _expand(bucket, seen, ["{s} {a}"], {'s': office_subjects, 'a': office_acts},
            'modern_teknoloji', 'tek_gelecek', rng, limit=48)

    social_subjects = ["Arkadaşlarım", "Öğrenciler", "Kardeşlerim", "Kuzenlerim", "Komşularımız", "Gönüllüler", "Katılımcılar"]
    social_acts = [
        "yeni belgeseli Netflix'ten izleyecek.",
        "akşamki yürüyüş listesini Spotify'dan seçecek.",
        "soru cevap saatini Discord'da yapacak.",
        "ders duyurularını Telegram'dan iletecek.",
        "buluşma konumunu WhatsApp'tan atacak.",
        "etkinlik fotoğraflarını Instagram'a yükleyecek.",
        "konser kaydını YouTube'dan açacak.",
        "otopark ücretini QR kodla ödeyecek.",
    ]
    _expand(bucket, seen, ["{s} {a}"], {'s': social_subjects, 'a': social_acts},
            'modern_teknoloji', 'tek_gelecek', rng, limit=56)

    q_verbs = [
        "WhatsApp'tan gelen belgeyi açabildin mi?",
        "YouTube'da izlediğin kurs gerçekten faydalı mı?",
        "Instagram'a yüklediğin video neden sessiz çıktı?",
        "Netflix'te Türkçe altyazılı yeni film var mı?",
        "Spotify'da çevrim dışı dinleme modu açık mı?",
        "GitHub'dan indirdiğin paket sorunsuz kuruldu mu?",
        "Discord'da sesin neden bu kadar derinden geliyor?",
        "Telegram'daki anket sonuçlarını gördün mü?",
        "Google'da bu müzenin giriş ücretini bulabildin mi?",
        "iPhone'da pil yüzdesi hâlâ çabuk düşüyor mu?",
        "Android'de bu uygulamanın bildirimi geliyor mu?",
        "Evdeki Wi-Fi'nin yeni şifresini not aldın mı?",
        "Sözleşmeyi PDF'den kontrol ettikten sonra imzaladın mı?",
        "Excel'deki son sütun formülünü düzelttin mi?",
        "Zoom'da mikrofonunu kapatmayı unutmuş olabilir misin?",
        "Linux'ta bu yazıcı sürücüsü otomatik tanınıyor mu?",
        "Windows'ta gece ışığı ayarını kullanıyor musun?",
        "Python'da yazdığın kod büyük dosyalarda hızlı mı?",
        "Sunumu USB'ye mi koydun, yoksa buluta mı attın?",
        "Harici SSD'yi çantana koymadan önce çıkardın mı?",
        "Bilgisayardaki HDMI çıkışı televizyonu görüyor mu?",
        "Kafedeki QR kodu telefonun kamerasıyla okuttun mu?",
        "Arabada GPS bağlantısı yine kesildi mi?",
        "Bluetooth kulaklığının şarjı tamamen doldu mu?",
        "Bilgisayarın batarya ömrü kaç saat gidiyor?",
        "Yeni monitörün rengini gözüne göre ayarladın mı?",
        "Klavyenin boşluk tuşu hâlâ takılıyor mu?",
        "Sunucu yedeği bu gece otomatik alınacak mı?",
        "Tarayıcının son güncellemesini yaptın mı?",
        "Eski adaptörle telefonunu şarj etmen güvenli mi?",
    ]
    tech_q_prefixes = [
        "Sormak istiyorum,", "Merak ettim,", "Acaba", "Sahi,",
        "Kontrol ettin mi,", "Bu arada,",
    ]
    for q in q_verbs:
        _add_unique(bucket, seen, q, 'modern_teknoloji', 'tek_soru')
    _expand(
        bucket, seen,
        ["{p} {q_low}"],
        {'p': tech_q_prefixes, 'q_low': [_lower_first_tr(q) for q in q_verbs]},
        'modern_teknoloji', 'tek_soru', rng, limit=130,
    )

    passive_items = [
        "Sistem güncellemesi bu gece tamamlandı.",
        "Güvenlik şifresi otomatik olarak yenilendi.",
        "Veri yedeklemesi harici SSD'ye alındı.",
        "Yeni eklenti tarayıcıya başarıyla kuruldu.",
        "Ana sunucu sabah saatlerinde yeniden başlatıldı.",
        "Eski klavye yenisiyle değiştirildi.",
        "Ofisteki monitör teknisyen tarafından kalibre edildi.",
        "Kablosuz kulaklık garanti kapsamında onarıldı.",
        "Telefon bataryası yetkili serviste yenilendi.",
        "Toplantı kamerası güncellemeden sonra daha net çalışıyor.",
        "Yedek mikrofon konferans salonunda hazır bekletiliyor.",
        "Hızlı adaptör kargo paketiyle öğleden sonra ulaştı.",
        "Yeni tarayıcı daha az bellek tüketiyor.",
        "QR kod etiketi masa köşesine yapıştırıldı.",
        "GPS cihazı aracın ön camına sabitlendi.",
        "HDMI kablosu dolaptaki siyah kutuya kaldırıldı.",
        "Bluetooth hoparlör bahçe masasına taşındı.",
        "PDF raporu müdürlük makamına iletildi.",
        "Excel tablosu muhasebe ekibiyle paylaşıldı.",
        "USB bellek danışma masasında unutulmuş.",
    ]
    for s in passive_items:
        _add_unique(bucket, seen, s, 'modern_teknoloji', 'tek_edilgen')

    tech_compounds = [
        ("Şarjım bitmek üzere olduğu için", "telefonu uçak moduna aldım"),
        ("İnternet hızı düşünce", "Wi-Fi'yi kapatıp mobil veriye geçtim"),
        ("Kulaklığı evde unuttuğumdan", "videoları sessiz izlemek zorunda kaldım"),
        ("Sunucu yanıt vermeyince", "sayfayı birkaç kez yeniledim"),
        ("Eklenti çakışma yapınca", "tarayıcıyı güvenli modda başlattım"),
        ("Batarya çabuk tükendiğinden", "ekran parlaklığını yarıya indirdim"),
        ("Klavye ıslanınca", "bilgisayarı hemen kapatıp fişten çektim"),
        ("Mikrofon sesi kısık kalınca", "herkes ekrana doğru eğildi"),
        ("Dosya boyutu büyük olduğu için", "bağlantıyı Telegram'dan yolladım"),
        ("Kamera görüntüsü bulanıklaşınca", "merceği yumuşak bir bezle sildim"),
        ("Güncelleme yarım kaldığı için", "bilgisayarı yeniden başlatmadım"),
        ("Adaptör çok ısınınca", "prizden çıkarıp soğumasını bekledim"),
        ("QR kod ekranı açılmayınca", "görevliye rezervasyon numaramı söyledim"),
        ("GPS yanlış sokağı gösterince", "çevredeki bir esnafa adres sordum"),
        ("Bluetooth bağlantısı kesilince", "cihazları yeniden eşleştirdik"),
        ("USB belleği göremediği için", "bilgisayardaki diğer girişi denedik"),
        ("PDF sayfası ters görününce", "programdan döndürüp tekrar kaydettim"),
        ("Excel formülü hata verince", "hücre biçimini sayıya çevirdik"),
        ("Zoom bağlantısı yavaşlayınca", "kameraları kapatıp sese odaklandık"),
        ("SSD dolmaya başladığından", "eski videoları arşiv diskine aktardım"),
        ("HDMI sinyali gelmeyince", "televizyonun kaynak ayarını değiştirdik"),
        ("Linux güncellenmediği için", "paket listesini önce yeniledim"),
        ("Windows mavi ekran verince", "kurtarma menüsünden geri yükledik"),
        ("Python paketi eksik çıkınca", "sanal ortamı tekrar kurduk"),
        ("Yedekleme alınmadığı için", "proje klasörünü hemen buluta attım"),
    ]
    tech_endings_alt = [
        "sorun kısa sürede çözüldü.",
        "ekip de aynı yolu izledi.",
        "böylece veri kaybı önlendi.",
        "işimiz sandığımızdan çabuk bitti.",
        "aynı adımı bir kenara not ettik.",
        "ardından çalışma kaldığı yerden sürdü.",
    ]
    for cond, main in tech_compounds:
        _add_unique(bucket, seen, f"{cond} {main}.", 'modern_teknoloji', 'tek_bilesik')
        for end in rng.sample(tech_endings_alt, 3):
            _add_unique(bucket, seen, f"{cond} {main}, {end}", 'modern_teknoloji', 'tek_bilesik')

    tech_exclamations = [
        "Sakın şifreni kimseyle mesaj üzerinden paylaşma!",
        "Unutmadan bilgisayarındaki önemli belgeleri yedekle!",
        "Harika bir güncelleme gelmiş, arayüz çok hızlanmış!",
        "Lütfen toplantıya girmeden önce mikrofonunu kontrol et!",
        "Dikkat et, bu bağlantı güvenilir görünmüyor!",
        "Keşke yedek adaptörü de sırt çantama koysaydım!",
        "Ne kadar kullanışlı bir eklenti bulmuşsun!",
        "Hemen Zoom odasına katıl, sunum başlamak üzere!",
        "Mutlaka Python derslerindeki örnekleri tek tek dene!",
        "Acele etme, dosyaların GitHub'a yüklenmesi birkaç dakika sürer!",
        "Bakalım yeni SSD bilgisayarı ne kadar hızlandıracak!",
        "Aferin, bütün tabloları Excel'de hatasız düzenlemişsin!",
        "Şaşırtıcı ama eski telefon Android'de hâlâ akıcı çalışıyor!",
        "Görmelisin, yeni monitörün renkleri bayağı canlı!",
        "İnanılmaz, HDMI kablosunu değiştirince görüntü tertemiz oldu!",
        "Tamam, akşamki buluşma bağlantısını Discord'dan yollarım!",
        "Nihayet WhatsApp'taki eski fotoğraf arşivini düzenleyebildim!",
        "Acaba YouTube'da bu tamirin daha kısa bir videosu var mı?",
        "Çabuk ol, kurye GPS'te sokağın başında görünüyor!",
        "Mümkünse sunumu PDF olarak da e-postama ekler misin?",
    ]
    for ex in tech_exclamations:
        _add_unique(bucket, seen, ex, 'modern_teknoloji', 'tek_unlem')

    all_names = [
        "Emre", "Burak", "Kerem", "Mert", "Arda", "Tolga", "Kaan", "Deniz", "Cem", "Onur", "Barış", "Yusuf",
        "Selin", "Elif", "Defne", "Zeynep", "Ece", "Buse", "Derya", "Melis", "Pınar", "Ceren", "Aslı", "İrem",
    ]
    brand_acts = [
        "yeni çektiği videoyu YouTube'a yükledi.",
        "arkadaşlarına WhatsApp'tan mesaj bıraktı.",
        "tatil fotoğraflarını Instagram'da paylaştı.",
        "akşamki filmi Netflix'ten seçti.",
        "çalışma listesini Spotify'da açtı.",
        "son kodları GitHub'a gönderdi.",
        "toplantı odasını Discord'da oluşturdu.",
        "notları Telegram'dan gruba iletti.",
        "kafenin adresini Google'da buldu.",
        "rehberini eski iPhone'dan aktardı.",
        "aynı uygulamayı Android'e kurdu.",
        "evdeki Wi-Fi'yi telefona tanımladı.",
        "bilet çıktısını PDF'de sakladı.",
        "aylık listeyi Excel'de güncelledi.",
        "ders oturumuna Zoom'da katıldı.",
        "komut satırını Linux'ta öğrendi.",
        "dosya paylaşımını Windows'ta açtı.",
        "ilk denemesini Python'da yazdı.",
        "müzik arşivini USB'ye kaydetti.",
        "oyunları hızlı SSD'ye taşıdı.",
    ]
    _expand(
        bucket, seen,
        ["{n} {act}"],
        {'n': all_names, 'act': brand_acts},
        'modern_teknoloji', 'tek_kisi', rng, limit=240,
    )


# ---------------------------------------------------------------------------
# 2. modern_gunluk (strictly semantically matched)
# ---------------------------------------------------------------------------

def _build_daily_sentences(bucket: list[dict[str, str]], seen: set[str], rng: random.Random) -> None:
    travel_direct = [
        ("Havalimanına varmadan önce pasaport ve biletlerimizi çantamızda kontrol ettik.", "ulasim"),
        ("Bagaj teslim sırası uzun olunca uçağa yetişmek için hızlı yürüdük.", "ulasim"),
        ("Valiz tekerleği kaldırımda takılınca biraz yavaşladık.", "ulasim"),
        ("Dış hatlar terminali sabahın ilk saatlerinde bile oldukça kalabalıktı.", "ulasim"),
        ("Otel rezervasyonunu iki hafta önceden internetten onaylatmıştık.", "ulasim"),
        ("Resepsiyondaki görevli bize şehir haritasını ve oda kartını verdi.", "ulasim"),
        ("Sahildeki küçük pansiyon temiz ve sessizdi, manzarası da güzeldi.", "ulasim"),
        ("Belediye otobüsü kavşaktaki trafik yüzünden on dakika gecikti.", "ulasim"),
        ("Mahalleden geçen minibüs her sabah aynı saatte kalkıyor.", "ulasim"),
        ("Tramvay hattında bakım olduğu için yolcular otobüse yönlendirildi.", "ulasim"),
        ("Metro istasyonunda inip aktarma yapmak çok kolay oldu.", "ulasim"),
        ("Tren üçüncü perondan hareket edecek, anonsu duydunuz mu?", "ulasim"),
        ("Yağmur bastırınca eve taksi ile dönmeye karar verdik.", "ulasim"),
        ("Bisiklet yolunu kullanarak sahil boyunca keyifle sürdük.", "ulasim"),
        ("Motosiklet sürücüsü kaskını takıp trafikte dikkatle ilerledi.", "ulasim"),
        ("Otomobili kapalı otoparka bırakıp yürüyerek çarşıya çıktık.", "ulasim"),
        ("Kavşaktaki ışıklar bozulunca polis trafiği elle yönlendirdi.", "ulasim"),
        ("Güzergâh değişikliği tabelasını görünce yan sokaktan devam ettik.", "ulasim"),
        ("Hafta sonu gezisi için alternatif bir rota çizdik.", "ulasim"),
        ("Yaz tatili boyunca Ege kıyılarında uzun bir seyahate çıktık.", "ulasim"),
        ("Dönüş bileti almayı unuttuğum için gişede tekrar sıra bekledim.", "ulasim"),
        ("Tatil çantasını hazırlarken şemsiyeyi ve terliği de içine koydum.", "ulasim"),
        ("Otoparkta yer bulamayınca bir üst kata çıkmak zorunda kaldık.", "ulasim"),
        ("Metroda kalabalık artınca yaşlı amcaya yer verdim.", "ulasim"),
        ("Havalimanındaki bekleme salonunda kahve içip dergi okuduk.", "ulasim"),
        ("Pasaport kontrolü düşündüğümüzden çok daha çabuk bitti.", "ulasim"),
        ("Bagaj etiketi koptuğu için görevli yeni bir etiket bastı.", "ulasim"),
        ("Bu rota hem daha kısa hem de manzarası çok daha güzel.", "ulasim"),
        ("İstasyondaki dijital panoda trenlerin varış saatleri yazıyor.", "ulasim"),
        ("Sabah trafiğinde sıkışmamak için evden yarım saat erken çıktık.", "ulasim"),
    ]
    for s, foc in travel_direct:
        _add_unique(bucket, seen, s, 'modern_gunluk', foc)

    travel_times = [
        "Sabah altıda", "Öğleden sonra", "Akşamüstü", "Dün gece", "Yarın sabah",
        "Pazartesi günü", "Cumartesi öğlen", "Pazar akşamı", "Hafta başında",
        "İş çıkışında", "Okul yolunda", "Yağmur dinince", "Hava açınca",
    ]
    travel_past_clauses = [
        "bagajları resepsiyona emanet edip şehri gezdik.",
        "otel rezervasyonunu uzatmak için görevliyle konuştuk.",
        "metro peronunda treni üç dakika bekledik.",
        "bisikleti apartman otoparkındaki rafa kilitledik.",
        "otobüs güzergâhı değiştiği için erken indik.",
        "kavşaktaki yoğun trafik yüzünden randevuya geciktik.",
        "motosiklet yerine otomobille yola çıktık.",
        "pansiyonda kahvaltı yapıp sahil rotasına yürüdük.",
        "valizleri bagaja yerleştirip tatile doğru yola koyulduk.",
        "minibüs durağında biraz bekleyip taksi çağırdık.",
        "pasaport ve kimlik belgelerini ayrı dosyada sakladık.",
        "seyahat planımızı son hava durumuna göre düzenledik.",
        "biletlerimizi telefondan gösterip perona geçtik.",
        "havalimanından terminale ücretsiz servisle geçtik.",
    ]
    _expand(bucket, seen, ["{t} {c}"], {'t': travel_times, 'c': travel_past_clauses},
            'modern_gunluk', 'ulasim', rng, limit=180)

    home_direct = [
        ("Apartman girişindeki asansör arızalandığı için merdivenleri kullandık.", "ev_alisveris"),
        ("Koridordaki ampul yanınca komşumuz yedek ampul getirdi.", "ev_alisveris"),
        ("Balkondaki saksıları suladıktan sonra sandalyeleri içeri aldım.", "ev_alisveris"),
        ("Yeni gardırop odaya tam sığdı, kanepeyi de pencere önüne çektik.", "ev_alisveris"),
        ("Mobilya kurulumu için gelen usta bütün vidaları dikkatle sıktı.", "ev_alisveris"),
        ("Kış gelmeden önce kombi ve klima bakımını yaptırdık.", "ev_alisveris"),
        ("Mutfak tesisatı yenilendiği için prizlerin yeri de değişti.", "ev_alisveris"),
        ("Buzdolabı çok ses çıkarınca teknik servisi aradık.", "ev_alisveris"),
        ("Çamaşır makinesi sıkma programında biraz sarsılarak çalışıyor.", "ev_alisveris"),
        ("Bulaşık makinesi boşalınca fincanları dolaba yerleştirdim.", "ev_alisveris"),
        ("Mikrodalga fırında yemeği ısıtırken kapağını kapalı tutun.", "ev_alisveris"),
        ("Elektrik kesilince bütün prizlerdeki cihazları kapattık.", "ev_alisveris"),
        ("Marketten deterjan, şampuan ve hijyen malzemeleri aldık.", "ev_alisveris"),
        ("Çantamda el kremi, küçük bir parfüm ve deodorant her zaman bulunur.", "ev_alisveris"),
        ("Eve girer girmez terlik giyip pijamalarımı değiştirdim.", "ev_alisveris"),
        ("Lacivert pantolon ile beyaz gömlek toplantıya çok yakıştı.", "ev_alisveris"),
        ("Hava serinleyince tişörtün üzerine ince bir ceket aldım.", "ev_alisveris"),
        ("Yağmurlu günde şemsiye almadan çıktığım için iyice ıslandım.", "ev_alisveris"),
        ("Alışveriş poşeti ağırlaşınca evin önüne kadar dinlenerek yürüdüm.", "ev_alisveris"),
        ("Kasa fişi ile fatura garantili ürünlerde mutlaka saklanmalı.", "ev_alisveris"),
        ("Mağazadaki kampanya bitmeden taksit seçeneklerini inceledik.", "ev_alisveris"),
        ("Kargo paketi hasarlı gelince iade talebi oluşturduk.", "ev_alisveris"),
        ("Ödeme makbuzu e-posta adresime birkaç dakika içinde ulaştı.", "ev_alisveris"),
        ("Kek tarifinde iki yüz gram şeker ve yarım litre süt gerekiyor.", "mutfak"),
        ("Elma kasası yaklaşık beş kilogram geliyor, ikiye bölüp taşıyalım.", "mutfak"),
        ("Dolap boşluğunu ölçtük, tam doksan santimetre genişliğinde çıktı.", "mutfak"),
        ("Çorbaya biraz tuz ve sevdiğin baharatlardan ekleyebilirsin.", "mutfak"),
        ("Akşam yemeğinde yeşil salata ile domates soslu makarna var.", "mutfak"),
        ("Sabah kahvaltısında peynirli omlet ve taze sandviç hazırladık.", "mutfak"),
        ("Tatlı olarak ev yapımı profiterol ve fıstıklı baklava seçtik.", "mutfak"),
        ("Pazardan mevsim sebze ve meyvelerini taze taze aldık.", "mutfak"),
        ("Salataya ince doğranmış maydanoz ve bir diş sarımsak çok yakışıyor.", "mutfak"),
        ("Fırında baharatlı karnabahar ile zeytinyağlı fasulye pişirdim.", "mutfak"),
        ("Şeker tüketimini azaltınca kendimi daha dinç hissettim.", "mutfak"),
        ("Kızartma yerine buharda sebze hazırlamak çok daha hafif oluyor.", "mutfak"),
        ("Tencereye bir litre sıcak su ekleyip altını kıstık.", "mutfak"),
        ("Gömleğimi ütülerken elektrik tekrar gidince işim yarım kaldı.", "ev_alisveris"),
        ("Kargoyu teslim alınca fişini ve garanti belgesini dosyaya koydum.", "ev_alisveris"),
        ("Bu deterjan lekeleri düşük sıcaklıkta bile rahatça çıkarıyor.", "ev_alisveris"),
        ("Sandviç ekmeğini fırında hafifçe ısıtınca daha çıtır oldu.", "mutfak"),
    ]
    for s, foc in home_direct:
        _add_unique(bucket, seen, s, 'modern_gunluk', foc)

    # Domain-matched home/cleaning/shopping/kitchen expansions
    clean_openers = ["Temizlik sırasında", "Hafta sonu evde", "Bayram öncesi", "Bahar temizliğinde", "Taşınırken", "Sabah erken saatte"]
    clean_clauses = [
        "apartman merdivenleri ve koridorlar tertemiz süpürüldü.",
        "asansörün yanındaki priz ve ampul ustaca onarıldı.",
        "balkondaki sandalye ve küçük kanepe örtüldü.",
        "gardırop ile mobilyaların yerini birlikte değiştirdik.",
        "kombi ayarını düşürüp klimayı kapalı konuma aldık.",
        "buzdolabı raflarını sirke ve bezle sildik.",
        "çamaşır makinesi ile bulaşık makinesini sırayla çalıştırdık.",
        "mikrodalga fırının içini nemli süngerle temizledik.",
        "şampuan, deterjan ve dezenfektanı alt dolaba dizdik.",
        "krem, parfüm ve deodorant şişelerini banyo rafına koyduk.",
        "terlik, pijama ve tişörtleri ayrı sepetlerde topladık.",
        "pantolon, gömlek ve ceketleri askılara yerleştirdik.",
        "şemsiyeyi kapı arkasına, bez poşetleri de çekmeceye astık.",
    ]
    _expand(bucket, seen, ["{o} {c}"], {'o': clean_openers, 'c': clean_clauses},
            'modern_gunluk', 'ev_temizlik', rng, limit=80)

    shop_openers = ["Alışverişe çıkınca", "Pazarda dolaşırken", "İndirim günlerinde", "İnternetten sipariş verirken", "Faturayı incelerken", "Bayram alışverişinde"]
    shop_clauses = [
        "kargo makbuzu, garanti belgesi ve kasa fişini sakladık.",
        "kampanya fiyatıyla taksitli alışveriş yapıp iade koşulunu sorduk.",
        "iki kilogram meyve, bir kilogram sebze ve taze maydanoz aldık.",
        "sarımsak, karnabahar ve yeşil fasulyeyi alışveriş sepetine ekledik.",
        "üç yüz gram makarna, tuz ve birkaç paket baharat seçtik.",
        "şampuan, deterjan ve kokusuz hijyen ürünleri aldık.",
    ]
    _expand(bucket, seen, ["{o} {c}"], {'o': shop_openers, 'c': shop_clauses},
            'modern_gunluk', 'alisveris', rng, limit=40)

    kitchen_openers = ["Mutfakta çalışırken", "Akşam yemeğinden önce", "Misafirler gelmeden", "Hafta sonu sabahında", "Öğle molasında", "Tarifi denerken"]
    kitchen_clauses = [
        "salata, omlet ve peynirli sandviçten oluşan bir kahvaltı hazırladık.",
        "misafirlere taze baklava ile soğuk profiterol ikram ettik.",
        "üç yüz gram makarna, tuz ve baharatla hızlı bir yemek yaptık.",
        "sarımsak, karnabahar ve yeşil fasulyeyi fırın tepsisine dizdik.",
        "iki kilogram meyveyi yıkayıp geniş tabağa yerleştirdik.",
        "taze maydanozla süslediğimiz çorbayı sıcak sıcak servis ettik.",
        "kek için iki yüz gram şeker ve yarım litre süt ölçtük.",
    ]
    _expand(bucket, seen, ["{o} {c}"], {'o': kitchen_openers, 'c': kitchen_clauses},
            'modern_gunluk', 'mutfak', rng, limit=45)

    life_direct = [
        ("Hastanede muayene sıramız gelince doktor tansiyonumu ölçtü.", "saglik"),
        ("Diş kliniğinden telefonla yeni bir randevu oluşturdum.", "saglik"),
        ("Eczanedeki görevli reçetedeki ilaçları nasıl kullanacağımı anlattı.", "saglik"),
        ("Ameliyat öncesinde anestezi uzmanı bütün soruları sabırla yanıtladı.", "saglik"),
        ("Erken teşhis sayesinde tedavi süreci çok daha rahat geçti.", "saglik"),
        ("Hemşire yarayı temizleyip özenle pansuman yaptı.", "saglik"),
        ("Ateşini termometre ile ölçtük, şükür ki normal çıktı.", "saglik"),
        ("Röntgen ve kan tahlili sonuçları öğleden sonra sisteme yüklenecek.", "saglik"),
        ("Mevsim geçişinde vitamin alırken alerji geçmişini doktora söylemelisin.", "saglik"),
        ("Ellerimizi sık yıkamak ve dezenfektan kullanmak hijyen için önemli.", "saglik"),
        ("Üniversite son sınıfta mühendislik bürosunda staj yapmaya başladım.", "is_okul"),
        ("Fakülte binasının önündeki törende diplomalarımızı aldık.", "is_okul"),
        ("Kütüphanede sessizce çalışırken sınav notlarımı temize çektim.", "is_okul"),
        ("Laboratuvardaki kimya deneyi beklediğimizden daha ilginç sonuçlandı.", "is_okul"),
        ("Matematik ve geometri dersinde üçgen ile dikdörtgen alanlarını işledik.", "is_okul"),
        ("Dairenin çevresini hesaplarken pi sayısını kullandık.", "is_okul"),
        ("Uzun paragrafı birkaç cümlede özetlemek iyi bir pratik oldu.", "is_okul"),
        ("Yarınki sunum ve proje raporu için bütçe tablolarını gözden geçirdik.", "is_okul"),
        ("Muhasebe departmanı yeni sözleşme ve teklif dosyalarını onayladı.", "is_okul"),
        ("Müşteri memnuniyeti bizim için her zaman ilk prensip oldu.", "is_okul"),
        ("Mühendis ile mimar şantiyede plan ve kontrol çizimlerini inceledi.", "is_okul"),
        ("Avukat sözleşmedeki küçük bir problemi toplantıdan önce fark etti.", "is_okul"),
        ("Öğretmen ve profesör ortak seminerde tecrübelerini paylaştı.", "is_okul"),
        ("Teknisyen ile personel yeni organizasyon şeması üzerinde anlaştı.", "is_okul"),
        ("Ekipteki iyi koordinasyon ve doğru strateji performansı yükseltti.", "is_okul"),
        ("Bu ürün yüksek standartlara uygun üretildi, gönül rahatlığıyla tavsiye ederim.", "is_okul"),
        ("Eski stokların tasfiye süreci ay sonunda tamamlanacak.", "is_okul"),
        ("Mesela bugün toplantıda çok enteresan ve orijinal bir fikir çıktı.", "kultur"),
        ("Bu ceket sana farklı bir stil katmış, hem de oldukça pratik.", "kultur"),
        ("Program beklediğimizden erken bitince kalan zamanda prova yaptık.", "kultur"),
        ("Yeni tiyatro oyununun senaryosu prova sırasında biraz kısaltıldı.", "kultur"),
        ("Akşamki sinema biletimizi alıp salona erken geçtik.", "kultur"),
        ("Açık hava konseri başladığında orkestra harika bir parça çaldı.", "kultur"),
        ("Hafta sonu modern sanat sergisini ve arkeoloji müzesini gezdik.", "kultur"),
        ("Sabah kahvesiyle gazete ve aylık bilim dergisi okumayı seviyorum.", "kultur"),
        ("Ünlü yazarla yapılan röportaj derginin son sayısında yayımlandı.", "kultur"),
        ("Fotoğraf sergisindeki eski sokak kareleri beni çok etkiledi.", "kultur"),
        ("Dün çektiğimiz kısa video sosyal medyada çok ilgi gördü.", "kultur"),
        ("Spor salonunda yapılan düzenli antrenman turnuvada meyvesini verdi.", "kultur"),
        ("Stadyum tıklım tıklım dolunca maç atmosferi bayağı heyecanlı oldu.", "kultur"),
        ("Okul takımımız voleybol ve basketbol turnuvasında finale kaldı.", "kultur"),
        ("Satranç oynarken acele etmeden her hamleyi iki kez düşünmek gerekiyor.", "kultur"),
        ("Bahçedeki taşların arasında yavaşça yürüyen bir kaplumbağa gördük.", "doga"),
        ("Çiçeklerin üzerinde renkli bir kelebek sessizce uçuşuyordu.", "doga"),
        ("Yağmurdan sonra gökyüzünde parlak bir gökkuşağı belirdi.", "doga"),
        ("Gürültülü sokaktan içeri girince evin sessizliği bana iyi geldi.", "gunluk"),
        ("Gecikmeli kalkan uçak yüzünden toplantının başını kaçırdım.", "gunluk"),
        ("Dün gece gökyüzünde acayip parlak bir yıldız gördük.", "doga"),
        ("Bu şehir bahar aylarında bayağı güzel oluyor.", "gunluk"),
    ]
    for s, foc in life_direct:
        _add_unique(bucket, seen, s, 'modern_gunluk', foc)

    # Strictly domain-matched role/action groups
    health_roles = ["Doktor", "Hemşire", "Eczacı", "Klinik görevlisi", "Nöbetçi hekim", "Uzman doktor"]
    health_acts = [
        "hastane koridorunda randevu listesini kontrol etti.",
        "klinikte hastanın tansiyonunu ve ateşini ölçtü.",
        "reçetedeki vitamin ve alerji ilacını hazırladı.",
        "muayene sonunda yeni tahlil ve röntgen istedi.",
        "tedavi planını hastaya sade bir dille anlattı.",
        "yarayı temizleyip özenle pansuman yaptı.",
    ]
    _expand(bucket, seen, ["{r} {a}"], {'r': health_roles, 'a': health_acts},
            'modern_gunluk', 'saglik', rng, limit=40)

    work_roles = ["Mühendis", "Mimar", "Avukat", "Yönetici", "Muhasebeci", "Proje lideri", "Teknisyen", "İnsan kaynakları uzmanı"]
    work_acts = [
        "bütçe raporunu ve yeni teklif dosyasını inceledi.",
        "müşteri toplantısında proje stratejisini paylaştı.",
        "sözleşmedeki önemli maddeleri tek tek kontrol etti.",
        "organizasyon ve koordinasyon ekibine teşekkür etti.",
        "performans raporunu yüksek standartlara göre düzenledi.",
        "yılların tecrübesiyle ekibe değerli tavsiyeler verdi.",
        "plan doğrultusunda tasfiye takvimini güncelledi.",
    ]
    _expand(bucket, seen, ["{r} {a}"], {'r': work_roles, 'a': work_acts},
            'modern_gunluk', 'is', rng, limit=56)

    edu_roles = ["Öğretmen", "Profesör", "Araştırmacı", "Stajyer", "Asistan", "Kütüphane görevlisi"]
    edu_acts = [
        "üniversite laboratuvarındaki deneyi titizlikle yönetti.",
        "kütüphanede sunum için kısa bir özet hazırladı.",
        "geometri dersinde üçgen ve dikdörtgen örneklerini çözdü.",
        "öğrencilere paragraf yazarken pratik yöntemler gösterdi.",
        "fakülte bahçesinde yeni proje konusunu tartıştı.",
        "sınav öncesinde tüm programı baştan sona tekrarladı.",
    ]
    _expand(bucket, seen, ["{r} {a}"], {'r': edu_roles, 'a': edu_acts},
            'modern_gunluk', 'okul', rng, limit=40)

    culture_roles = ["Editör", "Rehber", "Yönetmen", "Sanatçı", "Fotoğrafçı", "Gazeteci"]
    culture_acts = [
        "tiyatro provasında sahne programını baştan sona gözden geçirdi.",
        "röportaj sırasında dergi için harika fotoğraflar çekti.",
        "konser öncesi orkestra ile son ses kontrolünü yaptı.",
        "sergi ve müze gezisinde katılımcılara rehberlik etti.",
        "sinema senaryosundaki küçük bir çelişkiyi düzeltti.",
        "yeni sergi için orijinal bir sunum hazırladı.",
    ]
    _expand(bucket, seen, ["{r} {a}"], {'r': culture_roles, 'a': culture_acts},
            'modern_gunluk', 'kultur', rng, limit=40)

    sport_roles = ["Antrenör", "Takım kaptanı", "Hakem", "Sporcu", "Beden eğitimi öğretmeni"]
    sport_acts = [
        "stadyumdaki antrenman öncesinde takıma planı anlattı.",
        "basketbol ve voleybol turnuvasının kurallarını duyurdu.",
        "satranç kulübündeki öğrencilere orijinal taktikler gösterdi.",
        "maç öncesinde ısınma hareketlerini düzenli yaptırdı.",
        "turnuva programını bütün takımlarla paylaştı.",
    ]
    _expand(bucket, seen, ["{r} {a}"], {'r': sport_roles, 'a': sport_acts},
            'modern_gunluk', 'spor', rng, limit=30)

    daily_qe = [
        "Bugün eczaneye uğrayıp reçetedeki kremi alabilir misin?",
        "Yarınki diş muayenesi randevun saat kaçtaydı?",
        "Bu pansumanı akşam yeniden değiştirmemiz gerekiyor mu?",
        "Tansiyon aleti ile termometre üst raftaki kutuda mı?",
        "Röntgen sonucu çıkmadan teşhis koymak mümkün mü?",
        "Hangi vitamin takviyesini doktor sana tavsiye etti?",
        "Bu kanepeyi pencereye yaklaştırsak oda ferahlar mı?",
        "Çamaşır makinesinin garantisi hâlâ devam ediyor mu?",
        "Faturayı ödedikten sonra makbuzu saklamayı unutma!",
        "İnanılmaz ama tüm sınıf geometri sınavından yüksek aldı!",
        "Ne güzel bir gökkuşağı çıktı, hemen pencereye bakın!",
        "Sakın gürültülü ortamda uzun süre yüksek sesle müzik dinleme!",
        "Lütfen laboratuvara girerken ellerini dezenfektanla temizle!",
        "Keşke hafta sonu tiyatro yerine konsere de gitseydik!",
        "Acaba müze girişinde öğrenci kartı geçerli oluyor mu?",
        "Çabuk ol, tramvay istasyona girmek üzere!",
        "Aferin, salata ve makarnayı tek başına harika pişirmişsin!",
        "Harika! Baklava hem taze hem de hafif olmuş!",
        "Dikkat et, koridordaki yeni temizlenen zemin hâlâ ıslak!",
        "Sahi, akşamki voleybol antrenmanı iptal mi edildi?",
        "Bakalım bu sezon satranç turnuvasında kim birinci olacak?",
        "Tamam, ben maydanozla sarımsağı alıp hemen eve geçerim!",
        "Nihayet apartman asansörünün bakımı tamamlandı!",
        "Üzgünüm ama otobüs gecikmeli geldiği için biraz bekleteceğim.",
        "Meğer o kelebek sabahtan beri balkonumuzdaki çiçekteymiş!",
        "Sence bu orijinal tasarım sergiye kabul edilir mi?",
        "Kısacası planımız gayet pratik ve bütçeye uygun görünüyor!",
        "Özetle müşterinin teklifimize olumlu baktığını söyleyebiliriz!",
        "Mesela üçgen ile dikdörtgenin açılarını çizerek karşılaştıralım.",
        "Gerçekten enteresan bir senaryo yazmışsın, sonunu merak ettim!",
        "Doğrusu yeni stilin sana çok yakışmış!",
        "Bence bu küçük problemi sakin kalarak hızla çözeriz.",
        "Elbette ameliyat öncesi anestezi ekibiyle tekrar görüşeceksiniz.",
        "Nasıl olur da bagajımız başka terminale gönderilmiş?",
        "Nerede bıraktığını hatırlıyor musun o şemsiyeyi?",
        "Kaç santimetre kumaş almamız gerektiğini terziye soralım.",
        "Kimse yok mu, kapıdaki kargoyu ben teslim alayım!",
        "Hangi güzergâhtan gidersek trafiğe takılmayız?",
        "Ne zaman yeni staj başvuruları başlayacak?",
        "Neden bu kadar gürültülü konuşuyorsunuz, kütüphanedeyiz!",
    ]
    for s in daily_qe:
        _add_unique(bucket, seen, s, 'modern_gunluk', 'gunluk_soru_unlem')

    daily_pairs = [
        ("Kargo beklediğimden erken gelince", "evde olduğuma çok sevindim."),
        ("Trafik aniden kilitlenince", "metroya yürümeye karar verdik."),
        ("Deterjan bitmiş olduğu için", "alışveriş listesine not aldım."),
        ("Asansör bakıma alındığından", "poşetlerle merdivenden çıktık."),
        ("Hava birden soğuyunca", "ceketimin fermuarını sonuna kadar çektim."),
        ("Alerjim tuttuğu için", "ilacımı içip evde dinlendim."),
        ("Randevu saati değişince", "sekreteri arayıp yeni saati onaylattım."),
        ("Tahlil sonuçları temiz çıkınca", "hepimiz derin bir nefes aldık."),
        ("Bütçe raporu yetişmeyince", "sunumu ertesi güne erteledik."),
        ("Sözleşmede eksiklik görülünce", "avukattan yeni görüş istendi."),
        ("Konser salonu dolduğu için", "arkadaki sıralara oturduk."),
        ("Yağmur durup güneş açınca", "gökkuşağı tüm şehirde göründü."),
        ("Fırında karnabahar pişerken", "mutfağı güzel bir baharat kokusu sardı."),
        ("Çocuklar parkta koşarken", "küçük bir kaplumbağa fark ettiler."),
        ("Staj başvurusu onaylanınca", "sevinçle aileme haber verdim."),
        ("Diploma töreni sona erince", "fakülte bahçesinde fotoğraf çektirdik."),
        ("Taksi bulmakta zorlanınca", "duraktaki minibüse bindik."),
        ("Kombi arızasını bildirince", "teknisyen aynı gün gelip onardı."),
        ("Sarımsak ve maydanoz eklenince", "salatanın lezzeti bambaşka oldu."),
        ("Eski koltuklar değişince", "salon hem ferah hem modern göründü."),
        ("Antrenman ağır geçince", "akşam erken uyuyup dinlendik."),
        ("Otel odası hazır olmayınca", "valizleri resepsiyonda bırakıp çıktık."),
        ("Klima filtresi temizlenince", "oda çok daha çabuk serinledi."),
        ("Deney başarıyla sonuçlanınca", "laboratuvarda kısa bir alkış koptu."),
        ("Satranç maçı berabere bitince", "iki oyuncu da gülümseyerek tokalaştı."),
    ]
    for a, b in daily_pairs:
        _add_unique(bucket, seen, f"{a} {b}", 'modern_gunluk', 'gunluk_bilesik')

    noun_starters = [
        "Havalimanındaki danışma masasında yeni pasaport sırasını sorduk.",
        "Pasaportumun geçerlilik süresi dolmak üzereymiş, yenileyeceğim.",
        "Bagajımın fermuarı sıkışınca güvenlik görevlisi yardımcı oldu.",
        "Valizini açıp içindeki hediyeleri herkese dağıttı.",
        "Terminal kapısı son anda değişince hızlıca koştuk.",
        "Biletinizi kaybetmemek için telefondaki kopyasını saklayın.",
        "Rezervasyon numarasını söyleyince oda anahtarımızı hemen verdiler.",
        "Resepsiyondaki genç çalışan bize harika bir restoran önerdi.",
        "Otel kahvaltısında taze meyve ve sıcak omlet vardı.",
        "Pansiyonun bahçesinde sabahları kuş sesleriyle uyandık.",
        "Otobüs şoförü durakta bekleyen yaşlı kadını sabırla bekledi.",
        "Minibüste bozuk para olmayınca yanımdaki yolcu yardım etti.",
        "Tramvay durağında yağmurdan korunmak için saçağın altına geçtik.",
        "Metro çıkışı kalabalıktı ama yürüyen merdiven açıktı.",
        "İstasyon binası restore edildikten sonra çok güzel göründü.",
        "Peron numarasını yanlış okuyunca az kalsın ters yöne binecektik.",
        "Taksi sürücüsü kestirme bir rota seçti ve vaktinde yetiştik.",
        "Bisiklet lastiği patlayınca en yakın tamirciye kadar yürüdüm.",
        "Motosiklet park alanı binanın arka girişinde bulunuyor.",
        "Otomobilimizin yıllık bakımını geçen hafta tamamladık.",
        "Otopark fişini çıkış bariyerindeki görevliye uzattık.",
        "Kavşak düzenlemesi tamamlanınca akşam trafiği bayağı rahatladı.",
        "Trafik yoğunluğunu azaltmak için toplu taşımayı tercih ediyoruz.",
        "Güzergâh boyunca küçük köylerden ve zeytinliklerden geçtik.",
        "Rota üzerindeki dinlenme tesisinde yarım saat mola verdik.",
        "Seyahat günlüğümüze her akşam birkaç satır ekledik.",
        "Tatil dönüşü bavulları açmak hep en zor kısım oluyor.",
        "Apartman toplantısında asansör bakımı gündeme geldi.",
        "Asansör kapısı kapanmadan komşumuzun yetişmesini bekledim.",
        "Merdiven boşluğundaki lambalar sensörlü hale getirildi.",
        "Koridor duvarlarını açık krem rengine boyadık.",
        "Balkon kapısını açınca içeri serin bir rüzgâr doldu.",
        "Gardırop raflarına mevsimlik kıyafetleri düzenli dizdim.",
        "Kanepe yastıklarını değiştirince salon bambaşka bir hava kazandı.",
        "Sandalye ayaklarına keçe yapıştırınca gürültü tamamen kesildi.",
        "Mobilya mağazasındaki genç görevli ölçüleri tek tek yazdı.",
        "Kombi basıncı düşünce biraz su ekleyip normale getirdik.",
        "Klima yaz sıcağında çalışma odasını serin tutuyor.",
        "Tesisat ustası mutfak musluğundaki sızıntıyı çabucak onardı.",
        "Priz değişimi yapmadan önce şalteri mutlaka kapatmalısınız.",
        "Ampul seçerken gün ışığı rengini tercih ettik.",
        "Buzdolabının sebzelik çekmecesi tamamen dolmuş.",
        "Mikrodalga kapağını sildikten sonra temiz bezle kuruladım.",
        "Elektrik faturası geçen aya göre biraz daha düşük geldi.",
        "Deterjan kokusu rahatsız edince kokusuz ürüne geçtim.",
        "Şampuan bittiği için banyoya yenisini bıraktım.",
        "Hijyen kurallarına uyulması kafeyi daha güvenilir kılıyor.",
        "Krem sürünce soğuktan çatlayan ellerim hemen yumuşadı.",
        "Parfüm hediyesini açınca yüzünde kocaman bir gülümseme belirdi.",
        "Deodorant kapağı çantamda açılmıştı ama neyse ki dökülmemiş.",
        "Terliklerimi kapının önüne düzenli şekilde bıraktım.",
        "Pijama takımını yıkayıp balkondaki askıya serdim.",
        "Pantolon paçasını biraz kısaltmak için terziye uğradım.",
        "Tişörtlerin hepsi makinede temizce yıkandı.",
        "Gömlek yakası ütülenince toplantıya hazır hale geldi.",
        "Ceketimi vestiyere asıp içeriye geçtim.",
        "Şemsiye ters dönünce rüzgârda yürümek bayağı zorlaştı.",
        "Poşet sapı kopmasın diye ağır kavanozları alta koydum.",
        "Fatura son ödeme tarihi cuma günüymüş, unutmayalım.",
        "Garanti kapsamındaki kulaklığı servis ücretsiz değiştirdi.",
        "Kampanya duyurusunu görünce ihtiyaç listemi tekrar gözden geçirdim.",
        "Taksit sayısını altı aya bölerek ödemeyi tamamladık.",
        "Kargo takip kodu mesaj olarak telefonuma ulaştı.",
        "İade ettiğim ayakkabının ücreti iki gün içinde yattı.",
        "Makbuz fotokopisini muhasebe klasörüne ekledim.",
        "Fiş almadan dükkândan çıkmamaya özen gösteriyorum.",
        "Gram ölçüsü tutmayınca hamur biraz cıvık oldu.",
        "Kilogram fiyatı bu hafta pazarda daha uygunmuş.",
        "Santimetre hesabını yanlış yapınca raf yerine sığmadı.",
        "Litre hesabı yaparak kamp suyu şişelerini hazırladık.",
        "Şeker kutusu boşalmış, marketten yenisini alalım.",
        "Tuz yerine yanlışlıkla şeker eklemeyin diye kavanozları etiketledik.",
        "Baharat dolabında kekik, kimyon ve nane her zaman bulunur.",
        "Salata sosuna biraz limon ve zeytinyağı gezdirdik.",
        "Makarna suyuna tuz atıp kaynamasını bekledik.",
        "Omlet tavada kabarırken içine biraz maydanoz serptik.",
        "Sandviç hazırlarken taze domates ve kaşar kullandık.",
        "Profiterol sosu soğuyunca tatlıyı buzdolabına kaldırdık.",
        "Baklava tepsisi bayram sabahı masanın ortasında yerini aldı.",
        "Kahvaltı sofrasını balkonda kurunca hafta sonu daha güzel başladı.",
        "Sebze yemeği fırında ağır ağır pişti.",
        "Meyve tabağını yıkayıp salondaki sehpaya bıraktık.",
        "Maydanoz demetini ıslak kâğıda sarıp dolaba koydum.",
        "Sarımsak kokusu geçsin diye ellerimi limonla ovaladım.",
        "Karnabahar salatası hafif ve doyurucu oldu.",
        "Fasulye tenceresi kaynamaya başlayınca ocağın altını kıstım.",
        "Eczane nöbet listesini apartman girişine asmışlar.",
        "Muayene odasından çıkan hasta sonuçlardan memnun görünüyordu.",
        "Randevu saatinden on dakika önce klinikte olmamız yeterli.",
        "Reçete numarasını verince ilaçlarımız hemen hazırlandı.",
        "Ameliyat ekibi operasyonun başarılı geçtiğini müjdeledi.",
        "Anestezi etkisi geçene kadar hastanın yanında kaldık.",
        "Teşhis netleşince doktor ilaç dozunu yeniden ayarladı.",
        "Tedavi süresince bol su içmemiz önerildi.",
        "Pansuman malzemelerini temiz bir dolapta saklıyoruz.",
        "Tansiyon ilacını her sabah aynı saatte almayı unutmuyor.",
        "Termometre kırılınca odayı hemen havalandırdık.",
        "Röntgen filmi doktorun ekranında birkaç saniyede açıldı.",
        "Tahlil tüpleri etiketlenip laboratuvara gönderildi.",
        "Vitamin değerlerim normale dönünce kendimi daha enerjik hissettim.",
        "Alerji testi bahar aylarındaki hapşırıkların nedenini gösterdi.",
        "Dezenfektan şişesini girişteki küçük sehpaya koyduk.",
        "Staj defterini her akşam düzenli olarak dolduruyorum.",
        "Diploma fotokopisini başvuru dosyasına ekledik.",
        "Üniversite kampüsü ilkbaharda çiçeklerle doluyor.",
        "Fakülte bahçesinde öğrenciler sınav sonrası sohbet ediyor.",
        "Kütüphane çalışma salonu akşam sekize kadar açık.",
        "Laboratuvar önlüğünü asmayı unutma, yarın deney var.",
        "Deney sırasında güvenlik gözlüğü takmak zorunlu.",
        "Matematik sorularını çözmek için sakin bir köşe buldum.",
        "Geometri çizimlerinde cetvel ve pergel kullanıyoruz.",
        "Üçgen çizimini tahtaya taşıyıp açılarını işaretledik.",
        "Dikdörtgen bahçenin çevresine ahşap çit çektik.",
        "Daire şeklindeki masa odaya daha sıcak bir hava kattı.",
        "Paragraf yapısını güçlendirmek için gereksiz tekrarları sildik.",
        "Özet bölümü raporun en çok okunan kısmı oldu.",
        "Sunum slaytlarını sade renklerle yeniden hazırladık.",
        "Proje takvimini bütün ekiple toplantıda paylaştık.",
        "Rapor taslağını düzeltip müdürün onayına sunduk.",
        "Bütçe planlamasında beklenmedik giderler için pay bıraktık.",
        "Muhasebe kayıtları ay sonunda eksiksiz kapatıldı.",
        "Sözleşme maddeleri iki tarafça da dikkatle okundu.",
        "Teklif dosyası teslim tarihinden bir gün önce gönderildi.",
        "Müşteri temsilcisi sorumuza nazikçe ve hızla yanıt verdi.",
        "Program değişikliklerini tüm personele sabah duyurduk.",
        "Problem büyümeden ekibi toplayıp çözüm aradık.",
        "Plan doğrultusunda ilerleyince işler zamanında bitti.",
        "Kontrol listesi sayesinde hiçbir ayrıntıyı atlamadık.",
        "Senaryo okuması prova salonunda neşeyle sürdü.",
        "Prova arasında oyuncular çay içip notlarını inceledi.",
        "Tiyatro sahnesindeki ışık tasarımı seyircilerden tam not aldı.",
        "Sinema salonu serindi, yanımıza ince hırka aldığımıza sevindik.",
        "Konser biletleri satışa çıkınca yarım saatte tükendi.",
        "Orkestra şefi son parçada seyircileri selamladı.",
        "Sergi açılışında sanatçı eserlerinin hikâyesini anlattı.",
        "Müze bahçesindeki antik heykeller özenle korunuyor.",
        "Gazete bayisi sabah altıda dükkânını açıyor.",
        "Dergi aboneliğimi bu yıl da yenilemeye karar verdim.",
        "Röportaj metni baskıya gitmeden önce son kez okundu.",
        "Fotoğraf makinemin pilini doldurup çantaya yerleştirdim.",
        "Video çekimi gün batımında sahilde yapıldı.",
        "Spor yapmak hem bedenimi hem de zihnimi rahatlatıyor.",
        "Antrenman sonrası esneme hareketlerini ihmal etmiyoruz.",
        "Turnuva finali pazar günü kapalı spor salonunda oynanacak.",
        "Stadyum çevresindeki trafik maçtan sonra yavaş yavaş açıldı.",
        "Voleybol file yüksekliği kurallara göre yeniden ayarlandı.",
        "Basketbol topu dışarı çıkınca hakem düdük çaldı.",
        "Satranç tahtasını kurup ilk hamleyi beyaz taşlarla yaptım.",
        "Kaplumbağa gölgeye doğru ağır ağır ilerledi.",
        "Kelebek kanatlarını açıp taşın üzerinde bir süre dinlendi.",
        "Gökkuşağı renkleri şehrin üzerinde birkaç dakika göründü.",
    ]
    for s in noun_starters:
        _add_unique(bucket, seen, s, 'modern_gunluk', 'gunluk_sozcuk_cesitliligi')


# ---------------------------------------------------------------------------
# 3. koruma_modern (strictly natural, semantically matched)
# ---------------------------------------------------------------------------

def _build_koruma_modern(bucket: list[dict[str, str]], seen: set[str], rng: random.Random) -> None:
    brand_preserve = [
        ("Akşamki maç özeti YouTube'da yayımlanır yayımlanmaz izledik.", "youtube"),
        ("Sınıfça kurduğumuz grup WhatsApp'ta hâlâ çok aktif.", "whatsapp"),
        ("Bu güzel kafenin konumunu Instagram'dan bulup geldik.", "instagram"),
        ("Yeni eklenen belgeseli hafta sonu Netflix'te izleyeceğiz.", "netflix"),
        ("Çalışma masamda Spotify'dan kısık sesli müzik çalıyor.", "spotify"),
        ("Açık kaynak projenin kaynak kodu GitHub'da duruyor.", "github"),
        ("Oyun gecesi için Discord'da ayrı bir oda açtık.", "discord"),
        ("Etkinlik duyurularını Telegram'dan anlık takip ediyoruz.", "telegram"),
        ("Eski sokak adını Google'da aratınca yeni tabelası çıktı.", "google"),
        ("Yedeklenen rehberim yeni iPhone'a eksiksiz aktarıldı.", "iphone"),
        ("Aynı not uygulaması Android'de de sorunsuz çalışıyor.", "android"),
        ("Telefonum kütüphanedeki Wi-Fi'yi hemen bulup bağlandı.", "wifi"),
        ("İmzalanmış formu PDF'de kontrol edip sisteme yükledik.", "pdf"),
        ("Bütçe hesaplamalarının tamamı Excel'de düzenli tutuluyor.", "excel"),
        ("Eğitim oturumu yarın sabah Zoom'da canlı yapılacak.", "zoom"),
        ("Geliştirici ortamı Linux'ta daha kararlı çalışıyor.", "linux"),
        ("Bu program Windows'ta da ek ayar istemeden açılıyor.", "windows"),
        ("Veri işleme betiğini Python'da yazıp test ettik.", "python"),
        ("Belgelerin yedeği çekmecedeki mavi USB'de saklanıyor.", "usb"),
        ("Eski bilgisayara yeni bir SSD'yi dün akşam taktık.", "ssd"),
    ]
    for s, foc in brand_preserve:
        _add_unique(bucket, seen, s, 'koruma_modern', foc)

    tricky_sentences = [
        "Gardırop kapakları ayarlanınca artık kendiliğinden açılmıyor.",
        "Yağmurlu günlerde şemsiye taşımak artık alışkanlık oldu.",
        "Salataya taze maydanoz ekleyince rengi daha canlı göründü.",
        "Yoğurtlu sosa az miktarda sarımsak rendeledik.",
        "Kış sofrasında fırınlanmış karnabahar vazgeçilmezimiz oldu.",
        "Kimya laboratuvarında yeni cihazların kurulumu tamamlandı.",
        "Çamaşır makinesi sessiz yıkama modunda gece bile çalışabiliyor.",
        "Bulaşık makinesi tableti bittiği için alışverişe ekledim.",
        "Deodorant ve şampuan reyonunda kampanya başlamış.",
        "Bulaşık deterjanı mutfaktaki yağ lekelerini kolayca çözdü.",
        "Orijinal parça kullanınca cihazın garantisi bozulmadı.",
        "Gazetecinin yaptığı röportaj derginin kapağında yer aldı.",
        "Sabah antrenmanı sonrası sporcular dinlenme odasına geçti.",
        "Stadyum ışıkları akşam maçı için tamamen yenilendi.",
        "Yeni müdür gerçekten enteresan ve yenilikçi fikirler sundu.",
        "Dün sokakta bayağı kalabalık bir konser izledik.",
        "Bu makarna sosunun kıvamı acayip lezzetli olmuş.",
        "Teşhis doğru konunca tedavi süreci bayağı kısaldı.",
        "Anestezi öncesi hastaya bütün aşamalar ayrıntılı açıklandı.",
        "Dezenfektan kullanarak çalışma masalarını temizledik.",
        "Rezervasyon onay kodu birkaç saniyede telefonuma düştü.",
        "Resepsiyon görevlisi valizlerimizi odamıza kadar taşıttı.",
        "Güzergâh planımızı haritadan kontrol edip yola çıktık.",
        "Pansuman setini ecza dolabının üst rafına kaldırdık.",
        "Termometre ve tansiyon aleti her evde bulunmalı.",
        "Röntgen sonucu temiz çıkınca içimiz rahatladı.",
        "Kan tahlili için sabah aç karnına kliniğe gittik.",
        "Eczaneden aldığım reçeteli kremi akşam sürdüm.",
        "Profiterol sosu soğuduğunda daha yoğun bir kıvam alıyor.",
        "Sandviç ekmeğini taze sebze ve peynirle doldurduk.",
        "Santimetre ve kilogram ölçümleri tarifte net yazıyor.",
        "Staj programı öğrencilere ciddi bir tecrübe kazandırdı.",
        "Şirket yeni kalite standartlarına hızla uyum sağladı.",
        "Ekibin genel performansı son çeyrekte belirgin arttı.",
        "Dürüstlük bizim çalışma hayatımızdaki en temel prensip.",
        "Tasfiye edilen mağazadaki mobilyalar indirimle satıldı.",
        "Profesör dersin başında orijinal bir örnek paylaştı.",
        "Teknisyen priz ve kombi bağlantılarını kontrol etti.",
        "Mimar yeni apartman projesinde geniş balkonlar tasarladı.",
        "Avukat sözleşmeyi imzalamadan önce tavsiyelerini sıraladı.",
        "Orkestra provası konser salonunda büyük bir uyumla sürdü.",
        "Kaplumbağa bahçenin güneşli köşesinde dinleniyordu.",
        "Gökkuşağı bulutların arasından kısa süreliğine göründü.",
        "Kelebek pencere kenarındaki çiçeğin üstüne kondu.",
        "Otobüs gecikmeli gelince derse beş dakika geç yetiştim.",
        "Mesela bu paragrafı daha kısa cümlelerle yazabiliriz.",
        "Pratik çözümler günlük işlerimizi gerçekten kolaylaştırıyor.",
        "Yeni program kapsamında haftalık kontrol toplantıları yapılacak.",
        "Doğru strateji belirleyince organizasyon aksamadan yürüdü.",
        "Üniversite diploması başvuru sırasında benden istendi.",
    ]
    for s in tricky_sentences:
        _add_unique(bucket, seen, s, 'koruma_modern', 'modern_yazim')

    # Domain-matched adjective/determiner + modern noun groups
    det_home = ["Yeni alınan", "Evdeki", "Geçen ay aldığımız", "Taşındığımız evdeki", "Mutfaktaki", "Dün kurulan"]
    clauses_home = [
        "gardırop oldukça sağlam ve geniş görünüyor.",
        "çamaşır makinesi enerji tasarrufu sağlıyor.",
        "bulaşık makinesi fincanları çizmeden yıkıyor.",
        "mikrodalga fırın yemekleri eşit şekilde ısıtıyor.",
        "buzdolabı çok sessiz çalıştığı için hiç rahatsız etmiyor.",
        "klima yaz sıcağında odayı dakikalar içinde serinletiyor.",
    ]
    _expand(bucket, seen, ["{d} {c}"], {'d': det_home, 'c': clauses_home},
            'koruma_modern', 'modern_ev_koruma', rng, limit=30)

    det_item = ["Çantamdaki", "Yeni aldığım", "Uzmanın önerdiği", "Kutusundan çıkan", "Dün denediğim", "Banyodaki"]
    clauses_item = [
        "şemsiye kuvvetli rüzgârda bile şeklini korudu.",
        "deodorant gün boyu ferahlık veriyor.",
        "deterjan hassas kumaşlara zarar vermiyor.",
        "dezenfektan çantada taşımaya uygun boyutta.",
        "termometre birkaç saniyede sonuç gösteriyor.",
        "pansuman bandı cilde zarar vermeden yapışıyor.",
        "orijinal adaptör telefonun bataryasını koruyor.",
        "garanti belgesi dosyanın içinde eksiksiz duruyor.",
    ]
    _expand(bucket, seen, ["{d} {c}"], {'d': det_item, 'c': clauses_item},
            'koruma_modern', 'modern_esya_koruma', rng, limit=40)

    det_food = ["Taze", "Ev yapımı", "Az önce hazırladığımız", "Menüdeki", "Fırından çıkan", "Akşam yediğimiz"]
    clauses_food = [
        "profiterol tabağı birkaç dakikada bitti.",
        "sandviç menüsü öğrenciler arasında çok seviliyor.",
        "karnabahar yemeği beklediğimden daha lezzetli çıktı.",
        "maydanozlu ve sarımsaklı sos çorbaya güzel aroma verdi.",
        "baklava tepsisi hafif şerbetiyle tam kıvamında oldu.",
        "salata zeytinyağı ve taze baharatlarla çok ferah oldu.",
    ]
    _expand(bucket, seen, ["{d} {c}"], {'d': det_food, 'c': clauses_food},
            'koruma_modern', 'modern_mutfak_koruma', rng, limit=32)

    det_work = ["Bu haftaki", "Sabahki", "Dün paylaşılan", "Yeni hazırlanan", "Son yayımlanan", "Ekibin onayladığı"]
    clauses_work = [
        "laboratuvar raporu çok hassas ölçümler içeriyor.",
        "rezervasyon e-postası klasörde saklanıyor.",
        "güzergâh hem sakin hem de daha güvenli görünüyor.",
        "röportaj okurlardan çok olumlu yorumlar aldı.",
        "antrenman programı yeni başlayanlara gayet uygun.",
        "standart prosedür herkes için açıkça yazıldı.",
        "tecrübe paylaşımı ekibin işini kolaylaştırdı.",
        "anestezi bilgilendirme formu eksiksiz imzalandı.",
        "taksit seçeneği bütçemizi zorlamadan alışveriş yaptırdı.",
        "santimetre cetveli geometri ödevinde çok işe yaradı.",
    ]
    _expand(bucket, seen, ["{d} {c}"], {'d': det_work, 'c': clauses_work},
            'koruma_modern', 'modern_is_koruma', rng, limit=50)

    # Extra diverse modern preservation sentences with varied openers
    mod_extra = [
        ("Stadyum", "tribünleri maç öncesi tamamen temizlendi."),
        ("Kilogram", "fiyatı pazarda etiketlerde açıkça belirtiliyor."),
        ("Prensip", "gereği her belge çift kontrol ediliyor."),
        ("Enteresan", "bir kitap kısa sürede çok satılanlara girdi."),
        ("Profesör", "konferansta sade ama etkili bir sunum yaptı."),
        ("Teknisyen", "klima filtresini temizleyip bakım fişini doldurdu."),
        ("Tasfiye", "süreci planlanan tarihte eksiksiz tamamlandı."),
        ("Performans", "değerlendirmesi bütün ekiple şeffafça paylaşıldı."),
        ("Strateji", "toplantısında önümüzdeki yılın hedefleri belirlendi."),
        ("Organizasyon", "ekibi konukları kapıda güler yüzle karşıladı."),
        ("Dezenfektan", "kutusu okul girişinde sürekli yenileniyor."),
        ("Röntgen", "çekimi birkaç dakikada tamamlanıp sisteme eklendi."),
        ("Tahlil", "raporlarını eczaneye uğramadan önce inceledim."),
        ("Tansiyon", "ölçümlerini her sabah küçük defterime yazıyorum."),
        ("Ameliyat", "sonrası dinlenme odasında ailesiyle görüştü."),
        ("Resepsiyon", "görevlisi sabah erken çıkış işlemlerimizi hızlandırdı."),
        ("Havalimanı", "servisi tam saatinde terminal önünde durdu."),
        ("Pansiyon", "sahibi kahvaltıda bahçeden topladığı domatesleri sundu."),
        ("Motosiklet", "ekipmanları kask ve eldivenle birlikte dolaba kaldırıldı."),
        ("Otomobil", "muayenesi gecikmeden geçen hafta yaptırıldı."),
        ("Kavşak", "çevresindeki yön tabelaları yenileriyle değiştirildi."),
        ("Güzergâh", "boyunca yol çalışması olmadığı için erken vardık."),
        ("Bulaşık", "makinesine tuz eklemeyi unuttuğumuz için bardaklar matlaştı."),
        ("Çamaşır", "makinesi programı bitirince kısa bir uyarı sesi verdi."),
        ("Gardırop", "çekmecesindeki kazakları mevsimine göre ayırdık."),
        ("Şemsiye", "sapı kırılınca tamirciye bırakıp yenisini almadık."),
        ("Maydanoz", "demetini yıkadıktan sonra kurutup kâğıda sardık."),
        ("Sarımsak", "tozunu makarna sosuna az miktarda ekledik."),
        ("Karnabahar", "çorbası soğuk kış akşamında içimizi ısıttı."),
        ("Kaplumbağa", "kabuğunu temizlemek için ıslak bezle hafifçe sildik."),
        ("Gökkuşağı", "dağların arkasından yarım daire şeklinde uzandı."),
        ("Kelebek", "bahçedeki lavanta çiçeklerinin etrafında uçtu."),
        ("Röportaj", "sırasında yazar ilk kitabının hikâyesini anlattı."),
        ("Antrenman", "salonunun havalandırması geçen ay yenilendi."),
        ("Acayip", "bir rüzgâr çıkınca balkondaki çamaşırları topladık."),
        ("Bayağı", "uzun süren bu yolculuğun sonunda nihayet evdeyiz."),
    ]
    for w, rest in mod_extra:
        _add_unique(bucket, seen, f"{w} {rest}", 'koruma_modern', 'modern_kelime_koruma')

    brand_pairs = [
        ("Wi-Fi'yi", "yeniden açtım"),
        ("PDF'yi", "hemen indirdim"),
        ("Excel'de", "tablo hazırladım"),
        ("YouTube'da", "ders izledim"),
        ("WhatsApp'tan", "adres yolladım"),
        ("Instagram'a", "hikâye yükledim"),
        ("Netflix'ten", "belgesel seçtim"),
        ("Spotify'dan", "şarkı dinledim"),
        ("GitHub'da", "proje inceledim"),
        ("Discord'da", "sohbet ettim"),
        ("Telegram'dan", "not aldım"),
        ("Google'da", "haritaya baktım"),
        ("iPhone'dan", "fotoğraf aktardım"),
        ("Android'de", "ayarı değiştirdim"),
        ("Zoom'da", "sunum yaptım"),
        ("Linux'ta", "test çalıştırdım"),
        ("Windows'ta", "yedek aldım"),
        ("Python'da", "betik yazdım"),
        ("USB'yi", "bilgisayara taktım"),
        ("SSD'ye", "arşiv taşıdım"),
    ]
    brand_openers = [
        "Bugün", "Akşam", "Öğlen", "Az önce", "Sabah", "Dün",
        "Toplantı öncesi", "Mola sırasında", "Evde", "İşte", "Derste",
        "Kahve içerken", "Yola çıkmadan", "Yemekten sonra",
    ]
    cands = [f"{o} {b} {v}." for o in brand_openers for b, v in brand_pairs]
    rng.shuffle(cands)
    for s in cands[:230]:
        _add_unique(bucket, seen, s, 'koruma_modern', 'marka_koruma')


# ---------------------------------------------------------------------------
# 4. koruma_cift_unlu
# ---------------------------------------------------------------------------

def _build_koruma_cift_unlu(bucket: list[dict[str, str]], seen: set[str], rng: random.Random) -> None:
    items = [
        ('cift_unlu_maas', [
            "Ayın ilk günü maaş hesabımıza zamanında yattı.",
            "Yeni sözleşmeyle birlikte maaş zammı oranları da açıklandı.",
            "İlk maaşını alınca ailesine küçük bir yemek ısmarladı.",
            "Çalışanlar maaş bordrolarını muhasebe portalından görüntülüyor.",
            "Emekli maaşı ödemeleri bu hafta erken yapılacakmış.",
            "Maaşından her ay düzenli olarak küçük bir pay ayırıyor.",
            "Kira ödendikten sonra maaşta belirgin bir kısım kalmıyor.",
            "Yüksek maaştan çok huzurlu bir çalışma ortamını tercih ederim.",
        ]),
        ('cift_unlu_saat', [
            "Tren tam saat yedide istasyondan hareket etti.",
            "İki saat süren toplantının ardından kısa bir mola verdik.",
            "Kolundaki eski saat yıllardır hiç şaşmadan çalışıyor.",
            "Duvar saatinin pili bitince odada garip bir sessizlik oldu.",
            "Yarın saat onda diş kliniğinde randevum var.",
            "Çocuklar saatlerce bahçede koşup oyun oynadılar.",
            "Uçak kalkış saatinden iki saat önce havalimanında olduk.",
            "Yeni saat ayarına göre sabahlar daha erken aydınlanıyor.",
        ]),
        ('cift_unlu_insaat', [
            "Sokağın başındaki inşaat alanı güvenlik çitiyle çevrildi.",
            "İnşaat mühendisi temel kontrollerini sabah erken tamamladı.",
            "Yağmur şiddetlenince inşaat çalışmalarına ara verildi.",
            "Yeni okulun inşaatı planlanandan iki ay önce bitti.",
            "İnşaat gürültüsü öğle saatlerinde biraz daha azalıyor.",
            "Bu bölgede eski binalar yenilenip yeni inşaatlar yükseliyor.",
            "İnşaat malzemelerini taşıyan kamyon arka sokağa döndü.",
            "Mahalledeki inşaat projesi yaz sonunda teslim edilecek.",
        ]),
        ('cift_unlu_sanat', [
            "Güzel sanat galerisinde genç ressamların sergisi açıldı.",
            "Bu şehirde sanat ve kültür etkinlikleri hiç eksik olmuyor.",
            "Ebru sanatı sabır ve incelik gerektiren bir uğraş.",
            "Okulda sanat kulübüne katılıp seramik çalışmaya başladım.",
            "Sanat eserleri müzenin en aydınlık salonunda sergileniyor.",
            "Fotoğraf da ışık ve duyguyu birleştiren modern bir sanat dalı.",
            "Hafta sonu sanat merkezinde ücretsiz bir konser var.",
            "Kültür ve sanat dergisinin yeni sayısını bayiden aldım.",
        ]),
        ('cift_unlu_kanaat', [
            "Bütün verileri inceledikten sonra olumlu bir kanaat oluştu.",
            "Jüri üyeleri sunum hakkında ortak bir kanaate vardı.",
            "İlk izlenimle kesin kanaat bildirmek doğru değil.",
            "Benim kanaatime göre bu plan en az riskli seçenek.",
            "Toplantının sonunda herkesin kanaati not altına alındı.",
            "Uzun araştırmaların ardından farklı bir kanaate ulaştık.",
            "Mevcut kanıtlar bu kanaati güçlü biçimde destekliyor.",
            "Kanaatimce hafta sonu hava oldukça güneşli olacak.",
        ]),
        ('cift_unlu_itaat', [
            "Trafik kurallarına itaat etmek herkesin güvenliğini sağlar.",
            "Köpeğimiz eğitimden sonra komutlara sakinlikle itaat ediyor.",
            "Kör bir itaat yerine sorarak öğrenmeyi her zaman destekleriz.",
            "Acil durumlarda görevlinin yönlendirmesine itaat etmek gerekir.",
            "Güvenlik yönergesine itaat eden ekip kazayı önledi.",
            "Kurallara itaat edilince organizasyon çok düzenli işledi.",
            "Kaptan, fırtınada mürettebattan tam itaat bekledi.",
            "Sporcular hakemin kararlarına sessizce itaat etti.",
        ]),
        ('cift_unlu_matbaa', [
            "Kitabın ilk baskısı şehir dışındaki matbaada hazırlandı.",
            "Yeni broşürleri almak için öğleden sonra matbaaya uğradık.",
            "Matbaa makineleri bütün gece kesintisiz çalıştı.",
            "Eski bir matbaa ustasından renk ayarlarını öğrendik.",
            "Derginin kapak tasarımı matbaadan örnek baskıyla geldi.",
            "Matbaanın önünde kâğıt ruloları düzenli şekilde istiflenmişti.",
            "Sert kapaklı defterler bu küçük matbaada üretiliyor.",
            "Matbaa teslim tarihini bir gün öne çekti.",
        ]),
        ('cift_unlu_faaliyet', [
            "Derneğin kültür ve spor faaliyetleri yeniden başladı.",
            "Yıl boyunca sürdürülen faaliyet raporu üyelerle paylaşıldı.",
            "Üniversitedeki gönüllü faaliyet grubuna ben de katıldım.",
            "Bu faaliyet sayesinde mahalledeki çocuklar kitaplığa alıştı.",
            "Şirketin yurt dışı faaliyet alanı geçen yıl genişledi.",
            "Yaz okulu faaliyetleri temmuz başında sona erecek.",
            "Eğitim faaliyetlerinin tamamı halka açık ve ücretsiz.",
            "Çevre temizliği faaliyetine yüzlerce öğrenci destek verdi.",
        ]),
        ('cift_unlu_koordinasyon', [
            "Ekipler arasındaki güçlü koordinasyon projeyi zamanında bitirdi.",
            "Acil durumlarda koordinasyon merkezi anında devreye giriyor.",
            "Üç bölümün koordinasyonu için ortak bir takvim oluşturduk.",
            "Konser öncesi teknik ekip ve sanatçılar arasında iyi koordinasyon sağlandı.",
            "Koordinasyon eksikliği nedeniyle toplantı iki kez ertelendi.",
            "Yeni müdür saha ile ofis koordinasyonunu çok iyileştirdi.",
            "Sporcularda denge ve el-göz koordinasyonu düzenli çalışmayla gelişir.",
            "Turnuva boyunca gönüllülerin koordinasyonunu Ece üstlendi.",
        ]),
        ('cift_unlu_kooperatif', [
            "Köydeki kadınların kurduğu kooperatif doğal reçeller üretiyor.",
            "Tarım kooperatifi çiftçilere tohum ve ekipman desteği sağladı.",
            "Kooperatif üyeleri aylık toplantıda yeni bütçeyi görüştü.",
            "Taze zeytinyağını güvenilir bir üretici kooperatifinden alıyoruz.",
            "Bu kooperatif sayesinde küçük üreticiler doğrudan satış yapabiliyor.",
            "Yeni kooperatif dükkânı pazar meydanında hizmete açıldı.",
            "Kooperatifin yıllık gelir tablosu şeffaf biçimde paylaşıldı.",
            "Mahalle kooperatifi organik sebze paketlerini kapıya bırakıyor.",
        ]),
        ('cift_unlu_maalesef', [
            "Maalesef bugünkü toplantıya trafik yüzünden katılamayacağım.",
            "Biletlerin tamamı maalesef dün akşam tükenmiş.",
            "Yağmur dinmediği için pikniği maalesef iptal ettik.",
            "Maalesef bu model mağazamızda artık bulunmuyor.",
            "İstediğiniz renk maalesef stoklarımızda kalmadı.",
            "Sınav sonuçları maalesef beklediğimiz gibi açıklanmadı.",
            "Maalesef aradığınız belge eski arşivde de yokmuş.",
            "Saat geç olduğu için maalesef müze kapısını kapalı bulduk.",
        ]),
        ('cift_unlu_musaade', [
            "Kısa bir soru sormak için müsaade isteyebilir miyim?",
            "Müsaade ederseniz sunumun son bölümünü ben anlatayım.",
            "Müsaadenizle telefonu açıp hemen geri döneceğim.",
            "Usta işe başlamadan önce apartman yönetiminden müsaade aldı.",
            "Doktor hastanın yürüyüş yapmasına sonunda müsaade etti.",
            "İçeri girmek için kapıyı çalıp müsaade bekledik.",
            "Bütçemiz bu yıl yeni bir alıma maalesef müsaade etmiyor.",
            "Hava şartları müsaade ederse yarın tekne turuna çıkacağız.",
        ]),
        ('cift_unlu_tabii', [
            "Tabii, yarın öğleden sonra birlikte kütüphaneye gidebiliriz.",
            "Bu kadar yorgunluğun ardından dinlenmen çok tabii.",
            "Tabii ki sana istediğin kitapları ödünç veririm.",
            "Çocukların bahçede oynarken biraz kirlenmesi tabii karşılanmalı.",
            "Tabii, sunumu PDF formatında da şimdi gönderebilirim.",
            "Değişikliklere alışmak ilk günlerde tabii ki zaman alır.",
            "Tabii, toplantı saatini bir saat ileri alabiliriz.",
            "Her insanın farklı bir öğrenme hızı olması son derece tabii.",
        ]),
        ('cift_unlu_fiil', [
            "Türkçe dersinde etken ve edilgen fiil örneklerini çözdük.",
            "Söz ile fiil birbirini tuttuğunda güven duygusu güçlenir.",
            "Bu cümlede yüklem çekimli bir fiil olarak kullanılmış.",
            "Fiil çekimlerini tekrar edince sınavda hiç zorlanmadım.",
            "İyi niyet tek başına yetmez, onu fiile dökmek gerekir.",
            "Öğretmen tahtaya beş farklı geçişli fiil yazdı.",
            "Metindeki her fiil geçmiş zaman ekiyle kurulmuş.",
            "Sözde kalmayan, fiile geçen öneriler her zaman değerlidir.",
        ]),
        ('cift_unlu_siir', [
            "Akşamki dinletide genç şair kendi yazdığı şiiri okudu.",
            "Eski defterimin arasında liseden kalma bir şiir buldum.",
            "Bu şiir kitabını tatil boyunca çantamdan ayırmadım.",
            "Türkçe dersinde en sevdiğimiz şiiri ezbere okuduk.",
            "Şiir gecesi küçük kafenin bahçesinde sıcak bir havada geçti.",
            "Yalın bir dille yazılmış o şiir beni derinden etkiledi.",
            "Yeni şiir seçkisi geçen hafta kitapçılara ulaştı.",
            "Derginin son sayfasında kısa ama etkileyici bir şiir vardı.",
        ]),
    ]
    for foc, sents in items:
        for s in sents:
            _add_unique(bucket, seen, s, 'koruma_cift_unlu', foc)

    cu_templates = [
        ("Bu hafta", "maaş günümüz cuma gününe denk geliyor."),
        ("Sabah", "saat sekizde buluşup birlikte yürüyelim."),
        ("Mahalledeki", "inşaat ekibi bugün çok sessiz çalıştı."),
        ("Şehirdeki", "sanat etkinliği pazar akşamı sona erecek."),
        ("Araştırmacıların", "kanaati yeni raporun yönünü belirledi."),
        ("Kurallara", "itaat eden sürücüler trafikte fark yaratıyor."),
        ("Yakındaki", "matbaa davetiye baskısını bir günde teslim etti."),
        ("Okulun", "faaliyet takvimi internet sitesinde yayımlandı."),
        ("İki bölüm arasındaki", "koordinasyon bu dönem çok gelişti."),
        ("Köydeki", "kooperatif yeni hasadı şehre ulaştırdı."),
        ("Aradığımız dosya", "maalesef bu klasörde de yokmuş."),
        ("Giriş için", "müsaade alan ziyaretçiler salona geçti."),
        ("Sizin için de uygunsa", "tabii birlikte kahve içebiliriz."),
        ("Dil bilgisinde", "fiil çatısı konusunu tekrar çalıştık."),
        ("Kütüphanedeki", "şiir rafına yeni eserler eklendi."),
    ]
    cu_end_variants = [
        "Yönetici bunu toplantıda açıkça vurguladı.",
        "Hepimiz bu durumdan memnun kaldık.",
        "Gelişmeleri yakından takip ediyoruz.",
        "Konuyu ekip arkadaşlarıma da aktardım.",
        "Detayları yarın sabah tekrar konuşacağız.",
    ]
    for a, b in cu_templates:
        _add_unique(bucket, seen, f"{a} {b}", 'koruma_cift_unlu', 'cift_unlu_karma')
        for tail in rng.sample(cu_end_variants, 4):
            _add_unique(bucket, seen, f"{a} {b[:-1]}; {_lower_first_tr(tail)}",
                        'koruma_cift_unlu', 'cift_unlu_karma')

    cu_subjects = ["Selin", "Burak", "Kerem", "Elif", "Defne", "Mert", "Zeynep", "Emre", "Pınar", "Cem", "Onur", "Derya"]
    cu_predicates = [
        "maaş bordrosunu e-postasından kontrol etti.",
        "saat üçte doktor randevusuna yetişti.",
        "inşaat alanının çevresinden dikkatle geçti.",
        "sanat galerisindeki sergiyi çok beğendi.",
        "bu konuda olumlu bir kanaat bildirdi.",
        "kurallara her zaman sessizce itaat etti.",
        "matbaadan çıkan afişleri ofise getirdi.",
        "derneğin hafta sonu faaliyetine katıldı.",
        "etkinlikteki ekip koordinasyonunu üstlendi.",
        "mahalle kooperatifinden taze sebze aldı.",
        "maalesef bugünkü provaya katılamadı.",
        "konuşmaya başlamadan önce müsaade istedi.",
        "tabii diyerek teklifi gülümseyerek kabul etti.",
        "ödevdeki her fiil çekimini doğru yazdı.",
        "etkinlikte en sevdiği şiiri okudu.",
    ]
    _expand(
        bucket, seen,
        ["{s} {p}"],
        {'s': cu_subjects, 'p': cu_predicates},
        'koruma_cift_unlu', 'cift_unlu_kisi', rng, limit=180,
    )


# ---------------------------------------------------------------------------
# 5. koruma_baglac
# ---------------------------------------------------------------------------

def _build_koruma_baglac(bucket: list[dict[str, str]], seen: set[str], rng: random.Random) -> None:
    titles = [
        "Murat Bey", "Ahmet Bey", "Okan Bey", "Kerem Bey", "Ali Bey", "Taner Bey",
        "Yusuf Usta", "Kemal Usta", "Hasan Usta", "Hakan Hoca", "Cem Usta",
        "Selin Hanım", "Ayşe Hanım", "Defne Hanım", "Sema Hanım", "Meral Hanım",
        "Nihal Hoca", "Ayten Hanım", "Pınar Hoca", "Elif Hanım", "Zeynep Hanım",
    ]
    title_baglac_preds = [
        "yarın ofiste olacak.",
        "bu teklifi olumlu karşıladı.",
        "toplantıya vaktinde katıldı.",
        "raporu dikkatle inceledi.",
        "projeyi baştan onayladı.",
        "akşamki davete gelecekmiş.",
        "yeni planı hemen beğendi.",
        "dosyaları imzalayıp gönderdi.",
        "kahve molasında bize katıldı.",
        "soruları sabırla yanıtladı.",
        "çözümü çok pratik buldu.",
        "sunumun sonuna kadar kaldı.",
    ]
    title_sents = [f"{t} {_da_de(t)} {p}" for t in titles for p in title_baglac_preds]
    rng.shuffle(title_sents)
    for s in title_sents[:130]:
        _add_unique(bucket, seen, s, 'koruma_baglac', 'unvan_de_da')

    loc_preds = [
        "kalan belgeleri sabah teslim aldık.",
        "duran yedek anahtarı ödünç istedim.",
        "unuttuğum kitabı öğleden sonra alacağım.",
        "bulunan sözleşme kopyasını imzaladık.",
    ]
    for t in titles:
        _add_unique(bucket, seen, f"{t}'{_da_de(t)} {rng.choice(loc_preds)}",
                    'koruma_baglac', 'unvan_bulunma')

    compounds = [
        ('ayri_her_sey', [
            "Her şey planladığımızdan çok daha güzel ilerledi.",
            "Valize her şeyi eksiksiz koyduğumdan emin olmak istiyorum.",
            "Yeni evde her şey yavaş yavaş yerli yerine oturuyor.",
            "Zamanla her şey daha anlaşılır ve kolay hâle gelecek.",
            "Beni her şeyden önce ekibin sağlığı ilgilendiriyor.",
            "Sunumdan önce her şeye son bir kez göz gezdirdik.",
        ]),
        ('ayri_bir_sey', [
            "Sana önemli bir şey söylemek için biraz bekledim.",
            "Bu akşam yemek için hafif bir şeyler hazırlayalım mı?",
            "Çantamda aradığım bir şeyi bir türlü bulamadım.",
            "Karanlıkta parlayan bir şeye uzun uzun baktık.",
            "Seni rahatsız eden bir şey varsa açıkça konuşabilirsin.",
            "Alışverişte eksik bir şey kaldı mı, listeye bakalım.",
        ]),
        ('ayri_hicbir_sey', [
            "Elektrik gidince ekranda hiçbir şey görünmedi.",
            "Bu kadar telaşlanmaya hiçbir şey değmez.",
            "Mağazada aradığım bedende hiçbir şey kalmamıştı.",
            "Sessizliği bozan hiçbir şey yoktu, her yer sakindi.",
            "Yağmur yüzünden dışarıda hiçbir şey yapamadık.",
            "Hazırlıksız gelen ekip hiçbir şeyi zamanında bitiremedi.",
        ]),
        ('ayri_art_arda', [
            "İki maçı art arda kazanınca takımın morali yükseldi.",
            "Telefonuma art arda beş bildirim birden geldi.",
            "Bu kadar yağmurlu gün art arda hiç gelmemişti.",
            "Art arda sorulan sorulara sakinlikle cevap verdi.",
            "Üç sınav art arda konulunca öğrenciler epey yoruldu.",
            "Gök gürültüleri art arda şehri inletti.",
        ]),
        ('ayri_pes_pese', [
            "İki proje peş peşe teslim edilince ekip rahatladı.",
            "Peş peşe gelen müşterilere yetişmek kolay olmadı.",
            "Haber bülteninde peş peşe güzel gelişmeler duyuruldu.",
            "Çocuklar peş peşe bahçe kapısından içeri koştular.",
            "Peş peşe üç bölüm izleyince saat gece yarısını geçti.",
            "Tatilden sonra peş peşe toplantılar başladı.",
        ]),
        ('ayri_yan_yana', [
            "Eski iki dost parktaki bankta yan yana oturdu.",
            "Kitaplıktaki sözlükleri boy sırasına göre yan yana dizdik.",
            "Fotoğrafta bütün aile yan yana gülümseyerek duruyor.",
            "Sahildeki kafeler yan yana sıralanmış, hepsi doluydu.",
            "İki yeni masa pencere kenarına yan yana yerleştirildi.",
            "Yol boyunca yan yana yürüyüp eski günleri andık.",
        ]),
        ('ayri_el_ele', [
            "Mahalle halkı parkı temizlemek için el ele verdi.",
            "İki kardeş okul yolunda el ele yürüyerek ilerledi.",
            "Zor günleri ancak birbirimize el ele vererek aşabiliriz.",
            "Bütün ekipler el ele çalışınca sorun akşama kalmadı.",
            "Yaşlı çift sahil boyunca el ele gezintiye çıktı.",
            "Öğrenciler çevre şenliğinde el ele verip fidan dikti.",
        ]),
        ('ayri_bas_basa', [
            "Önemli kararı konuşmak için müdürle baş başa görüştük.",
            "Hafta sonu ailece baş başa sakin bir akşam geçirdik.",
            "İki arkadaş köşedeki masada baş başa sohbet ediyordu.",
            "Proje ekibi yeni bütçeyi baş başa değerlendirdi.",
            "Uzun zaman sonra annemle baş başa kahve içtim.",
            "Yalnız kalıp düşüncelerimle baş başa dinlenmek istedim.",
        ]),
        ('ayri_sira_disi', [
            "Genç mimar sergide sıra dışı bir tasarım sundu.",
            "Bugün gökyüzünde sıra dışı bir kızıllık vardı.",
            "Bu problem ancak sıra dışı bir yöntemle çözülebilir.",
            "Romanın sıra dışı kurgusu okurları çok şaşırttı.",
            "Sıra dışı fikirleriyle toplantıya bambaşka bir enerji kattı.",
            "Doğa müzesinde sıra dışı fosil örnekleri sergileniyor.",
        ]),
        ('ayri_hafta_sonu', [
            "Hafta sonu hava güneşli olursa pikniğe gideriz.",
            "Bu hafta sonu ailece sahil kasabasına uğrayacağız.",
            "Hafta sonu tatilini evde kitap okuyarak geçirdim.",
            "Mağaza hafta sonu da akşam sekize kadar açık.",
            "Hafta sonu planımızı yağmur ihtimaline göre değiştirdik.",
            "Her hafta sonu sabah erken parkta yürüyüş yapıyorum.",
        ]),
        ('ayri_hafta_ici', [
            "Hafta içi trafik sabahları ve akşamları yoğun oluyor.",
            "Kütüphane hafta içi yedi buçuğa kadar hizmet veriyor.",
            "Hafta içi randevu bulmak hafta sonuna göre daha kolay.",
            "Yoğun hafta içi temposunun ardından biraz dinlenelim.",
            "Hafta içi akşamları düzenli olarak İngilizce çalışıyorum.",
            "Kargolar hafta içi öğleden önce dağıtıma çıkıyor.",
        ]),
        ('ayri_is_birligi', [
            "Üniversite ile belediye yeni bir iş birliği başlattı.",
            "Ekipler arasındaki iş birliği sayesinde proje erken bitti.",
            "İki şirket arasında uzun vadeli bir iş birliği imzalandı.",
            "Bu başarı hepimizin ortak iş birliği ile mümkün oldu.",
            "Yerel üreticilerle yapılan iş birliği pazarı canlandırdı.",
            "Yeni eğitim programı uluslararası iş birliği ile hazırlandı.",
        ]),
        ('ayri_yurt_disi', [
            "Kardeşim yüksek lisans için yurt dışı başvurularını tamamladı.",
            "Yurt dışı uçuşlarında en az üç saat önce havalimanında olun.",
            "Yeni pasaportum gelince yurt dışı gezisine çıkacağım.",
            "Şirket bu yıl yurt dışı fuarlarına daha sık katılıyor.",
            "Yurt dışı kargo teslimatı birkaç iş günü sürüyor.",
            "Yurt dışında yaşayan akrabalarımız yazın bizi ziyaret edecek.",
        ]),
        ('ayri_yurt_ici', [
            "Yurt içi kargolar genellikle iki gün içinde teslim ediliyor.",
            "Tatil döneminde yurt içi uçak biletleri çabuk tükendi.",
            "Bu yıl yurt içi seyahatlerimize ağırlık vermeye karar verdik.",
            "Yurt içi hatlar terminali sabahın erken saatlerinde sakindi.",
            "Yurt içi satış rakamları geçen yıla göre belirgin arttı.",
            "Fuar yurt içi ve yurt dışından yüzlerce katılımcıyı ağırladı.",
        ]),
        ('ayri_ana_dil', [
            "Çocukların ana dil becerileri erken yaşta kitapla güçlenir.",
            "İnsan en rahat ve en doğru kendi ana dilinde anlatır.",
            "Sözlükte ana dil tanımı oldukça sade biçimde verilmiş.",
            "Etkinlikte ana dil eğitimi üzerine verimli konuşmalar yapıldı.",
            "Ana dilini iyi bilen biri yabancı dili de kolay öğrenir.",
            "Bu kitap yazarın ana dilinden özenle Türkçeye çevrildi.",
        ]),
        ('ayri_on_soz', [
            "Kitabın ön söz bölümünde yazar eserin amacını anlatıyor.",
            "Araştırmacı yeni baskı için kısa ama çarpıcı bir ön söz yazdı.",
            "Derginin ön sözünde bu sayının konusu tanıtıldı.",
            "Sözlüğün ön sözünü okuyunca kullanım kurallarını çabuk anladım.",
            "Ünlü profesör öğrencisinin kitabına güzel bir ön söz ekledi.",
            "Ön söz olmadan doğrudan birinci bölüme geçmek istemedik.",
        ]),
        ('bitisik_altyapi', [
            "Şehirdeki internet altyapısı geçen ay baştan sona yenilendi.",
            "Yeni mahallede elektrik ve su altyapısı tamamlanmak üzere.",
            "Güçlü bir teknik altyapı olmadan sistem yükü kaldıramaz.",
            "Belediye yağmur suyu altyapısı için ek çalışma başlattı.",
            "Spor tesislerinin altyapı eksikleri yaz döneminde giderildi.",
            "Eğitimde dijital altyapı yatırımları her geçen yıl artıyor.",
        ]),
        ('bitisik_ustyapi', [
            "Altyapı bitince caddedeki üstyapı düzenlemesine geçildi.",
            "Parkın üstyapı çalışmaları yürüyüş yollarını da kapsıyor.",
            "Yeni köprünün üstyapı montajı gece saatlerinde tamamlandı.",
            "Üstyapı malzemeleri güneş ve yağmura dayanıklı seçildi.",
            "Mühendisler üstyapı projesini son kez gözden geçirdi.",
            "Meydandaki üstyapı yenilemesi şehre ferah bir görünüm kazandırdı.",
        ]),
    ]
    for foc, sents in compounds:
        for s in sents:
            _add_unique(bucket, seen, s, 'koruma_baglac', foc)

    general_baglac = [
        "Ben de yarın sabah erkenden yürüyüşe çıkmayı düşünüyorum.",
        "Sen de bu filmi izlediğinde kesinlikle çok seveceksin.",
        "Hava bugün soğuk ama güneş de güzel parlıyor.",
        "Ödevini bitirdi, masasını da tertemiz topladı.",
        "Evde ekmek kalmamış, süt de almak gerekiyor.",
        "Bu kitap sürükleyici, son bölümü de çok şaşırtıcı.",
        "Öyle hızlı konuştu ki söylediklerini not almakta zorlandım.",
        "O kadar yorulmuşum ki eve girer girmez uyudum.",
        "İyi ki erken çıktık, yoksa trafiğe kalacaktık.",
        "Mademki hazırsın, hemen yola koyulalım.",
        "Otobüs hâlâ gelmedi, acaba bir sorun mu var?",
        "Çayını sıcak mı içersin, yoksa biraz ılık mı?",
        "Bu dosyayı bugün mü teslim edeceğiz, yarın mı?",
        "Yeni kulaklık ses yalıtımında gerçekten başarılı mı?",
        "Yarınki toplantıya sen de katılacak mısın?",
        "Her zaman dürüst ve açık konuşmak gerekir.",
        "Hiç kimse toplantının ertelenmesini beklemiyordu.",
        "Birkaç gün içinde bütün eksikleri tamamlamış oluruz.",
        "Birçok şehirde bahar erken başladı.",
        "Herhangi bir sorun yaşarsan hemen bize haber ver.",
    ]
    for s in general_baglac:
        _add_unique(bucket, seen, s, 'koruma_baglac', 'baglac_genel')

    baglac_extra_subjects = [
        "Müdürümüz", "Arkadaşım", "Kardeşim", "Komşumuz", "Öğretmenimiz",
        "Mimar", "Mühendis", "Avukat", "Editör", "Kuzenim",
        "Teknisyen", "Eczacı", "Doktor", "Antrenör", "Rehber",
    ]
    baglac_extra_preds = [
        "hafta sonu yapılacak toplantıya da katıldı.",
        "hafta içi yoğun çalıştığı için biraz dinlendi.",
        "her şeyi eksiksiz kontrol edip onayladı.",
        "hiçbir şeyi şansa bırakmadan planını kurdu.",
        "iş birliği önerisini hemen kabul etti.",
        "yurt dışı gezisinin fotoğraflarını gösterdi.",
        "yurt içi biletlerini erkenden ayırttı.",
        "kitabın ön sözünü sesli olarak okudu.",
        "ana dil eğitimine büyük önem veriyor.",
        "sıra dışı çözüm önerisiyle alkış topladı.",
        "art arda gelen soruları sakince yanıtladı.",
        "internet altyapısı için yeni rapor hazırladı.",
        "cadde üstyapı çalışmalarını yerinde inceledi.",
        "yan yana duran dosyaları alfabetik dizdi.",
        "yeni bir şey öğrenmekten her zaman mutlu oluyor.",
    ]
    _expand(
        bucket, seen,
        ["{s} {p}"],
        {'s': baglac_extra_subjects, 'p': baglac_extra_preds},
        'koruma_baglac', 'baglac_kisi', rng, limit=130,
    )


def sentences(seed: int = 5000) -> list[dict[str, str]]:
    """Return 3,200-4,000 unique, clean, natural modern Turkish sentences.

    Each item is {'target': str, 'kind': str, 'focus': str}.
    Deduplicated strictly by canonical(target).
    """
    rng = random.Random(seed)
    bucket: list[dict[str, str]] = []
    seen: set[str] = set()

    _build_tech_sentences(bucket, seen, rng)
    _build_daily_sentences(bucket, seen, rng)
    _build_koruma_modern(bucket, seen, rng)
    _build_koruma_cift_unlu(bucket, seen, rng)
    _build_koruma_baglac(bucket, seen, rng)

    rng.shuffle(bucket)
    return bucket


# ---------------------------------------------------------------------------
# Explicit correction and preservation pairs (semantically tailored per category)
# ---------------------------------------------------------------------------

def _build_brand_pairs(bucket: list[dict[str, str]], seen: set[tuple[str, str]], rng: random.Random) -> None:
    cat_frames: dict[str, dict[str, list[str]]] = {
        'video': {
            'loc': ["Yeni belgesel {tok} bu akşam yayımlanacak.", "O eski konser kaydını {tok} tekrar izledik.", "Çocuklar çizgi filmi {tok} açıp izliyor."],
            'abl': ["Tavsiye ettiğin diziyi {tok} indirip kaydettim.", "Bu yemek tarifini {tok} bulup denedik.", "Eğitim videosunu {tok} izleyip not çıkardım."],
            'dat': ["Çektiğimiz kısa videoyu {tok} yükledin mi?", "Bu ay eklenen yeni filmler {tok} düştü mü?", "Beğendiğim bölümleri {tok} kaydedip listeye aldım."],
            'acc': ["Akşam yemeğinden sonra {tok} televizyondan açtık.", "Yolculukta sıkılmamak için {tok} tablette hazırladım.", "Mısır patlatıp {tok} açmaya karar verdik."],
        },
        'social': {
            'loc': ["Sergi fotoğraflarını {tok} büyük bir keyifle inceledim.", "Küçük esnaflar ürünlerini {tok} tanıtıyor.", "Bu fotoğrafçı {tok} harika sokak kareleri paylaşıyor."],
            'abl': ["Kafenin çalışma saatlerini {tok} kontrol ettim.", "Sana az önce {tok} bir gönderi yolladım.", "Duyuruyu {tok} görüp hemen kaydettim."],
            'dat': ["Tatilden döndükten sonra {tok} hiç hikâye atmadım.", "Gökkuşağı videosunu {tok} yüklemeyi unutma!", "Yeni afişi {tok} koymak için hazırladık."],
            'acc': ["Gün içinde {tok} yalnızca iki kez açıyorum.", "Çalışırken dikkatim dağılmasın diye {tok} kapattım.", "Sabah kahvesiyle {tok} kısa bir süre gezdim."],
        },
        'music': {
            'loc': ["Yıllık özet {tok} yayımlanınca herkes paylaştı.", "En sevdiğim şarkılar {tok} tek listede duruyor.", "Yeni albüm {tok} bugün erişime açıldı."],
            'abl': ["Sabah koşusunda {tok} yeni listeyi dinledim.", "Son podcast bölümünü {tok} açıp bitirdim.", "Çalışırken müziği {tok} kısık sesle çalıyoruz."],
            'dat': ["Beğendiğim parçaları {tok} eklemeyi unutmadım.", "Yeni çalma listesini {tok} yükleyip paylaştım.", "Bu yeni şarkıyı {tok} kaydettim."],
            'acc': ["Odaklanmak için {tok} sessiz moda aldım.", "Yürüyüşe çıkarken kulaklığı takıp {tok} açtım.", "Uyumadan önce {tok} zamanlayıcıyla kapattım."],
        },
        'msg': {
            'loc': ["Akşamki buluşma bağlantısı {tok} paylaşıldı.", "Sınıf grubu {tok} bugün çok hareketli.", "O önemli adresi {tok} sabitle, kaybolmasın!"],
            'abl': ["Konum bilgisini {tok} bana hemen atabilir misin?", "Ders notlarını {tok} indirip klasöre koydum.", "Turnuva kuralları {tok} az önce duyuruldu."],
            'dat': ["Bağlantı sorunu yüzünden {tok} biraz geç giriş yaptım.", "Büyük belgeleri {tok} yüklemek çok kolay oldu.", "Yeni ekran görüntüsünü {tok} gönderip yorum istedim."],
            'acc': ["Annem {tok} güncelleyince yazılar büyüdü.", "Rahatsız etmesin diye {tok} sessize aldım.", "Sabah ilk iş {tok} açıp mesajlara baktım."],
        },
        'meeting': {
            'loc': ["Müşteri sunumu {tok} tam saatinde başladı.", "Yarınki röportajı {tok} yapmaya karar verdik.", "Ekip değerlendirmesi {tok} bir saat sürdü."],
            'abl': ["Bağlantı koptuğu için {tok} çıkıp tekrar girdim.", "Eğitim kaydını {tok} indirip ekibe yolladım.", "Toplantı notlarını {tok} dışa aktardık."],
            'dat': ["Ekip üyeleri {tok} bağlanırken kameralarını açtı.", "Lütfen saat dokuzda {tok} katılmayı unutmayın.", "Konuk konuşmacı {tok} birkaç dakika geç bağlandı."],
            'acc': ["Görüşme bitince {tok} kapatıp notları düzenledim.", "Derse girmeden önce {tok} son sürüme güncelledim.", "Bilgisayarı açınca {tok} hemen kontrol ettim."],
        },
        'search': {
            'loc': ["Restoranın yorumlarına {tok} göz attık.", "Bu kelimenin kökenini {tok} araştırdım.", "Müze giriş ücretleri {tok} açıkça yazıyor."],
            'abl': ["Adres tarifini {tok} açıp navigasyonu başlattım.", "Yol durumuna {tok} baktım, trafik yoğunmuş.", "Nöbetçi eczaneyi {tok} bulup yola çıktım."],
            'dat': ["Giriş yaparken {tok} iki aşamalı doğrulama gerekiyor.", "Yeni site haritasını {tok} gönderip onayladık.", "Belgeleri yedeklemek için {tok} bağlandım."],
            'acc': ["Çocuklar ödev için {tok} sıkça kullanıyor.", "Hızlı bir arama için tarayıcıdan {tok} açtım.", "Doğru bilgiyi bulmak adına {tok} kontrol ettim."],
        },
        'dev': {
            'loc': ["Açık kaynak projenin kodları {tok} duruyor.", "Belgelerin tamamı {tok} oldukça düzenli.", "Haftalık görev listesini {tok} güncelliyoruz."],
            'abl': ["Hatanın çözümünü {tok} bulup projeye ekledik.", "Sürüm notlarını {tok} takip edip güncelledik.", "Örnek projeyi {tok} indirip çalıştırdım."],
            'dat': ["Son değişiklikleri {tok} göndermeden önce test et!", "Projeyi {tok} aktarınca yedekleme kolaylaştı.", "Yeni dalı {tok} yükleyip inceleme istedim."],
            'acc': ["Yeni stajyer {tok} bu hafta ilk kez kullandı.", "Kod incelemesi için sabah {tok} açtım.", "Depo ayarlarını yapmak üzere {tok} kontrol ettim."],
        },
        'lang': {
            'loc': ["Otomasyon betiğini {tok} yazıp sunucuda çalıştırdık.", "Öğrenciler ilk derste {tok} hesap makinesi yaptı.", "Veri temizleme işini {tok} kolayca hallettik."],
            'abl': ["Ham tabloyu {tok} hızlıca işleyip özetledik.", "Bozuk satırları {tok} ayıklayıp yeni dosya ürettik.", "Hata ayıklarken {tok} gelen uyarıları okudum."],
            'dat': ["Eski betikleri {tok} taşıyınca bakım kolaylaştı.", "Yeni ekip arkadaşımız {tok} kısa sürede alıştı.", "Veri analizi için {tok} geçmeye karar verdik."],
            'acc': ["Üniversitede ilk dönem {tok} temel düzeyde öğrendik.", "Proje için {tok} yeni sürüme yükselttik.", "Kurs kapsamında {tok} her gün pratik yapıyoruz."],
        },
        'os': {
            'loc': ["Sunucu bilgisayarların çoğu {tok} sorunsuz çalışıyor.", "Güncelleme sonrasında {tok} ses sürücüsü yenilendi.", "Eski bilgisayarım {tok} şaşırtıcı derecede hızlandı."],
            'abl': ["Test ortamını {tok} yeni makineye taşıdık.", "Eski dosyalara {tok} kolayca erişip yedek aldık.", "Yazıcı ayarlarını {tok} yeniden yapılandırdık."],
            'dat': ["Uygulamayı {tok} kurmak birkaç dakika sürdü.", "Yeni yazı tipini {tok} yükleyince tasarım düzeldi.", "Ofisteki iki makineyi de {tok} geçirdik."],
            'acc': ["Güvenlik için {tok} düzenli olarak güncelliyoruz.", "Kurulum sırasında {tok} varsayılan sistem seçtik.", "Ekip bilgisayarda {tok} sorunsuz biçimde kullanıyor."],
        },
        'device': {
            'loc': ["Gece modu {tok} fotoğrafları çok net çekiyor.", "Yeni sürüm {tok} bildirim yönetimini kolaylaştırdı.", "Ayarlar menüsü {tok} biraz farklı yerde duruyor."],
            'abl': ["Fotoğrafları {tok} bilgisayara kabloyla aktardık.", "Dosyaları {tok} doğrudan tablete yolladım.", "Eski rehberi {tok} bulut hesabına kopyaladım."],
            'dat': ["Eski numaralarımı {tok} kablosuz olarak aktardım.", "Bu eklentiyi {tok} kurmak oldukça basit.", "Telefonum {tok} geçince daha hızlı çalıştı."],
            'acc': ["Şarj kablosu bozulunca {tok} arkadaşımın adaptörüyle şarj ettim.", "Yeni güncelleme için {tok} gece şarja bıraktım.", "Fotoğraf çekmek için {tok} çantamdan çıkardım."],
        },
        'net': {
            'loc': ["Misafir odasında {tok} sinyal biraz zayıflıyor.", "Üst katta {tok} bağlantı bazen kopabiliyor.", "Ofis girişinde {tok} hız oldukça iyi."],
            'abl': ["Elektrik gidince telefonum {tok} otomatik koptu.", "İnternet yavaşlayınca {tok} çıkıp mobil veriye geçtim.", "Misafirler {tok} bağlantıyı kapatmayı unutmuş."],
            'dat': ["Lütfen tableti üst kattaki {tok} bağlar mısın?", "Yeni yazıcıyı evdeki {tok} tanımladık.", "Misafirlerin bilgisayarlarını {tok} bağladım."],
            'acc': ["Modemi yeniden başlatınca {tok} tekrar görebildik.", "Gece yatmadan önce {tok} kapattım.", "Telefonum kütüphanedeki {tok} hemen buldu."],
        },
        'doc': {
            'loc': ["Yönetim kurulu raporu {tok} çok düzenli duruyor.", "Bütçe tablosu {tok} eksiksiz hazırlanmış.", "Formülleri {tok} kontrol etmeden dosyayı gönderme!"],
            'abl': ["İmzalanan sözleşmeyi {tok} kontrol edip arşivledim.", "Verileri {tok} kopyalarken tarih sütunu kaymış.", "Tablo özetini {tok} çıkarıp sunuma ekledim."],
            'dat': ["Sunum slaytlarını {tok} çevirince düzen bozulmadı.", "Aylık harcamaları {tok} düzenli olarak işliyoruz.", "Rapor taslağını {tok} aktarıp kaydettim."],
            'acc': ["Çıktıyı alıp {tok} bana gönderebilir misin?", "Raporun son hâlini görmek için {tok} açtım.", "Düzenleme bitince {tok} tekrar kaydettim."],
        },
        'storage': {
            'loc': ["Yedek dosyalar çekmecedeki {tok} güvenle duruyor.", "İşletim sistemi {tok} yüklü olunca çabuk açılıyor.", "Bütün proje arşivi {tok} düzenli saklanıyor."],
            'abl': ["Fotoğrafları {tok} bilgisayara aktarırken elektrik kesildi.", "Büyük video projelerini {tok} okumak zaman kazandırıyor.", "Sunum dosyasını {tok} açıp ekrana yansıttık."],
            'dat': ["Sunum dosyasını {tok} kopyalamayı unutma!", "Yedekleme için hızlı {tok} geçmek mantıklı oldu.", "Eski videoları {tok} taşıyınca bilgisayar rahatladı."],
            'acc': ["Eski belleği çıkarıp yeni {tok} taktık.", "Çantana koymadan önce {tok} güvenle çıkar.", "Bilgisayarcı eski diski söküp hızlı {tok} taktı."],
        },
    }

    for _name, focus, cat, loc, abl, dat, acc, _gen, w_loc, w_abl, w_dat, w_acc in _BRANDS:
        frames = cat_frames[cat]
        for case_key, good_tok, bad_tok in (
            ('loc', loc, w_loc),
            ('abl', abl, w_abl),
            ('dat', dat, w_dat),
            ('acc', acc, w_acc),
        ):
            for tpl in frames[case_key]:
                _add_pair(
                    bucket, seen,
                    tpl.format(tok=good_tok),
                    tpl.format(tok=bad_tok),
                    'teknoloji_marka',
                    focus,
                )
        keep_tpl = rng.choice(frames['loc'])
        keep_sent = keep_tpl.format(tok=loc)
        _add_pair(bucket, seen, keep_sent, keep_sent, 'koruma_teknoloji', focus)

    extra_brand_errs = [
        ("WhatsApp'tan bana mesaj atabilir misin?", "whatsaptan bana mesaj atabilir misin?", "whatsapp"),
        ("WhatsApp'tan gelen ses kaydını dinledim.", "whatsapptan gelen ses kaydını dinledim.", "whatsapp"),
        ("WhatsApp'ta sınıf grubu çok aktif.", "whatsappta sınıf grubu çok aktif.", "whatsapp"),
        ("WhatsApp'ta konum bilgisini paylaştım.", "whatsappda konum bilgisini paylaştım.", "whatsapp"),
        ("YouTube'da izlediğim ders çok açıklayıcıydı.", "youtubeda izlediğim ders çok açıklayıcıydı.", "youtube"),
        ("YouTube'dan yeni bir yemek tarifi öğrendim.", "youtubedan yeni bir yemek tarifi öğrendim.", "youtube"),
        ("YouTube'a video yüklerken internet koptu.", "youtubea video yüklerken internet koptu.", "youtube"),
        ("Instagram'a attığın fotoğraf çok güzel olmuş.", "instagrama attığın fotoğraf çok güzel olmuş.", "instagram"),
        ("Instagram'da hikâye paylaşmayı unutmuşum.", "instagramda hikâye paylaşmayı unutmuşum.", "instagram"),
        ("Netflix'te bu akşam yeni bir belgesel izleyelim.", "netflixte bu akşam yeni bir belgesel izleyelim.", "netflix"),
        ("Netflix'ten indirilen bölüm çevrim dışı izleniyor.", "netflixten indirilen bölüm çevrim dışı izleniyor.", "netflix"),
        ("Spotify'dan yeni müzik listesini açtım.", "spotifydan yeni müzik listesini açtım.", "spotify"),
        ("GitHub'da proje dosyaları düzenli tutuluyor.", "githubda proje dosyaları düzenli tutuluyor.", "github"),
        ("Discord'a bağlanırken mikrofonum kapalıydı.", "discorda bağlanırken mikrofonum kapalıydı.", "discord"),
        ("Telegram'dan ders notlarını hemen indirdim.", "telegramdan ders notlarını hemen indirdim.", "telegram"),
        ("Google'da bu müzenin saatlerini kontrol ettim.", "googleda bu müzenin saatlerini kontrol ettim.", "google"),
        ("iPhone'dan bilgisayara bütün kareleri aktardık.", "iphonedan bilgisayara bütün kareleri aktardık.", "iphone"),
        ("Android'de yeni bildirim ayarı çok pratik.", "androidde yeni bildirim ayarı çok pratik.", "android"),
        ("Wi-Fi'yi kapatıp mobil veriye geçtim.", "wifiyi kapatıp mobil veriye geçtim.", "wifi"),
        ("Wi-Fi'nin şifresi masadaki kartta yazılı.", "wifinin şifresi masadaki kartta yazılı.", "wifi"),
        ("PDF'yi bana WhatsApp'tan gönderebilir misin?", "pdfyi bana whatsaptan gönderebilir misin?", "pdf"),
        ("PDF'yi e-posta ekinde tekrar yolladım.", "pdfyi e-posta ekinde tekrar yolladım.", "pdf"),
        ("Excel'de aylık gider tablosunu hazırladım.", "excelde aylık gider tablosunu hazırladım.", "excel"),
        ("Linux'ta çalışan servis sorunsuz yenilendi.", "linuxta çalışan servis sorunsuz yenilendi.", "linux"),
        ("Windows'ta güncelleme biraz uzun sürdü.", "windowsta güncelleme biraz uzun sürdü.", "windows"),
        ("Python'da yazdığım kod hatasız çalıştı.", "pythonda yazdığım kod hatasız çalıştı.", "python"),
        ("Zoom'da toplantı saat tam onda başladı.", "zoomda toplantı saat tam onda başladı.", "zoom"),
        ("USB'yi takınca dosyalar hemen göründü.", "usbyi takınca dosyalar hemen göründü.", "usb"),
        ("SSD'ye bütün fotoğraf arşivini taşıdık.", "ssdye bütün fotoğraf arşivini taşıdık.", "ssd"),
        ("Bluetooth'la hoparlöre kolayca bağlandık.", "bluetoothla hoparlöre kolayca bağlandık.", "bluetooth"),
        ("QR kodu telefon kamerasıyla okuttuk.", "qr kodu telefon kamerasıyla okuttuk.", "qr_kod"),
        ("HDMI kablosunu televizyonun arkasına taktım.", "hdmi kablosunu televizyonun arkasına taktım.", "hdmi"),
        ("GPS sinyali tünelde kısa süre kesildi.", "gps sinyali tünelde kısa süre kesildi.", "gps"),
    ]
    for tgt, inp, foc in extra_brand_errs:
        _add_pair(bucket, seen, tgt, inp, 'teknoloji_marka', foc)


def _build_title_baglac_pairs(bucket: list[dict[str, str]], seen: set[tuple[str, str]], rng: random.Random) -> None:
    direct_fixes = [
        ("Murat Bey de katılacak.", "Murat Beyde katılacak."),
        ("Selin Hanım da onayladı.", "Selin Hanımda onayladı."),
        ("Kemal Usta da baktı.", "Kemal Ustada baktı."),
        ("Ahmet Bey de yarın ofiste olacak.", "Ahmet Beyde yarın ofiste olacak."),
        ("Defne Hanım da toplantıya yetişti.", "Defne Hanımda toplantıya yetişti."),
        ("Hakan Hoca da raporu beğendi.", "Hakan Hocada raporu beğendi."),
        ("Ali Bey de aynı fikirde olduğunu söyledi.", "Ali Beyde aynı fikirde olduğunu söyledi."),
        ("Ayşe Hanım da bizimle yola çıkacak.", "Ayşe Hanımda bizimle yola çıkacak."),
        ("Yusuf Usta da tesisatı kontrol etti.", "Yusuf Ustada tesisatı kontrol etti."),
        ("Taner Bey de bütçe dosyasını imzaladı.", "Taner Beyde bütçe dosyasını imzaladı."),
        ("Sema Hanım da davetimize olumlu yanıt verdi.", "Sema Hanımda davetimize olumlu yanıt verdi."),
        ("Nihal Hoca da sunuma katkı sundu.", "Nihal Hocada sunuma katkı sundu."),
        ("Okan Bey de bu akşam erken ayrılacak.", "Okan Beyde bu akşam erken ayrılacak."),
        ("Meral Hanım da belgeleri teslim aldı.", "Meral Hanımda belgeleri teslim aldı."),
        ("Hasan Usta da yedek parçayı inceledi.", "Hasan Ustada yedek parçayı inceledi."),
        ("Kerem Bey de öneriyi destekledi.", "Kerem Beyde öneriyi destekledi."),
        ("Ayten Hanım da kahve molasında geldi.", "Ayten Hanımda kahve molasında geldi."),
        ("Pınar Hoca da yeni takvimi paylaştı.", "Pınar Hocada yeni takvimi paylaştı."),
        ("Cem Usta da ölçüyü tekrar aldı.", "Cem Ustada ölçüyü tekrar aldı."),
        ("Elif Hanım da sözleşmeyi gözden geçirdi.", "Elif Hanımda sözleşmeyi gözden geçirdi."),
        ("Murat Bey de toplantıda konuşacak.", "Murat Bey'de toplantıda konuşacak."),
        ("Selin Hanım da yarın izinli olacak.", "Selin Hanım'da yarın izinli olacak."),
        ("Kemal Usta da arızayı yerinde gördü.", "Kemal Usta'da arızayı yerinde gördü."),
        ("Ahmet Bey de yeni teklifi kabul etti.", "Ahmet Bey'de yeni teklifi kabul etti."),
        ("Defne Hanım da aynı otelde kalacak.", "Defne Hanım'da aynı otelde kalacak."),
        ("Hakan Hoca da sınav sorularını kontrol etti.", "Hakan Hoca'da sınav sorularını kontrol etti."),
        ("Taner Bey de akşam bize uğrayacak.", "Taner Bey'de akşam bize uğrayacak."),
        ("Sema Hanım da proje ekibinde yer alacak.", "Sema Hanım'da proje ekibinde yer alacak."),
        ("Yusuf Usta da yarın sabah erken gelecek.", "Yusuf Usta'da yarın sabah erken gelecek."),
        ("Nihal Hoca da kongreye bildiri gönderdi.", "Nihal Hoca'da kongreye bildiri gönderdi."),
    ]
    for tgt, inp in direct_fixes:
        _add_pair(bucket, seen, tgt, inp, 'unvan_baglac', 'unvan_de_da')

    keep_baglac = [
        "Ahmet Bey de yarın ofiste olacak.",
        "Murat Bey de son toplantıya katıldı.",
        "Selin Hanım da yeni tasarımı beğendi.",
        "Kemal Usta da ölçüyü dikkatle aldı.",
        "Defne Hanım da rapor taslağını okudu.",
        "Hakan Hoca da ders notlarını paylaştı.",
        "Ali Bey de müşteriyi arayacağını söyledi.",
        "Ayşe Hanım da davet listesini güncelledi.",
        "Yusuf Usta da kabloyu yenisiyle değiştirdi.",
        "Taner Bey de projeyi zamanında teslim etti.",
        "Sema Hanım da bu öneriye sıcak baktı.",
        "Nihal Hoca da öğrencileri tebrik etti.",
        "Okan Bey de sözleşmeye imza attı.",
        "Meral Hanım da kahvaltıya geç kaldı.",
        "Hasan Usta da musluğu çabucak onardı.",
        "Dosyanın aslı Murat Bey'de bulunuyor.",
        "Yedek anahtar Selin Hanım'da kalmış.",
        "Ölçü defteri Kemal Usta'da duruyor.",
        "İmzalı belge Ahmet Bey'de saklanıyor.",
        "Orijinal proje Defne Hanım'da kayıtlı.",
        "Yeni müfredat Hakan Hoca'da bulunuyor.",
        "Depo anahtarı Yusuf Usta'da olmalı.",
        "Teklif kopyası Taner Bey'de unutulmuş.",
        "Konuk listesi Sema Hanım'da duruyor.",
        "Sunum belleği Nihal Hoca'da kaldı.",
    ]
    for s in keep_baglac:
        _add_pair(bucket, seen, s, s, 'koruma_baglac', 'unvan_de_da_koruma')

    gen_fixes = [
        ("Ben de yarın erken kalkacağım.", "Bende yarın erken kalkacağım."),
        ("Sen de toplantıya katılmalısın.", "Sende toplantıya katılmalısın."),
        ("O da projede büyük emek verdi.", "Oda projede büyük emek verdi."),
        ("Biz de yeni şehre kısa sürede alıştık.", "Bizde yeni şehre kısa sürede alıştık."),
        ("Siz de fikrinizi açıkça paylaşabilirsiniz.", "Sizde fikrinizi açıkça paylaşabilirsiniz."),
        ("Onlar da akşamki konsere bilet aldı.", "Onlarda akşamki konsere bilet aldı."),
        ("Yağmur da başlayınca eve erken döndük.", "Yağmurda başlayınca eve erken döndük."),
        ("Kitap da defter de masanın üzerinde duruyor.", "Kitapta defterde masanın üzerinde duruyor."),
        ("Kardeşim de sınavı başarıyla geçti.", "Kardeşimde sınavı başarıyla geçti."),
        ("Bilgisayar da tablet de şarja takılı.", "Bilgisayarda tablette şarja takılı."),
        ("Hava da bugün oldukça güzel görünüyor.", "Havada bugün oldukça güzel görünüyor."),
        ("Kahve de çay da taze demlendi.", "Kahvede çayda taze demlendi."),
        ("Müdür de teklifi inceleyip onayladı.", "Müdürde teklifi inceleyip onayladı."),
        ("Babam da pazar günü bize uğrayacak.", "Babamda pazar günü bize uğrayacak."),
        ("Annem de bahçedeki çiçekleri suladı.", "Annemde bahçedeki çiçekleri suladı."),
        ("Kedi de koltukta sessizce uyuyor.", "Kedide koltukta sessizce uyuyor."),
        ("Burak da akşamki maça gelecekmiş.", "Burakta akşamki maça gelecekmiş."),
        ("Elif de sunumu büyük bir özenle hazırladı.", "Elifte sunumu büyük bir özenle hazırladı."),
        ("Mert de aynı kursu geçen yıl bitirdi.", "Mertte aynı kursu geçen yıl bitirdi."),
        ("Zeynep de yeni projeye gönüllü oldu.", "Zeynepte yeni projeye gönüllü oldu."),
    ]
    for tgt, inp in gen_fixes:
        _add_pair(bucket, seen, tgt, inp, 'unvan_baglac', 'baglac_de_da')


def _build_double_vowel_pairs(bucket: list[dict[str, str]], seen: set[tuple[str, str]], rng: random.Random) -> None:
    specs = [
        ("maaş", "maş", [
            "Bu ay maaş hesaba erken yattı.",
            "Maaş bordrosunu sistemden indirip sakladım.",
            "Yeni maaş zammı oranları toplantıda duyuruldu.",
            "İlk maaşımı alınca aileme hediye aldım.",
            "Çalışanlar maaş ödemesini her ayın başında alıyor.",
            "Kira sonrası maaşın yarısı elimizde kaldı.",
        ]),
        ("saat", "sat", [
            "Toplantı saat dokuzda sessiz salonda başladı.",
            "İki saat boyunca yağmur altında otobüs bekledik.",
            "Duvar saati yine beş dakika geri kalmış.",
            "Yarın saat onda klinik randevum var.",
            "Uçak kalkış saatini ekrandan tekrar kontrol ettik.",
            "Çalışma saatlerimizi yeni programa göre güncelledik.",
        ]),
        ("inşaat", "inşat", [
            "Sokağın başındaki inşaat temmuz ayında tamamlanacak.",
            "İnşaat mühendisi planı sahada kontrol etti.",
            "Yağış nedeniyle inşaat işlerine ara verildi.",
            "İnşaat gürültüsü akşamüstü tamamen kesildi.",
            "Yeni kütüphane inşaatı hızla ilerliyor.",
            "İnşaat alanı güvenlik şeridiyle kapatıldı.",
        ]),
        ("sanat", "sanaat", [
            "Bu şehirde sanat etkinlikleri oldukça canlı.",
            "Sanat galerisinde yeni bir sergi açıldı.",
            "Ebru sanatını öğrenmek sabır gerektiriyor.",
            "Müzedeki sanat eserleri büyük ilgi gördü.",
            "Sanat dergisinin yeni sayısını aldım.",
            "Okuldaki sanat kulübü harika işler çıkardı.",
        ]),
        ("kanaat", "kanat", [
            "Toplantıda bu konuda olumlu bir kanaat oluştu.",
            "Jüri ortak bir kanaate varıp sonucu açıkladı.",
            "Benim kanaatime göre yeni plan daha pratik.",
            "İlk bakışta kesin kanaat belirtmek istemedim.",
            "Veriler bu kanaati açıkça destekliyor.",
            "Sonunda hepimiz aynı kanaate ulaştık.",
        ]),
        ("itaat", "itat", [
            "Trafik kurallarına itaat herkesin güvenliğini korur.",
            "Eğitimli köpek komutlara hemen itaat etti.",
            "Güvenlik uyarısına itaat eden ekip kazayı önledi.",
            "Hakemin kararına sakinlikle itaat edildi.",
            "Kurallara itaat sayesinde organizasyon düzenli sürdü.",
            "Kaptan fırtınada ekipten tam itaat istedi.",
        ]),
        ("matbaa", "matba", [
            "Yeni kitaplar şehir dışındaki matbaada basıldı.",
            "Broşürleri almak için öğlen matbaaya uğradık.",
            "Matbaa makineleri gece boyunca aralıksız çalıştı.",
            "Renk örneğini matbaadan onaylayıp geri gönderdik.",
            "Derginin son baskısı matbaadan zamanında geldi.",
            "Bu küçük matbaa özel defterler de üretiyor.",
        ]),
        ("faaliyet", "faliyet", [
            "Derneğin kültür faaliyetleri bu hafta başladı.",
            "Yıllık faaliyet raporu üyelerle paylaşıldı.",
            "Gönüllü faaliyet grubuna yeni öğrenciler katıldı.",
            "Şirketin yurt dışı faaliyet alanı büyüdü.",
            "Bu faaliyet mahalle çocuklarına çok iyi geldi.",
            "Spor faaliyetleri yaz tatilinde de sürecek.",
        ]),
        ("koordinasyon", "kordinasyon", [
            "İyi koordinasyon sayesinde proje erken tamamlandı.",
            "Acil durumlarda koordinasyon merkezi hemen devreye girer.",
            "Bölümler arası koordinasyon toplantısı verimli geçti.",
            "Ekipteki koordinasyon eksikliği gecikmeye yol açtı.",
            "Konser öncesi teknik koordinasyon sorunsuz sağlandı.",
            "El-göz koordinasyonu düzenli pratikle gelişir.",
        ]),
        ("kooperatif", "koperatif", [
            "Köy kooperatifi taze zeytinyağı ve bal üretiyor.",
            "Kooperatif üyeleri yeni bütçeyi oy birliğiyle onayladı.",
            "Tarım kooperatifi çiftçilere tohum desteği sağladı.",
            "Sebzelerimizi yerel bir kooperatif dükkânından alıyoruz.",
            "Kooperatifin yıllık gelir raporu açıkça paylaşıldı.",
            "Kadın girişimcilerin kurduğu kooperatif ödül kazandı.",
        ]),
        ("maalesef", "malesef", [
            "Maalesef bugünkü sunuma yetişemeyeceğim.",
            "Biletler maalesef dün akşam tükenmiş.",
            "Yağmur dinmeyince geziyi maalesef erteledik.",
            "Aradığınız renk maalesef mağazada kalmadı.",
            "Maalesef bu dosya eski arşivde de bulunamadı.",
            "Süre dolduğu için başvuru maalesef kabul edilmedi.",
        ]),
        ("müsaade", "müsade", [
            "Kısa bir soru için müsaade isteyebilir miyim?",
            "Müsaade ederseniz önce notları ben paylaşayım.",
            "Müsaadenizle hemen arayıp geri döneceğim.",
            "Doktor hastanın yürüyüşüne sonunda müsaade etti.",
            "Hava müsaade ederse yarın sahile inelim.",
            "Apartman yönetiminden çalışma için müsaade aldık.",
        ]),
        ("tabii", "tabi", [
            "Tabii, yarın öğleden sonra buluşabiliriz.",
            "Bu kadar çalışınca yorulman çok tabii.",
            "Tabii ki sana notlarımı ödünç veririm.",
            "İlk günlerde biraz zorlanmak son derece tabii.",
            "Tabii, belgeyi şimdi sana e-postayla atayım.",
            "Farklı fikirlerin çıkması toplantıda çok tabii.",
        ]),
        ("fiil", "fil", [
            "Türkçede cümledeki fiil genellikle sonda yer alır.",
            "Öğretmen tahtaya beş farklı fiil örneği yazdı.",
            "Söz ile fiil birbirini tutarsa güven artar.",
            "Sınavda fiil çekimleri sorusunda hiç takılmadım.",
            "İyi düşünceleri fiile dökmek en önemli adımdır.",
            "Paragraftaki her fiil geniş zamanla çekimlenmiş.",
        ]),
        ("şiir", "şir", [
            "Akşamki etkinlikte genç şair yeni şiirini okudu.",
            "Çantamda her zaman küçük bir şiir kitabı taşırım.",
            "Bu şiir sade diliyle herkesi derinden etkiledi.",
            "Türkçe ödevinde sevdiğimiz bir şiiri ezberledik.",
            "Şiir gecesi sıcak ve samimi bir havada geçti.",
            "Derginin arka kapağında kısa bir şiir yayımlandı.",
        ]),
    ]

    def _replace_word_case_aware(text: str, good: str, bad: str) -> str:
        def _sub(m: re.Match[str]) -> str:
            w = m.group(0)
            if w[0].isupper():
                return upper_first(bad) + w[len(good):]
            return bad + w[len(good):]
        return re.sub(r'\b' + re.escape(good), _sub, text, count=1, flags=re.IGNORECASE)

    for good, bad, sents in specs:
        for s in sents[:4]:
            _add_pair(bucket, seen, s, s, 'koruma_cift_unlu', good)
        for s in sents[2:5]:
            wrong = _replace_word_case_aware(s, good, bad)
            if wrong != s:
                _add_pair(bucket, seen, s, wrong, 'koruma_cift_unlu', good)


def _build_compound_pairs(bucket: list[dict[str, str]], seen: set[tuple[str, str]], rng: random.Random) -> None:
    groups = [
        ("her_sey", "her şey", "herşey", [
            "Her şey eskisinden daha düzenli görünüyor.",
            "Masadaki her şeyi kutuya özenle yerleştirdim.",
            "Sabah olunca her şeye yeniden başlayacağız.",
            "Sağlık her şeyden önce gelen en büyük değer.",
            "Toplantıdaki her şey tutanağa eksiksiz yazıldı.",
            "Her şeyin zamanla yoluna gireceğine inanıyorum.",
        ]),
        ("bir_sey", "bir şey", "birşey", [
            "Sana anlatmam gereken önemli bir şey var.",
            "Akşam için hafif bir şeyler hazırlayalım.",
            "Çantada aradığım bir şeyi hâlâ bulamadım.",
            "Seni üzen bir şey olduysa lütfen söyle.",
            "Unuttuğumuz bir şey kaldı mı kontrol edelim.",
            "Bu kutunun içinde kırılacak bir şey olabilir.",
        ]),
        ("hicbir_sey", "hiçbir şey", "hiçbirşey", [
            "Karanlıkta odanın içinde hiçbir şey görünmüyordu.",
            "Bu küçük aksilik için hiçbir şey kaybetmedik.",
            "Dolapta kahvaltılık hiçbir şey kalmamış.",
            "Bizi engelleyecek hiçbir şey yok, başlayalım.",
            "Sınavda çalışmadığım hiçbir şey çıkmadı.",
            "Yağmur yüzünden dışarıda hiçbir şey yapamadık.",
        ]),
        ("hicbir_sey_alt", "hiçbir şey", "hiç bir şey", [
            "Bu kadar beklememize rağmen hiçbir şey değişmedi.",
            "Raporun sonunda eksik hiçbir şey bırakmadık.",
            "Masada notlardan başka hiçbir şey durmuyordu.",
            "Konuşmadan sonra belirsiz hiçbir şey kalmadı.",
        ]),
        ("art_arda", "art arda", "artarda", [
            "İki gün art arda yağmur yağınca serinledi.",
            "Takım üç maçı art arda kazanarak lider oldu.",
            "Art arda gelen telefonlara yetişmekte zorlandım.",
            "Soruları art arda sormadan önce bir nefes al.",
            "Haftada iki sınav art arda konulmuş.",
            "Şimşekler gökyüzünde art arda çaktı.",
        ]),
        ("pes_pese", "peş peşe", "peşpeşe", [
            "İki teslimat peş peşe gelince koridor doldu.",
            "Peş peşe yapılan duyurular herkesi bilgilendirdi.",
            "Üç bölüm peş peşe izleyip televizyonu kapattık.",
            "Müşteriler dükkâna peş peşe giriş yaptı.",
            "Toplantılar öğleden sonra peş peşe sıralandı.",
            "Başarılı sonuçlar peş peşe açıklanmaya başladı.",
        ]),
        ("yan_yana", "yan yana", "yanyana", [
            "İki arkadaş bankta yan yana oturup konuştu.",
            "Klasörleri tarih sırasına göre yan yana dizdik.",
            "Sahildeki kafeler yan yana ışıl ışıldı.",
            "Aile fotoğrafında herkes yan yana gülümsüyordu.",
            "Bisikletleri duvar kenarına yan yana bıraktık.",
            "Masalar sınıf düzeninde yan yana konuldu.",
        ]),
        ("el_ele", "el ele", "elele", [
            "Bütün ekip el ele verince iş erken bitti.",
            "Çocuklar park yolunda el ele yürüyorlardı.",
            "Zorlukları komşularla el ele aşabiliriz.",
            "Gönüllüler sahil temizliğinde el ele çalıştı.",
            "Yaşlı çift sokakta el ele geziyordu.",
            "Öğrenciler projede el ele verip sergi açtı.",
        ]),
        ("bas_basa", "baş başa", "başbaşa", [
            "Bu konuyu müdürle baş başa görüşeceğim.",
            "Akşam evde ailece baş başa yemek yedik.",
            "İki kardeş balkonda baş başa sohbet etti.",
            "Kararı vermeden önce baş başa değerlendirdik.",
            "Uzun süredir dostumla baş başa oturamamıştık.",
            "Sessiz odada kitaplarımla baş başa kaldım.",
        ]),
        ("sira_disi", "sıra dışı", "sıradışı", [
            "Sergide oldukça sıra dışı eserler vardı.",
            "Mimar bu proje için sıra dışı bir plan çizdi.",
            "Bugün gökyüzünde sıra dışı bulutlar belirdi.",
            "Genç yazarın sıra dışı dili çok beğenildi.",
            "Sorunu sıra dışı bir yaklaşımla çözdüler.",
            "Müzikteki sıra dışı ritim herkesi şaşırttı.",
        ]),
        ("hafta_sonu", "hafta sonu", "haftasonu", [
            "Hafta sonu hava güzel olursa sahile ineriz.",
            "Bu hafta sonu ailemi ziyaret etmeye gideceğim.",
            "Hafta sonu tatilinde bol bol dinlendim.",
            "Müze hafta sonu da ziyarete açık olacak.",
            "Hafta sonu sabahları erken kalkıp koşuyorum.",
            "Kafe hafta sonu oldukça kalabalık oluyor.",
        ]),
        ("hafta_ici", "hafta içi", "haftaiçi", [
            "Hafta içi trafik sabahları çok yoğun.",
            "Kütüphane hafta içi akşam sekize kadar açık.",
            "Hafta içi randevulara yetişmek bazen zor.",
            "Yoğun hafta içi günleri sonunda bitti.",
            "Hafta içi her akşam yarım saat kitap okurum.",
            "Teslimatlar hafta içi mesai saatinde yapılıyor.",
        ]),
        ("is_birligi", "iş birliği", "işbirliği", [
            "İki kurum arasında verimli bir iş birliği kuruldu.",
            "Bu başarı ortak iş birliği sayesinde geldi.",
            "Ekipler iş birliği içinde çalışarak süreyi kısalttı.",
            "Üniversiteyle yeni bir iş birliği sözleşmesi imzalandı.",
            "Yerel esnafla iş birliği mahalleye hareket kattı.",
            "İş birliği önerisi toplantıda oy birliğiyle kabul edildi.",
        ]),
        ("yurt_disi", "yurt dışı", "yurtdışı", [
            "Yurt dışı başvuruları bu ay sonunda kapanıyor.",
            "Şirket yurt dışı fuarında standını açtı.",
            "Yurt dışı uçuşlarında pasaport süresi kontrol edilir.",
            "Kargo yurt dışı teslimatını dört günde tamamladı.",
            "Yurt dışından gelen konukları otelde ağırladık.",
            "Yazın kısa bir yurt dışı tatili planlıyoruz.",
        ]),
        ("yurt_ici", "yurt içi", "yurtiçi", [
            "Yurt içi kargolar iki gün içinde ulaşıyor.",
            "Bu yıl yurt içi gezilerine öncelik verdik.",
            "Yurt içi hatlar terminali sabah sakindi.",
            "Yurt içi bilet fiyatları kampanyayla düştü.",
            "Fuar yurt içi firmaların yoğun ilgisini çekti.",
            "Yurt içi satış raporu toplantıda sunuldu.",
        ]),
        ("ana_dil", "ana dil", "anadil", [
            "Ana dil eğitimi okul öncesi dönemde başlar.",
            "İnsan duygularını en iyi ana dilinde ifade eder.",
            "Kitap yazarın ana dilinden özenle çevrildi.",
            "Konferansta ana dil bilinci üzerine konuşuldu.",
            "Güçlü ana dil temeli yabancı dil öğrenimini kolaylaştırır.",
            "Araştırma ana dil kullanımına odaklanıyor.",
        ]),
        ("on_soz", "ön söz", "önsöz", [
            "Kitabın ön sözü okuyucuya güzel bir giriş sunuyor.",
            "Yazar yeni baskı için uzun bir ön söz yazdı.",
            "Derginin ön sözünde sayının teması anlatıldı.",
            "Sözlük ön sözünde kısaltmalar tek tek açıklanmış.",
            "Profesör kitaba kısa ve anlamlı bir ön söz ekledi.",
            "Ön sözü okuduktan sonra birinci bölüme geçtim.",
        ]),
        # TDK: altyapı and üstyapı are written JOINED (bitişik).
        ("altyapi", "altyapı", "alt yapı", [
            "Mahalledeki fiber internet altyapısı yenilendi.",
            "Güçlü bir altyapı olmadan sistem hızlanmaz.",
            "Belediye yağmur suyu altyapısı üzerinde çalışıyor.",
            "Spor okulunun altyapı takımı finale yükseldi.",
            "Eğitimde dijital altyapı yatırımları sürüyor.",
            "Caddede elektrik ve su altyapısı tamamlandı.",
        ]),
        ("ustyapi", "üstyapı", "üst yapı", [
            "Altyapı bitince üstyapı çalışmalarına başlandı.",
            "Meydandaki üstyapı düzenlemesi çok beğenildi.",
            "Köprünün üstyapı montajı gece yapıldı.",
            "Üstyapı malzemeleri hava koşullarına dayanıklı seçildi.",
            "Parkın üstyapı yenilemesi eylülde bitecek.",
            "Mimarlar üstyapı projesini son kez inceledi.",
        ]),
    ]

    def _replace_phrase_case_aware(text: str, good: str, bad: str) -> str:
        def _sub(m: re.Match[str]) -> str:
            w = m.group(0)
            if w[0].isupper():
                return upper_first(bad)
            return bad
        return re.sub(r'\b' + re.escape(good), _sub, text, count=1, flags=re.IGNORECASE)

    for foc, good, bad, sents in groups:
        corr_n = len(sents) if foc.endswith('_alt') else 5
        for s in sents[:corr_n]:
            wrong = _replace_phrase_case_aware(s, good, bad)
            if wrong != s:
                _add_pair(bucket, seen, s, wrong, 'bitisik_ayri', foc)
        if not foc.endswith('_alt'):
            for s in sents[4:6]:
                _add_pair(bucket, seen, s, s, 'bitisik_ayri', foc + '_koruma')


def explicit_pairs(seed: int = 5001) -> list[dict[str, str]]:
    """Return 600-1,000 unique explicit correction and preservation pairs.

    Each item is {'target': str, 'input': str, 'kind': str, 'focus': str}.
    """
    rng = random.Random(seed)
    bucket: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()

    _build_brand_pairs(bucket, seen, rng)
    _build_title_baglac_pairs(bucket, seen, rng)
    _build_double_vowel_pairs(bucket, seen, rng)
    _build_compound_pairs(bucket, seen, rng)

    rng.shuffle(bucket)
    return bucket


if __name__ == '__main__':
    sents = sentences()
    pairs = explicit_pairs()
    print(f'sentences: {len(sents)}, unique canonical: {len({canonical(x["target"]) for x in sents})}')
    print(f'explicit_pairs: {len(pairs)}, unique (input,target): {len({(x["input"], x["target"]) for x in pairs})}')
