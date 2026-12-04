CC ?= gcc
LD ?= ld
CFLAGS := -std=gnu11 -O2 -Wall -Wextra -ffreestanding -fno-stack-protector -fno-pic -fno-pie -m64 -mno-red-zone -mcmodel=kernel
LDFLAGS := -nostdlib -static -z max-page-size=0x1000 -T linker.ld
.PHONY: all clean
all: build/kernel.elf
build/kernel.o: src/main.c
	mkdir -p build
	$(CC) $(CFLAGS) -c $< -o $@
build/kernel.elf: build/kernel.o linker.ld
	$(LD) $(LDFLAGS) build/kernel.o -o $@
clean:
	rm -rf build
