# Minimal OpenOrbis build for a read-only USB inventory prototype.
# Requires OO_PS4_TOOLCHAIN and a compatible LLVM/Clang installation.

PROJECT := pes_offline_import_enabler
OUTDIR := build
OBJ := $(OUTDIR)/main.o
ELF := $(OUTDIR)/$(PROJECT).elf
TOOLCHAIN := $(OO_PS4_TOOLCHAIN)

ifeq ($(strip $(TOOLCHAIN)),)
$(error OO_PS4_TOOLCHAIN must point to an installed OpenOrbis toolchain)
endif

CC := clang
LD := ld.lld
CFLAGS := --target=x86_64-pc-freebsd12-elf -fPIC -funwind-tables -c \
          -isysroot $(TOOLCHAIN) -isystem $(TOOLCHAIN)/include
LDFLAGS := -m elf_x86_64 -pie --script $(TOOLCHAIN)/link.x --eh-frame-hdr \
           -L$(TOOLCHAIN)/lib -lc -lkernel $(TOOLCHAIN)/lib/crt1.o

.PHONY: all clean check-toolchain
all: eboot.bin

check-toolchain:
	@test -f "$(TOOLCHAIN)/link.x"
	@test -f "$(TOOLCHAIN)/lib/crt1.o"
	@test -x "$(TOOLCHAIN)/bin/linux/create-fself"

$(OUTDIR):
	mkdir -p $(OUTDIR)

$(OBJ): src/main.c | $(OUTDIR)
	$(CC) $(CFLAGS) -o $@ $<

$(ELF): $(OBJ) | check-toolchain
	$(LD) $(LDFLAGS) $(OBJ) -o $@

eboot.bin: $(ELF)
	$(TOOLCHAIN)/bin/linux/create-fself -in=$(ELF) -out=$(OUTDIR)/$(PROJECT).oelf --eboot "$@" --paid 0x3800000000000011

clean:
	rm -rf $(OUTDIR) eboot.bin
