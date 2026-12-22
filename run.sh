#!/bin/sh
# Optional AUDIO=pa / alsa / coreaudio / sdl / none / wav
set -eu
cd "$(dirname "$0")"
pc=pc
case "${AUDIO:-}" in
    "") ;;
    wav) pc=pc,pcspk-audiodev=spk; set -- -audiodev wav,id=spk,path=out/performance.wav "$@" ;;
    *) pc=pc,pcspk-audiodev=spk; set -- -audiodev "$AUDIO,id=spk" "$@" ;;
esac
exec "${QEMU:-qemu-system-x86_64}" -machine "$pc" -accel tcg -smp 1 -m 32 \
    -drive file=out/breakwater.img,format=raw,if=ide -boot c -snapshot -nic none \
    -serial none -no-reboot "$@"
