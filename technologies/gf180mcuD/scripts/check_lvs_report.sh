#!/bin/sh
# Intermediate subcircuits can match even when the final comparison fails.
if grep -Fq 'Final result: Circuits match uniquely.' "$1" &&
   ! grep -Eq 'Property errors were found|port errors|failed pin matching|Final result: Netlists do not match' "$1"; then
    echo "LVS OK"
else
    echo "LVS FAIL: see $1" >&2
    exit 1
fi
