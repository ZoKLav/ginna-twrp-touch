# Ginna Touch TWRP

Touch-enabled TWRP for the **Motorola Moto E (2020), codename `ginna`**. The tested image combines the ARM64 Motorola SDM632 kernel with the recovery ramdisk and device-tree overlays from TeamWin's `twrp-3.5.0_10-0-ginna.img`. The Chipone TDDI driver is built into the kernel.

ZoKLav tested a temporary fastboot boot on one Ginna handset and confirmed that touch worked. The tested controller reported hardware ID `0x991110`, which the driver identifies as **ICNL9911C**. Other handset variants and permanent installation have yet to be tested in this project.

## Why this was a pain in the ass

The first recovery I downloaded wouldn't boot. TWRP 3.5.0 did boot, but the touchscreen was dead. I worked around that long enough to get crDroid running, only to find that touch was dead there too. At that point I had two different environments that could put a picture on the same screen and still couldn't register a tap.

The part I hadn't counted on was a third touchscreen variant. The Ginna builds I'd tried didn't handle the controller in my handset. It had a Tianma panel with a Chipone **ICNL9911C**, and the recovery log showed the driver rejecting hardware ID `0x991110`. The ID mattered because the similar-looking ICNL9911S is a different chip. Motorola's driver source mapped `0x991110` to the C and `0x990110` to the S. I found a Ginna kernel branch with the C support and checked that its embedded firmware matched the files extracted from the stock ROM.

Getting an image out of that source was its own headache. WSL had to build an Android 10 recovery on a much newer Ubuntu install, and the old compiler, assembler lookup, Python launcher, and missing headers each stopped the build at a different point. The first image that finally compiled transferred over fastboot, then dropped the connection and sent the phone back to Android. The older TWRP still booted over the same USB setup. That gave me a working base to test the Chipone kernel on its own.

The working image came from keeping the old TWRP ramdisk and device-tree overlays and swapping in the newly built kernel. That repack booted, and touch finally worked. If you're debugging another Ginna with a working display and dead touch, the hardware ID in the kernel log is where I'd start.

## Source

| Component | Source |
| --- | --- |
| Kernel, touchscreen driver and Ginna defconfig | [ixmoe/android_kernel_motorola_sdm632@5c0333c](https://github.com/ixmoe/android_kernel_motorola_sdm632/tree/5c0333cbede0eb44917a57e75fcb6af593df05a8) |
| Chipone driver | [`drivers/input/touchscreen/chipone_tddi_mmi`](https://github.com/ixmoe/android_kernel_motorola_sdm632/tree/5c0333cbede0eb44917a57e75fcb6af593df05a8/drivers/input/touchscreen/chipone_tddi_mmi) |
| Ginna recovery device tree | [TeamWin/android_device_motorola_ginna@40c2e3a](https://github.com/TeamWin/android_device_motorola_ginna/tree/40c2e3a857dae285ac6e7d092de91658cd62e0aa) |
| Omni/TWRP Android 10 manifest | [platform_manifest_twrp_omni@397cc0d](https://github.com/minimal-manifest-twrp/platform_manifest_twrp_omni/tree/397cc0dae7fb7680baaac44f8cce590bc1176f70) |
| Omni build rules | [TeamWin/android_vendor_omni@bf11451](https://github.com/TeamWin/android_vendor_omni/tree/bf1145197f508f2b00c72255f5c072a3ff5ce7dd) plus [`omni-host-compiler.patch`](omni-host-compiler.patch) |
| Working base image | [TeamWin downloads for Ginna](https://dl.twrp.me/ginna/) |

The repository names and branches are the ones used in the WSL build. The commit IDs above come from checked upstream copies. The full revision-pinned manifest for the actual build must come from the WSL checkout that produced `recovery.img`.

The Chipone driver was already enabled in `arch/arm64/configs/ginna_defconfig`. The kernel checkout's driver matched the project handoff byte for byte. The local Omni patch uses Ubuntu's GCC and binutils for host tools. The Android toolchain still cross-compiles the phone kernel.

## Credits

ZoKLav tested the image and prepared the Ginna touch project. TeamWin provides TWRP and the Ginna device tree. ixmoe and the upstream kernel contributors provide the Ginna kernel tree. Motorola Mobility and Chipone provide the touchscreen driver and firmware lineage.
