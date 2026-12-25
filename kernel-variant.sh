#!/bin/bash
# Make another kernel for an image built by build.sh, without rebuilding the image.
#   ./kernel-variant.sh [--mem-gb 3|7] [--res WIDTHxHEIGHT] [--always-connected]
#     --mem-gb 3          for a Pi 5 with 4 GB
#     --res 1920x1080     keep the picture the Pi's firmware starts with, at this size (no mode changes by macOS)
#     --always-connected  report a display even when no monitor is plugged in (needs --res)
# The result is kernel_variant.img. README.md says how to put it on the card.
set -euo pipefail
P=$(cd "$(dirname "$0")" && pwd)
exec podman run --rm --security-opt label=disable -v "$P":/p -e PYTHONDONTWRITEBYTECODE=1 -e MALUM_LZFSE_SO=/lib64/liblzfse.so.1 malum-build python3 -u /p/scripts/kernel_variant.py "$@"
