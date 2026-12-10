#!/bin/bash
# usage: ghdl_check.sh <dir containing shreg8.vhd>  -> prints RESULT line
d="$1"
cp /var/mnt/storage/tmp-lab/llm-rank/tb/tb_shreg8.vhd "$d/tb_shreg8.vhd"
out=$(timeout 120 docker run --rm --network none -v "$d":/w:Z -w /w hdlc/ghdl:llvm sh -c 'ghdl -a --std=08 shreg8.vhd && ghdl -a --std=08 tb_shreg8.vhd && ghdl -e --std=08 tb_shreg8 && ghdl -r --std=08 tb_shreg8 --stop-time=1us' 2>&1)
echo "$out" > "$d/ghdl.log"
if echo "$out" | grep -q "TB_DONE ERRORS=0"; then echo "RESULT PASS"
elif echo "$out" | grep -q "TB_DONE ERRORS="; then echo "RESULT FAIL_SIM $(echo "$out" | grep -c MISMATCH) mismatches"
else echo "RESULT FAIL_BUILD"; fi
