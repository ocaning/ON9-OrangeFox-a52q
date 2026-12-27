#!/system/bin/sh
#
# OrangeFox a52q: after Format Data, OrangeFox uses /data/fox_preboot as temporary internal storage,
# only for copying and installing a ROM, until the ROM boots for the first time (see
# Setup_Preboot_Storage in partition.cpp). After that boot the ROM has its own internal storage, so
# the temporary folder is no longer used and is deleted here to free the space.
# Started in the background by postrecoveryboot.sh.
#

SRC=/data/fox_preboot
LOG=/tmp/recovery.log

[ -d "$SRC" ] || exit 0

# Before the ROM's first boot the folder is still the storage in use: keep it.
if [ ! -e /data/unencrypted ] && [ ! -e /data/misc/vold/user_keys ] && \
   [ ! -e /data/system/packages.xml ] && [ ! -e /data/system/users ]; then
	exit 0
fi

rm -rf "$SRC" && echo "I:fox_preboot: ROM has booted, removed temporary storage $SRC" >> $LOG
exit 0
