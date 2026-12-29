#!/usr/bin/env bash
set -eu

model="$(realpath "$1")"

while read -r name mos res mim glob local_sw; do
    sed \
        -e "s|{model}|${model}|g" \
        -e "s|{mos}|${mos}|g" \
        -e "s|{res}|${res}|g" \
        -e "s|{mim}|${mim}|g" \
        -e "s|{glob}|${glob}|g" \
        -e "s|{local}|${local_sw}|g" \
        models.cir.in > "${name}.cir"
done <<'EOF'
nom         statistical statistical typical 0 0
process     statistical statistical typical 1 0
mismatch    statistical statistical typical 0 1
statistical statistical statistical typical 1 1
tt          typical     typical     typical 0 0
ff          ff          typical     typical 0 0
ss          ss          typical     typical 0 0
fs          fs          typical     typical 0 0
sf          sf          typical     typical 0 0
rmin        typical     ff          typical 0 0
rmax        typical     ss          typical 0 0
cmin        typical     typical     ff      0 0
cmax        typical     typical     ss      0 0
EOF