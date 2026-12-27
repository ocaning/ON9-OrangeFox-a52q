# OrangeFox R12.0 for the Galaxy A52 4G (a52q)

This is the source for an unofficial OrangeFox R12.0 recovery for the Samsung Galaxy A52 4G (SM-A525F). The branch `on9` is [RisenID's device tree](https://github.com/RisenID/orangefox_device_samsung_a52q), updated for R12.0, plus patches for OrangeFox and an update screen for ROMs that install updates from Android.

RisenID made the R11.1 builds for this phone. This R12.0 build is separate and uses the OrangeFox source from 18 November 2026, so please don't send bug reports about it to RisenID or the OrangeFox team.

You use it at your own risk. There is no warranty.

## Download

The image is on the [releases page](https://github.com/ocaning/ON9-OrangeFox-a52q/releases). To install it from OrangeFox or TWRP, choose Install, then Image, pick the `.img` file and write it to Recovery.

## Changes

- After Format Data, `/sdcard` and MTP show a temporary folder, so you can copy a ROM zip to the phone and install it right away. The folder is deleted the first time you open OrangeFox after the ROM has booted. Don't keep other files in it.
- Format Data no longer stops with "In use by the system" when the data partition could not be decrypted.
- The recovery no longer creates an empty `locksettings.db`, which made Android crash while starting.
- `/misc` uses the by-name link, so the phone doesn't return to recovery after `adb reboot`.
- When Android starts recovery to install an update, a progress screen in English or Turkish appears and the update installs by itself. OrangeFox opens as usual at any other time.
- busybox is included.

## How each change works

### Temporary storage after Format Data

The code is in `patches/bootable_recovery.patch`, which changes `partition.cpp` and `partitions.hpp`. The new function `TWPartition::Setup_Preboot_Storage()` makes `/data/fox_preboot` the internal storage and binds it to `/sdcard`. It runs only while the ROM has not booted yet. `Fox_Data_Awaits_First_Boot()` checks this by looking for `/data/unencrypted`, `/data/misc/vold/user_keys`, `/data/system/packages.xml` and `/data/system/users`. It also moves any files in `/data/media/0` to the temporary folder and removes the empty folder, because Android can't encrypt that folder on the first boot if it has files in it. `recovery/root/system/bin/fox_preboot.sh`, started by `postrecoveryboot.sh`, deletes the temporary folder after the ROM has booted.

### "In use by the system" during Format Data

This is in the same patch, in `TWPartition::Wipe_Encryption()`. OrangeFox removed the `userdata` device mapping only if decryption had succeeded. It now removes the mapping whenever one exists.

### Empty `locksettings.db`

The code is in `patches/system_vold.patch`, which changes `KeystoreInfo::getHandle()`. `sqlite3_open()` creates a missing file. The function now returns early if the file is missing and opens it with `sqlite3_open_v2()` without the create flag.

### Boot message in `/misc`

One line in `recovery/root/system/etc/recovery.fstab` changes from `/dev/block/bootdevice/by-name/misc` to `/dev/block/by-name/misc`.

### Update screen

`ota/of_kur.py` adds the theme, the pictures and `ota_ekran.sh` to the ramdisk, plus an `on post-fs` line in `init.recovery.service.rc` that runs the script before recovery starts. Android leaves the install command in `/cache/recovery/command`, but recovery reads it from `/misc`. `ota/ota_ekran.sh` copies `--update_package` and `--locale` to `/misc`, reads them back, and then deletes the file. If there is an update command, it also puts the update theme in place of the normal one. Without a command it changes nothing.

### busybox

`vendorsetup.sh` sets `FOX_USE_BUSYBOX_BINARY`.

### All changes as code

This shows every change made to RisenID's tree:

```
git diff f70e1fb on9
```

## Source

| Part | Source |
|---|---|
| Device tree | [RisenID/orangefox_device_samsung_a52q](https://github.com/RisenID/orangefox_device_samsung_a52q), branch `fox_12.1`, commit `d40c612` |
| Recovery | [OrangeFox](https://gitlab.com/OrangeFox/bootable/Recovery), branch `fox_12.1`, commit `8cd9df2b4`, with `patches/bootable_recovery.patch` |
| vold and the rest of the build tree | [OrangeFox/sync](https://gitlab.com/OrangeFox/sync) for branch 12.1, commit `73d4d94`, with `patches/system_vold.patch` |
| Ready-made tools (busybox, nano, sed, tar, xz, magiskboot) | [OrangeFox's list of sources](https://gitlab.com/OrangeFox/vendor/recovery/-/blob/fox_12.1/Files/fox_vendor_prebuilts_repos.txt) |
| Kernel | [RisenID/kernel_samsung_ascendia_sm7125](https://github.com/RisenID/kernel_samsung_ascendia_sm7125), branch `ofox`, commit `b01a4ee` (see below) |

R12.0_4 uses the kernel, dtb and dtbo from RisenID's R11.1_3 build, unchanged. They are identical to the files RisenID committed to the device tree on 25 December 2022 (`c602717`). RisenID replaced the kernel and dtbo for R11.1_4, so the files in `prebuilt/` differ from those in the R12.0_4 image.

RisenID's note on that commit says the kernel was updated with the Android 13 source, but it doesn't name the kernel commit. `b01a4ee` is the first commit on the `ofox` branch that has both Samsung's Android 13 source (A525FXXU4CVJB) and EROFS, which this kernel includes.

## Build

Get the OrangeFox 12.1 source:

```
git clone https://gitlab.com/OrangeFox/sync.git
cd sync
./orangefox_sync.sh --branch 12.1 --path ~/fox_12.1
```

Clone this repository to `~/fox_12.1/device/samsung/a52q`, then apply the patches and build:

```
cd ~/fox_12.1
git -C bootable/recovery apply "$PWD/device/samsung/a52q/patches/bootable_recovery.patch"
git -C system/vold apply "$PWD/device/samsung/a52q/patches/system_vold.patch"

export LC_ALL=C ALLOW_MISSING_DEPENDENCIES=true FOX_BUILD_DEVICE=a52q
source build/envsetup.sh
lunch twrp_a52q-eng
make adbd recoveryimage
```

The image ends up in `out/target/product/a52q`.

The update screen is added to the finished image. This needs Python 3 and changes only the ramdisk:

```
python3 ota/of_kur.py OrangeFox-R12.0_4_A14-Unofficial-a52q.img output.img
```

`ota/of_betik.py` replaces only `ota_ekran.sh` in an image that already has the update screen. `ota/varlik_uret.py` draws the pictures in `ota/varlik` and needs Pillow. The comments in `ota/` are in Turkish.

## Credits

- [RisenID](https://github.com/RisenID), for the device tree, the R11.1 builds and the recovery kernel. The people who worked on the tree before are in the history of that repository
- The [OrangeFox](https://gitlab.com/OrangeFox) team and [TeamWin](https://github.com/TeamWin), for the recovery
- Samsung, for the A52 kernel source

Claude AI was used to write parts of the code and this README.

## License

OrangeFox and TWRP are licensed under the GNU General Public License, version 3 or later. The same license covers `vendorsetup.sh`, `patches/`, `ota/` and `recovery/root/system/bin/fox_preboot.sh`. The text is in [LICENSE](LICENSE).

Most other files in the device tree are under the Apache License 2.0. The text is in [LICENSES/Apache-2.0.txt](LICENSES/Apache-2.0.txt). Files with their own license notice keep it.

The kernel is licensed under the GNU General Public License, version 2 only. The text is in [LICENSES/GPL-2.0.txt](LICENSES/GPL-2.0.txt). The libraries in `recovery/root/vendor` belong to Samsung and Qualcomm.
