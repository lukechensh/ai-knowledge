#!/bin/sh
# Rebuild the subset fonts after adding new characters. Needs pyftsubset (pip install fonttools brotli).
set -e
B=https://github.com/google/fonts/raw/main/ofl; mkdir -p .fonts
[ -f .fonts/sans.ttf ] || curl -fL -o .fonts/sans.ttf "$B/notosanssc/NotoSansSC%5Bwght%5D.ttf"
[ -f .fonts/inter.ttf ] || curl -fL -o .fonts/inter.ttf "$B/intertight/InterTight%5Bwght%5D.ttf"
node scripts/build.mjs --chars
pyftsubset .fonts/sans.ttf --text-file=assets/fonts/chars.txt --unicodes=U+20-7E --flavor=woff2 --output-file=assets/fonts/sans.woff2 &
pyftsubset .fonts/inter.ttf --unicodes=U+20-7E,U+A0-FF,U+2010-2026,U+2190-2193 --flavor=woff2 --layout-features='*' --output-file=assets/fonts/inter.woff2
wait; node scripts/build.mjs; ls -l assets/fonts/*.woff2
