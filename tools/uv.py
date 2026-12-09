#!/usr/bin/env python3
"""Minimal Intel voltage-offset tool for the i5-8300H (Coffee Lake), via MSR 0x150 (OC mailbox).

Run with sudo. Nothing persists: a reboot always restores stock voltages.
  sudo python3 uv.py read            show offsets of all planes + the BIOS overclocking-lock bit
  sudo python3 uv.py set -50         set CPU core AND cache to -50 mV (they must match), then read back
  sudo python3 uv.py reset           set core and cache back to 0 mV
Limits: refuses anything below -125 mV or above 0 (no overvolting).
"""
import os, struct, sys

PLANES = {0: 'core', 1: 'gpu (iGPU)', 2: 'cache', 3: 'uncore', 4: 'analog I/O'}
MSR_OC_MAILBOX, MSR_FLEX_RATIO = 0x150, 0x194
CPUS = sorted(int(d[3:]) for d in os.listdir('/sys/devices/system/cpu') if d.startswith('cpu') and d[3:].isdigit())


def rd(reg, cpu=0):
    with open(f'/dev/cpu/{cpu}/msr', 'rb') as f:
        f.seek(reg); return struct.unpack('<Q', f.read(8))[0]


def wr(reg, val, cpu=0):
    with open(f'/dev/cpu/{cpu}/msr', 'wb') as f:
        f.seek(reg); f.write(struct.pack('<Q', val))


def read_plane(plane):
    wr(MSR_OC_MAILBOX, 0x8000001000000000 | (plane << 40))
    v = rd(MSR_OC_MAILBOX)
    off = (v & 0xFFE00000) >> 21
    if off > 0x400:
        off -= 0x800
    return round(off / 1.024, 1), v


def write_plane(plane, mv):
    off = round(mv * 1.024)
    enc = 0xFFE00000 & ((off & 0xFFF) << 21)
    for cpu in CPUS:  # same value on every logical CPU (package-wide, but harmless)
        wr(MSR_OC_MAILBOX, 0x8000001100000000 | (plane << 40) | enc, cpu)


def show():
    flex = rd(MSR_FLEX_RATIO)
    print(f'BIOS overclocking lock (MSR 0x194 bit 20): {"LOCKED" if flex >> 20 & 1 else "not set"}')
    for p, name in PLANES.items():
        mv, raw = read_plane(p)
        print(f'  plane {p} {name:11}: {mv:+7.1f} mV   (raw {raw:#018x})')


if os.geteuid() != 0:
    sys.exit('run with sudo')
cmd = sys.argv[1] if len(sys.argv) > 1 else 'read'
if cmd == 'read':
    show()
elif cmd in ('set', 'reset'):
    mv = 0.0 if cmd == 'reset' else float(sys.argv[2])
    if not -125 <= mv <= 0:
        sys.exit('refusing: offset must be between -125 and 0 mV')
    for p in (0, 2):  # core and cache share a voltage on Skylake/Coffee Lake: set both equal
        write_plane(p, mv)
    got = [read_plane(p)[0] for p in (0, 2)]
    ok = all(abs(g - mv) <= 1.5 for g in got)
    print(f'requested {mv:+.0f} mV -> read back core {got[0]:+.1f} / cache {got[1]:+.1f} mV: '
          + ('APPLIED' if ok else 'NOT APPLIED (BIOS lock: the CPU ignores voltage writes)'))
    show()
else:
    sys.exit(__doc__)
