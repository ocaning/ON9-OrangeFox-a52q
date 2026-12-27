#!/system/bin/sh
# Recovery, sistemdeki guncelleyicinin --update_package komutuyla acildiysa "guncelleme yukleniyor" temasini
# devreye alir. Komut yoksa hicbir dosyaya dokunmaz: OrangeFox her zamanki gibi acilir.
# Recovery komutu yalniz misc bolumundeki onyukleyici iletisinden okur (command[32] status[32] recovery[768]).
# Samsung'un framework'u ise komutu /cache/recovery/command dosyasina yazar, iletiye yalniz "boot-recovery" konur;
# bu yuzden komut dosyadaysa once iletiye tasinir. init bunu recovery servisinden once calistirir (on post-fs).
G=/tmp/ota_ekran.log; : > $G
MISC=""
for m in /dev/block/by-name/misc /dev/block/bootdevice/by-name/misc; do
	[ -e $m ] && { MISC=$m; break; }
done
[ -n "$MISC" ] || { echo "misc yok: normal OrangeFox" >> $G; exit 0; }
oku() { dd if=$MISC bs=64 skip=1 count=12 2>/dev/null | tr '\000' '\n'; }

tasi() {
	D=/tmp/ota_cache; mkdir -p $D; B=""
	for c in /dev/block/by-name/cache /dev/block/bootdevice/by-name/cache; do
		[ -e $c ] && mount -t ext4 $c $D 2>> $G && { B=$c; break; }
	done
	[ -n "$B" ] || { echo "cache baglanamadi" >> $G; return; }
	F=$D/recovery/command
	if [ -f $F ]; then
		P=$(grep '^--update_package=' $F | head -n 1); L=$(grep '^--locale=' $F | head -n 1)
		if [ -n "$P" ]; then
			# 768 baytlik alanin tamami yazilir: kisa komuttan sonra eski veri kalmaz
			{ echo recovery; echo "$P"; [ -n "$L" ] && echo "$L"; dd if=/dev/zero bs=768 count=1 2>/dev/null; } | head -c 768 > /tmp/ota_komut
			dd if=/tmp/ota_komut of=$MISC bs=64 seek=1 conv=notrunc 2>> $G; sync
			# yalniz iletiye gectigi okunarak gorulunce silinir: ayni paket ikinci kez kurulmaya calisilmaz
			case "$(oku)" in
			recovery*"$P"*) rm -f $F; echo "komut dosyadan iletiye tasindi: $P" >> $G ;;
			*) echo "HATA: komut iletiye yazilamadi" >> $G ;;
			esac
		else
			echo "komut dosyasinda paket yok" >> $G
		fi
	else
		echo "komut dosyasi yok" >> $G
	fi
	sync; umount $D 2>> $G; rmdir $D 2>/dev/null
}

KOMUT=$(oku)
case "$KOMUT" in
recovery*) ;;
*)	# Tusla girisde ileti bostur; dosyaya yalniz telefon kurtarmaya kendisi gectiyse bakilir
	[ "$(dd if=$MISC bs=32 count=1 2>/dev/null | tr -d '\000')" = boot-recovery ] && { tasi; KOMUT=$(oku); } ;;
esac
case "$KOMUT" in
recovery*--update_package=*) ;;
*)	echo "OTA komutu yok: normal OrangeFox" >> $G; exit 0 ;;
esac
DIL=en
case "$KOMUT" in *--locale=tr*) DIL=tr ;; esac
cp -r /twres/ota/ortak/. /twres/ && cp -r /twres/ota/$DIL/. /twres/
echo "OTA komutu var: guncelleme ekrani ($DIL), cp=$?" >> $G
exit 0
