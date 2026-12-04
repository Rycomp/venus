# InfinityOS Alpha 0.2

This branch begins the move from the 16-bit boot-sector demo to a freestanding 64-bit kernel.

## Current milestone
- Limine boot protocol entry.
- 32-bit RGB framebuffer detection.
- Draws a first graphical desktop directly from the kernel.
- GitHub Actions builds a bootable ISO artifact.

## Build
The hosted build runs from **Actions → Build InfinityOS → Run workflow**. When complete, download the **InfinityOS-Alpha-0.2-ISO** artifact.

For a local Linux build, install GCC, GNU binutils, Make, xorriso and Git, then run:

```sh
make -C kernel CC=gcc LD=ld
```

The ISO packaging steps are in `.github/workflows/build-infinityos.yml`.

## Important
This is an early graphical kernel milestone, not a finished general-purpose operating system. It currently has no filesystem driver, USB mass-storage driver, Wi-Fi/network stack, sound, multitasking, application framework, or cloud sync. The screen is drawn by the kernel and currently does not yet have a functioning mouse or window manager.

Do not install it over an existing operating system. Test in an emulator first. Writing an image to a USB drive erases that drive; only use a spare drive and verify its contents before writing.
