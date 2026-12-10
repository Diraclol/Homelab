#!/bin/bash
# usage: ghdl_check2.sh <dir> <unit: counter4|det1011>
d="$1"; u="$2"
cp /var/mnt/storage/tmp-lab/llm-rank/tb2/tb_$u.vhd "$d/"
out=$(timeout 120 docker run --rm --network none -v "$d":/w:Z -w /w hdlc/ghdl:llvm sh -c "ghdl -a --std=08 $u.vhd && ghdl -a --std=08 tb_$u.vhd && ghdl -e --std=08 tb_$u && ghdl -r --std=08 tb_$u --stop-time=2us" 2>&1)
echo "$out" > "$d/ghdl_$u.log"
if echo "$out" | grep -q "TB_DONE ERRORS=0"; then echo "RESULT PASS"
elif echo "$out" | grep -q "TB_DONE ERRORS="; then echo "RESULT FAIL_SIM $(echo "$out" | grep -c MISMATCH) mismatches"
else echo "RESULT FAIL_BUILD"; fi
