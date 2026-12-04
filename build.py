from __future__ import annotations

import os
import shutil
import struct
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"
BOOT_IMAGE = BUILD / "infinityos.img"
DATA_IMAGE = BUILD / "infinity-drive.img"
FLOPPY_SIZE = 1474560
DATA_DISK_SIZE = 256 * 1024 * 1024


def make_boot_sector() -> bytes:
    """Create a tiny BIOS-bootable 16-bit InfinityOS terminal boot sector."""
    code = bytearray()
    labels: dict[str, int] = {}
    fixups: list[tuple[int, str]] = []

    def emit(*values: int) -> None:
        code.extend(v & 0xFF for v in values)

    def word(value: int) -> None:
        code.extend(struct.pack("<H", value & 0xFFFF))

    def label(name: str) -> None:
        labels[name] = len(code)

    def rel8(opcode: tuple[int, ...], target: str) -> None:
        emit(*opcode)
        fixups.append((len(code), target))
        emit(0)

    emit(0xFA)                    # cli
    emit(0x31, 0xC0)              # xor ax, ax
    emit(0x8E, 0xD8)              # mov ds, ax
    emit(0x8E, 0xC0)              # mov es, ax
    emit(0xFB)                    # sti

    emit(0xBE); word(0)           # mov si, banner
    emit(0xE8); fixups.append((len(code), "print_string")); word(0)

    label("shell")
    emit(0xBE); word(0)           # mov si, prompt
    emit(0xE8); fixups.append((len(code), "print_string")); word(0)

    label("read_key")
    emit(0x30, 0xE4)              # xor ah, ah
    emit(0xCD, 0x16)              # int 16h
    rel8((0x3C, 0x0D, 0x74), "new_line")
    rel8((0x3C, 0x08, 0x74), "backspace")
    emit(0xB4, 0x0E, 0xCD, 0x10)
    rel8((0xEB,), "read_key")

    label("backspace")
    emit(0xB4, 0x0E, 0xB0, 0x08, 0xCD, 0x10)
    emit(0xB0, 0x20, 0xCD, 0x10, 0xB0, 0x08, 0xCD, 0x10)
    rel8((0xEB,), "read_key")

    label("new_line")
    emit(0xB4, 0x0E, 0xB0, 0x0D, 0xCD, 0x10)
    emit(0xB0, 0x0A, 0xCD, 0x10)
    rel8((0xEB,), "shell")

    label("print_string")
    label("print_next")
    emit(0xAC)                    # lodsb
    emit(0x84, 0xC0)              # test al, al
    rel8((0x74,), "print_done")
    emit(0xB4, 0x0E, 0xCD, 0x10)
    rel8((0xEB,), "print_next")
    label("print_done")
    emit(0xC3)                    # ret

    banner = (
        b"INFINITYOS ALPHA 0.1\r\n"
        b"A tiny operating system, booted in your own VM.\r\n"
        b"Type anything to test the keyboard. ENTER starts a new line.\r\n"
        b"This is a bootable prototype; cloud storage is not connected yet.\r\n\r\n\0"
    )
    prompt = b"infinity> \0"
    banner_offset = len(code)
    code.extend(banner)
    prompt_offset = len(code)
    code.extend(prompt)

    first_mov = code.find(b"\xBE\x00\x00")
    if first_mov < 0:
        raise RuntimeError("Could not locate banner pointer")
    code[first_mov + 1:first_mov + 3] = struct.pack("<H", 0x7C00 + banner_offset)
    second_mov = code.find(b"\xBE\x00\x00", first_mov + 3)
    if second_mov < 0:
        raise RuntimeError("Could not locate prompt pointer")
    code[second_mov + 1:second_mov + 3] = struct.pack("<H", 0x7C00 + prompt_offset)

    for pos, target in fixups:
        target_pos = labels[target]
        if pos > 0 and code[pos - 1] == 0xE8:
            code[pos:pos + 2] = struct.pack("<h", target_pos - (pos + 2))
        else:
            delta = target_pos - (pos + 1)
            if not -128 <= delta <= 127:
                raise RuntimeError(f"Short branch out of range: {target}")
            code[pos] = delta & 0xFF

    if len(code) > 510:
        raise RuntimeError(f"Boot sector too large: {len(code)} bytes")
    return bytes(code).ljust(510, b"\0") + b"\x55\xAA"


def make_images() -> None:
    BUILD.mkdir(parents=True, exist_ok=True)
    with BOOT_IMAGE.open("wb") as f:
        f.write(make_boot_sector())
        f.truncate(FLOPPY_SIZE)
    with DATA_IMAGE.open("wb") as f:
        f.truncate(DATA_DISK_SIZE)
    print(f"Created boot disk: {BOOT_IMAGE}")
    print(f"Created 256 MiB starter data disk: {DATA_IMAGE}")


def find_qemu() -> str | None:
    for name in ("qemu-system-i386.exe", "qemu-system-x86_64.exe",
                 "qemu-system-i386", "qemu-system-x86_64"):
        found = shutil.which(name)
        if found:
            return found
    roots = (
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "qemu" / "qemu-system-i386.exe",
        Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "qemu" / "qemu-system-i386.exe",
        Path(r"C:\qemu\qemu-system-i386.exe"),
    )
    return next((str(p) for p in roots if p.is_file()), None)


def launch_vm() -> int:
    qemu = find_qemu()
    if not qemu:
        print("\nThe OS image was built, but QEMU is not installed.")
        print("Install QEMU for Windows, then run build.py again:")
        print("https://www.qemu.org/download/#windows")
        return 2
    command = [
        qemu, "-name", "InfinityOS", "-m", "128M",
        "-drive", f"file={BOOT_IMAGE},format=raw,if=floppy",
        "-drive", f"file={DATA_IMAGE},format=raw,if=ide",
        "-boot", "a", "-rtc", "base=localtime", "-no-reboot",
    ]
    print("\nStarting InfinityOS. Close the VM window to shut it down.")
    return subprocess.call(command, cwd=str(ROOT))


def main() -> int:
    print("=" * 54)
    print("              INFINITYOS BUILD SYSTEM")
    print("=" * 54)
    try:
        make_images()
    except Exception as exc:
        print(f"Build failed: {exc}")
        return 1
    return launch_vm()


if __name__ == "__main__":
    raise SystemExit(main())
