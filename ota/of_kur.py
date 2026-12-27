#!/usr/bin/env python3
"""OrangeFox recovery imajina OTA "guncelleme yukleniyor" ekranini ekler.

of_kur.py <temel.img> <cikti.img>

Recovery ikilisi, cekirdek, dtb ve recovery dtbo degismez; yalniz ramdisk'e dosya eklenir ve
init.recovery.service.rc'ye tek satir (exec) yazilir. Once temel imaj aynen yeniden paketlenip
bayt bayt karsilastirilir: paketleyici hataliysa durur.
"""
import gzip, hashlib, os, re, struct, sys

BURASI = os.path.dirname(os.path.abspath(__file__))
PS = 4096
METIN = {
    "tr": dict(hazir="Güncelleme hazırlanıyor", baslik="Güncelleme yükleniyor", bitti="Telefon yeniden başlatılıyor",
               not1="Bu işlem birkaç dakika sürebilir.", not2="Telefonu kapatmayın.", yuzde="%%{n}",
               hata="Güncelleme yüklenemedi", hata1="Telefon açılmazsa ROM dosyasını", hata2="OrangeFox'tan yeniden yükleyin.",
               yeniden="Telefonu yeniden başlat", fox="OrangeFox'u aç"),
    "en": dict(hazir="Preparing update", baslik="Installing update", bitti="Restarting your phone",
               not1="This may take several minutes.", not2="Don't turn off your phone.", yuzde="{n}%%",
               hata="Couldn't install update", hata1="If your phone doesn't start, install the", hata2="ROM file again from OrangeFox.",
               yeniden="Restart phone", fox="Open OrangeFox"),
}
YAZI = "#FFFFFF"
SOLUK = "#9A9CA3"


# ---------------------------------------------------------------- boot imaji (baslik v2)
def hiza(x):
    return (x + PS - 1) // PS * PS


def ac(d):
    assert d[:8] == b"ANDROID!"
    ks, _, rs, _, ss, _, _, ps, hv, _ = struct.unpack("<10I", d[8:48])
    assert (ps, hv, ss) == (PS, 2, 0), "beklenmeyen baslik"
    rds, rdo, hs = struct.unpack("<IQI", d[1632:1648])
    dts, _ = struct.unpack("<IQ", d[1648:1660])
    o = PS
    k = d[o:o + ks]; o += hiza(ks)
    r = d[o:o + rs]; o += hiza(rs)
    assert rdo == o and hs == 1660
    rd = d[o:o + rds]; o += hiza(rds)
    dt = d[o:o + dts]; o += hiza(dts)
    assert o == len(d), "imajin sonunda beklenmeyen veri"
    return k, r, rd, dt


def paketle(temel, k, r, rd, dt):
    h = bytearray(temel[:PS])
    struct.pack_into("<I", h, 16, len(r))
    struct.pack_into("<IQ", h, 1632, len(rd), PS + hiza(len(k)) + hiza(len(r)))
    s = hashlib.sha1()
    for p in (k, r, b"", rd, dt):
        s.update(p); s.update(struct.pack("<I", len(p)))
    h[576:608] = s.digest().ljust(32, b"\0")
    return bytes(h) + b"".join(p.ljust(hiza(len(p)), b"\0") for p in (k, r, rd, dt))


# ---------------------------------------------------------------- cpio (newc)
def cpio_oku(b):
    o, l = 0, []
    while True:
        assert b[o:o + 6] == b"070701", hex(o)
        a = [int(b[o + 6 + i * 8:o + 14 + i * 8], 16) for i in range(13)]
        ad = b[o + 110:o + 110 + a[11] - 1].decode()
        v = (o + 110 + a[11] + 3) & ~3
        if ad == "TRAILER!!!":
            return l, b[o:]
        l.append([ad, a, b[v:v + a[6]]])
        o = (v + a[6] + 3) & ~3


def cpio_yaz(l, son):
    c = bytearray()
    for ad, a, veri in l:
        a = list(a); a[6] = len(veri); a[11] = len(ad.encode()) + 1
        c += b"070701" + b"".join(b"%08x" % x for x in a) + ad.encode() + b"\0"
        c += b"\0" * (-len(c) % 4); c += veri; c += b"\0" * (-len(c) % 4)
    return bytes(c) + son


# ---------------------------------------------------------------- tema
def metin(m, y, font, renk=YAZI, kosul=""):
    m = m.replace("&", "&amp;").replace("<", "&lt;")
    return (f'\t\t\t<text>{kosul}<font resource="{font}" color="{renk}"/>'
            f'<placement x="540" y="{y}" placement="4"/><text>{m}</text></text>\n')


def kos(*k):
    return "".join(f'<condition var1="{a}" op="{o.replace("<", "&lt;").replace(">", "&gt;")}" var2="{b}"/>' for a, o, b in k)


def splash(t):
    return f'''<?xml version="1.0"?>
<recovery>
	<details><resolution width="1080" height="1920"/><themeversion>3</themeversion></details>
	<resources>
		<image name="halka" filename="OTA/ota_halka001" retainaspect="1"/>
		<font name="baslik" filename="InterDisplay-Medium.ttf" size="62"/>
		<font name="not" filename="InterDisplay-Regular.ttf" size="40"/>
	</resources>
	<!-- Aritmetik yalniz burada hesaplanir; yerlesimde dogrudan yazilirsa 0 olur -->
	<variables>
		<variable name="ota_s_halka" value="%center_y%-330"/>
		<variable name="ota_s_baslik" value="%center_y%-60"/>
		<variable name="ota_s_not" value="%center_y%+1000"/>
	</variables>
	<pages>
		<page name="splash">
			<background color="#000000"/>
			<image><image resource="halka"/><placement x="540" y="%ota_s_halka%" placement="4"/></image>
{metin(t["hazir"], "%ota_s_baslik%", "baslik")}{metin(t["not2"], "%ota_s_not%", "not", SOLUK)}		</page>
	</pages>
</recovery>
'''


def sayfa(t):
    yuzde = "".join(
        metin(t["yuzde"].format(n=n), "%ota_y_yuzde%", "ota_yuzde", SOLUK,
              kos(("ui_progress", ">=", n), ("ui_progress", "<", n + 1)))
        for n in range(100))
    yuzde += metin(t["yuzde"].format(n=100), "%ota_y_yuzde%", "ota_yuzde", SOLUK, kos(("ui_progress", ">=", 100)))
    return f'''<?xml version="1.0"?>
<!-- Yalniz OTA komutuyla acilista devreye girer: /system/bin/ota_ekran.sh -->
<recovery>
	<variables>
		<variable name="ota_ekran" value="1"/>
		<variable name="ota_basladi" value="0"/>
		<variable name="ota_sure" value="yok"/>
		<variable name="ota_y_halka" value="%center_y%-330"/>
		<variable name="ota_y_baslik" value="%center_y%-60"/>
		<variable name="ota_y_yuzde" value="%center_y%+40"/>
		<variable name="ota_y_cubuk" value="%center_y%+120"/>
		<variable name="ota_y_not1" value="%center_y%+940"/>
		<variable name="ota_y_not2" value="%center_y%+1000"/>
		<variable name="ota_y_hata" value="%center_y%-620"/>
		<variable name="ota_y_hbaslik" value="%center_y%-410"/>
		<variable name="ota_y_hata1" value="%center_y%-310"/>
		<variable name="ota_y_hata2" value="%center_y%-250"/>
		<variable name="ota_y_gunluk" value="%center_y%-150"/>
		<variable name="ota_y_dugme1" value="%center_y%+800"/>
		<variable name="ota_y_dugme2" value="%center_y%+970"/>
	</variables>
	<resources>
		<animation name="ota_halka" filename="OTA/ota_halka" retainaspect="1"/>
		<image name="ota_cubuk_bos" filename="OTA/ota_cubuk_bos" retainaspect="1"/>
		<image name="ota_cubuk_dolu" filename="OTA/ota_cubuk_dolu" retainaspect="1"/>
		<image name="ota_hata" filename="OTA/ota_hata" retainaspect="1"/>
		<image name="ota_dugme_mavi" filename="OTA/ota_dugme_mavi" retainaspect="1"/>
		<image name="ota_dugme_gri" filename="OTA/ota_dugme_gri" retainaspect="1"/>
		<font name="ota_baslik" filename="InterDisplay-Medium.ttf" size="62"/>
		<font name="ota_yuzde" filename="InterDisplay-Regular.ttf" size="50"/>
		<font name="ota_not" filename="InterDisplay-Regular.ttf" size="40"/>
		<font name="ota_dugme" filename="InterDisplay-Medium.ttf" size="44"/>
		<font name="ota_gunluk" filename="FiraCode-Regular.ttf" size="24"/>
	</resources>
	<pages>
		<!-- Ayiricilar: OrangeFox'un kendi sayfalari *_asil adiyla durur -->
		<page name="main">
			<action>{kos(("ota_ekran", "=", 1))}<action function="page">ota_hata</action></action>
			<action>{kos(("ota_ekran", "!=", 1))}<action function="page">main_asil</action></action>
		</page>
		<page name="action_page">
			<action>{kos(("ota_ekran", "=", 1))}<action function="page">ota_guncelle</action></action>
			<action>{kos(("ota_ekran", "!=", 1))}<action function="page">action_page_asil</action></action>
		</page>

		<page name="ota_guncelle">
			<background color="#000000"/>
			<animation>
				<resource name="ota_halka"/>
				<placement x="540" y="%ota_y_halka%" placement="4"/>
				<speed fps="30" render="1"/>
				<loop frame="1" start="1"/>
			</animation>
{metin(t["baslik"], "%ota_y_baslik%", "ota_baslik", YAZI, kos(("ui_progress", "<", 100)))}{metin(t["bitti"], "%ota_y_baslik%", "ota_baslik", YAZI, kos(("ui_progress", ">=", 100)))}{yuzde}			<progressbar>
				<placement x="220" y="%ota_y_cubuk%"/>
				<resource empty="ota_cubuk_bos" full="ota_cubuk_dolu"/>
				<data name="ui_progress"/>
			</progressbar>
{metin(t["not1"], "%ota_y_not1%", "ota_not", SOLUK)}{metin(t["not2"], "%ota_y_not2%", "ota_not", SOLUK)}
			<!-- Ekran guncelleme boyunca kapanmaz; kullanicinin kayitli suresi sonda geri konur -->
			<action>
				{kos(("ota_sure", "=", "yok"))}
				<action function="set">ota_sure=%tw_screen_timeout_secs%</action>
				<action function="set">tw_screen_timeout_secs=0</action>
			</action>
			<action>
				{kos(("ui_progress", ">=", 100), ("ota_sure", "!=", "yok"))}
				<action function="set">tw_screen_timeout_secs=%ota_sure%</action>
			</action>
			<action>
				{kos(("ota_basladi", "=", 0))}
				<action function="set">ota_basladi=1</action>
				<action function="%tw_action%">%tw_action_param%</action>
			</action>
		</page>

		<!-- Basarili kurulumda recovery kendisi yeniden baslatir; ana sayfaya yalniz kurulum basarisizsa gelinir -->
		<page name="ota_hata">
			<background color="#000000"/>
			<image><image resource="ota_hata"/><placement x="540" y="%ota_y_hata%" placement="4"/></image>
{metin(t["hata"], "%ota_y_hbaslik%", "ota_baslik")}{metin(t["hata1"], "%ota_y_hata1%", "ota_not", SOLUK)}{metin(t["hata2"], "%ota_y_hata2%", "ota_not", SOLUK)}			<console>
				<placement x="90" y="%ota_y_gunluk%" w="900" h="520"/>
				<color foreground="{SOLUK}" background="#000000" scroll="#000000"/>
				<font resource="ota_gunluk"/>
			</console>
			<button>
				<placement x="540" y="%ota_y_dugme1%" placement="4"/>
				<font resource="ota_dugme" color="#FFFFFF"/>
				<text>{t["yeniden"]}</text>
				<image resource="ota_dugme_mavi"/>
				<action function="reboot">system</action>
			</button>
			<button>
				<placement x="540" y="%ota_y_dugme2%" placement="4"/>
				<font resource="ota_dugme" color="#FFFFFF"/>
				<text>{t["fox"]}</text>
				<image resource="ota_dugme_gri"/>
				<action function="set">ota_ekran=0</action>
				<action function="page">main_asil</action>
			</button>
			<action>
				{kos(("ota_sure", "!=", "yok"))}
				<action function="set">tw_screen_timeout_secs=%ota_sure%</action>
			</action>
		</page>
	</pages>
</recovery>
'''


def degistir(s, eski, yeni):
    assert s.count(eski) == 1, (eski, s.count(eski))
    return s.replace(eski, yeni)


def main(temel_yol, cikti_yol):
    temel = open(temel_yol, "rb").read()
    k, r, rd, dt = ac(temel)
    assert paketle(temel, k, r, rd, dt) == temel, "paketleyici temel imaji aynen uretemedi"
    ham = gzip.decompress(r)
    l, son = cpio_oku(ham)
    assert cpio_yaz(l, son) == ham[:len(cpio_yaz(l, son))] and not ham[len(cpio_yaz(l, son)):].strip(b"\0"), "cpio aynen uretilemedi"
    son = son.rstrip(b"\0"); son += b"\0" * (-len(son) % 4 or 4)
    adlar = {e[0]: e for e in l}
    oku = lambda ad: adlar[ad][2].decode()
    tarih = adlar["twres/ui.xml"][1][5]
    ino = max(e[1][0] for e in l)

    def ekle(ad, veri, kip):
        nonlocal ino
        assert ad not in adlar, ad
        ino += 1
        e = [ad, [ino, kip, 0, 0, 2 if kip & 0o40000 else 1, tarih, 0, 0, 0, 0, 0, 0, 0], veri]
        l.append(e); adlar[ad] = e

    def dosya(ad, veri, kip=0o100644):
        p = ad.split("/")
        for i in range(1, len(p)):
            ust = "/".join(p[:i])
            if ust not in adlar:
                ekle(ust, b"", 0o40755)
        ekle(ad, veri if isinstance(veri, bytes) else veri.encode(), kip)

    # OrangeFox'un sayfalari: OTA kipindeki kopyada yalniz iki sayfanin adi degisir
    uni = degistir(oku("twres/pages/universal.xml"), '<page name="action_page">', '<page name="action_page_asil">')
    ana = degistir(oku("twres/pages/main.xml"), '<page name="main">', '<page name="main_asil">')
    ui = degistir(oku("twres/ui.xml"), '\t\t<xml name="/twres/pages/fox.xml"/>', '\t\t<xml name="/twres/pages/ota_ekran.xml"/>\n\t\t<xml name="/twres/pages/fox.xml"/>')
    dosya("twres/ota/ortak/ui.xml", ui)
    dosya("twres/ota/ortak/pages/universal.xml", uni)
    dosya("twres/ota/ortak/pages/main.xml", ana)
    for d, t in METIN.items():
        dosya(f"twres/ota/{d}/splash.xml", splash(t))
        dosya(f"twres/ota/{d}/pages/ota_ekran.xml", sayfa(t))
    v = os.path.join(BURASI, "varlik")
    for f in sorted(os.listdir(v)):
        dosya("twres/images/OTA/" + f, open(os.path.join(v, f), "rb").read())
    sh = open(os.path.join(BURASI, "ota_ekran.sh"), "rb").read().replace(b"\r\n", b"\n")
    dosya("system/bin/ota_ekran.sh", sh, 0o100755)
    e = adlar["init.recovery.service.rc"]
    e[2] = (e[2].decode().rstrip("\n") + "\n\n# OTA komutuyla acilista guncelleme ekrani (recovery servisinden once)\non post-fs\n"
            "    exec u:r:recovery:s0 root root -- /system/bin/ota_ekran.sh\n").encode()

    import xml.dom.minidom
    for ad in adlar:
        if ad.startswith("twres/ota/") and ad.endswith(".xml"):
            try:
                xml.dom.minidom.parseString(adlar[ad][2])
            except Exception as h:
                assert "/ortak/" in ad, (ad, h)   # OrangeFox'un kendi dosyasi: kendi ayristiricisi daha gevsek
                print("not: OrangeFox dosyasi kati XML degil:", ad, h)

    yeni = cpio_yaz(l, son)
    r2 = gzip.compress(yeni, 9, mtime=0)
    out = paketle(temel, k, r2, rd, dt)
    open(cikti_yol, "wb").write(out)
    k2, r3, rd2, dt2 = ac(out)
    assert (k2, rd2, dt2) == (k, rd, dt) and gzip.decompress(r3) == yeni
    eski = {x[0]: (x[1][1:5], x[2]) for x in cpio_oku(ham)[0]}
    son_ = {x[0]: (x[1][1:5], x[2]) for x in cpio_oku(yeni)[0]}
    degisen = [a for a in eski if son_[a] != eski[a]]
    print("degisen:", degisen, "| eklenen:", len(son_) - len(eski), "| ramdisk", len(r), "->", len(r2))
    print(cikti_yol, len(out), hashlib.sha256(out).hexdigest())


main(*sys.argv[1:])
