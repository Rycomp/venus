# InfinityOS Alpha 0.3

InfinityOS is an experimental, freestanding x86-64 operating-system project using the Limine boot protocol. It is not yet a general-purpose OS.

## Alpha 0.3 functionality
- 64-bit freestanding kernel entry through Limine.
- Framebuffer discovery and software drawing at the firmware-provided resolution.
- A redesigned desktop/window layout with scalable placement.
- Basic PS/2 keyboard polling for desktop navigation.
- Desktop, file-manager prototype, settings prototype, and built-in command-line prototype.
- Built-in terminal commands: HELP, ABOUT, MEM, CLEAR.
- Keyboard shortcuts: 2 files, 3 settings, 4 terminal, ESC desktop; A changes accent in settings.

## Explicit limitations
The file-manager and settings windows are UI prototypes, not complete services. The terminal is a tiny built-in command interpreter, not a POSIX shell. There is no filesystem, disk driver, USB storage, mouse driver, interrupt-driven input, pre-emptive multitasking, userspace, process isolation, networking, Wi-Fi, sound, GPU acceleration, package manager, or cloud sync. Keyboard support is basic PS/2 polling and depends on compatible emulated hardware. The renderer uses a bitmap font and software framebuffer drawing, without anti-aliasing or hardware acceleration.

## Build and test
GitHub Actions builds the bootable ISO. Open Actions, select Build InfinityOS, and download the InfinityOS-Alpha-0.3-ISO artifact after a successful run. Test in a compatible x86-64 emulator first. The original v86 emulator is 32-bit and is not suitable for this kernel.

Do not install this experimental image over an existing operating system. Writing an image to USB erases the selected drive; only use a spare drive after verifying the image.
