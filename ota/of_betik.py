#!/usr/bin/env python3
"""OTA ekranli OrangeFox imajinda yalniz /system/bin/ota_ekran.sh'yi yeniler. kullanim: of_betik.py <temel.img> <cikti.img>
Oteki bolumler (cekirdek, dtb, recovery dtbo) acilmadan aynen kopyalanir."""
import gzip, os, sys
B = os.path.dirname(os.path.abspath(__file__)); kod = open(B + '/of_kur.py', encoding='utf-8').read().split('\ndef main(')[0]
O = {'__file__': B + '/of_kur.py', '__name__': 'of_kur'}; exec(compile(kod, 'of_kur.py', 'exec'), O); ac, paketle, oku, yaz = O['ac'], O['paketle'], O['cpio_oku'], O['cpio_yaz']
t = open(sys.argv[1], 'rb').read(); k, r, rd, dt = ac(t); assert paketle(t, k, r, rd, dt) == t, 'temel imaj aynen uretilemedi'
ham = gzip.decompress(r); l, son = oku(ham); assert yaz(l, son) == ham, 'ramdisk aynen uretilemedi'
AD = 'system/bin/ota_ekran.sh'; e = [x for x in l if x[0] == AD]; assert len(e) == 1; eski = {x[0]: bytes(x[2]) for x in l}
e[0][2] = open(B + '/ota_ekran.sh', 'rb').read().replace(b'\r\n', b'\n')
c = paketle(t, k, gzip.compress(yaz(l, son), 9, mtime=0), rd, dt); open(sys.argv[2], 'wb').write(c)
k2, r2, rd2, dt2 = ac(c); l2, _ = oku(gzip.decompress(r2)); fark = [x[0] for x in l2 if bytes(x[2]) != eski[x[0]]]
assert (k2, rd2, dt2) == (k, rd, dt) and len(l2) == len(eski) and fark == [AD], fark
print('degisen dosyalar:', fark, '| boy', len(t), '->', len(c), '| bolume sigar:', len(c) <= 81788928)
A = {x[0]: x for x in l2}
print('araclar:', {a: next((p for p in ('system/bin/', 'sbin/') if p + a in A), 'YOK') for a in 'sh dd tr cp grep head mount umount rm rmdir mkdir sync'.split()})
