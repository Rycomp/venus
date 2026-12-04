# InfinityOS — bootable hobby OS prototype

InfinityOS is a small x86 BIOS-bootable operating-system experiment with a Python build/launch script and a QEMU virtual-machine configuration.

## What this first prototype does

- `build.py` generates a 1.44 MiB bootable floppy image from scratch.
- The image boots into a tiny 16-bit real-mode terminal using BIOS video and keyboard services.
- It creates a separate 256 MiB virtual data-disk file for future filesystem work.
- If QEMU is installed, the script launches the VM automatically.
- It does not modify Windows boot settings, partitions, or files outside its own `build/` folder.

## Requirements

- Windows 10/11 (or another OS with a compatible QEMU executable)
- Python 3.10+
- QEMU system emulator (`qemu-system-i386`)

Download QEMU from https://www.qemu.org/download/#windows. QEMU is the VM engine; InfinityOS supplies the guest boot image.

## Build and run

1. Extract this folder.
2. Install QEMU for Windows.
3. Right-click `build.py` and choose **Run with Python**, or run `py build.py` in PowerShell.
4. Generated images appear in `build/` and the VM opens in a separate window.

## Important storage note

The 256 MiB `infinity-drive.img` is a finite virtual disk placeholder. The current boot prototype does not yet contain a filesystem driver, network stack, cloud client, authentication, or remote storage. It is not infinite storage and does not upload files anywhere. Those are later milestones requiring real storage servers, network code, encryption, quotas, and recovery systems.

## Safety

This prototype runs as a normal user process inside QEMU. It does not install a bootloader on your PC, repartition a drive, replace Windows, or require administrator privileges.

## Roadmap

1. Add a filesystem and persistent file operations to the guest OS.
2. Add a protected virtual-disk format and disk tools.
3. Add a network driver and authenticated encrypted cloud-storage client.
4. Add a graphical desktop and applications.
5. Add snapshots, sync, quotas, and multi-device access.

This is an experimental hobby OS, not a production operating system.
