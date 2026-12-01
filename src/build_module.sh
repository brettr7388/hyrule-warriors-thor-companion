#!/bin/sh
# Freestanding Android (Thor) and Linux x86_64 builds, same flags as Cuphead.
set -e
cd "$(dirname "$0")/module"
OUT=../../out
mkdir -p "$OUT"
FLAGS="-std=c11 -O2 -fPIC -shared -nostdlib -ffreestanding -fno-builtin -fvisibility=hidden -fno-stack-protector -Wall -Wextra -Wno-unused-function -ffunction-sections -fdata-sections -fdebug-prefix-map=$PWD=. -g0 -s"
python3 -m ziglang cc -target aarch64-linux-none $FLAGS -Wl,--gc-sections -Wl,-z,max-page-size=16384 -Wl,--hash-style=both -Wl,-soname,0100AE00096EA000.so -o "$OUT/android-arm64-v8a.so" 0100AE00096EA000.c match.c
python3 -m ziglang cc -target x86_64-linux-none   $FLAGS -Wl,--gc-sections -Wl,--hash-style=both -Wl,-soname,0100AE00096EA000.so -o "$OUT/linux-x86_64.so" 0100AE00096EA000.c match.c
if command -v llvm-strip >/dev/null 2>&1; then
    llvm-strip --strip-all "$OUT/android-arm64-v8a.so" "$OUT/linux-x86_64.so"
elif command -v llvm-strip-18 >/dev/null 2>&1; then
    llvm-strip-18 --strip-all "$OUT/android-arm64-v8a.so" "$OUT/linux-x86_64.so"
fi
ls -l "$OUT/android-arm64-v8a.so" "$OUT/linux-x86_64.so"
