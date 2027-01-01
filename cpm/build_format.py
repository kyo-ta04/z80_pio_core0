#!/usr/bin/env python3
"""Assemble FORMAT.ASM (8080 subset) into FORMAT.COM.

Usage: python3 build_format.py [source] [output]
Defaults: FORMAT.ASM -> FORMAT.COM next to this script.
"""
import re
import struct
import sys
from pathlib import Path

REG = {'B': 0, 'C': 1, 'D': 2, 'E': 3, 'H': 4, 'L': 5, 'M': 6, 'A': 7}
RP = {'B': 0, 'D': 1, 'H': 2, 'SP': 3}
PUSH_RP = {'B': 0, 'D': 1, 'H': 2, 'PSW': 3}
JUMP = {'JMP': 0xC3, 'JNZ': 0xC2, 'JZ': 0xCA, 'JNC': 0xD2, 'JC': 0xDA,
        'CALL': 0xCD}
ALU_IMM = {'ADI': 0xC6, 'SUI': 0xD6, 'ANI': 0xE6, 'CPI': 0xFE}
FIXED = {'RET': 0xC9, 'RNZ': 0xC0, 'RZ': 0xC8, 'PCHL': 0xE9, 'XCHG': 0xEB}


def value(expr, sym, passno):
    expr = expr.strip()
    if len(expr) >= 3 and expr[0] == "'" and expr[-1] == "'":
        return ord(expr[1])
    expr = re.sub(r'\b([0-9][0-9A-F]*)H\b',
                  lambda m: str(int(m.group(1), 16)), expr)
    expr = re.sub(r'\b[A-Z][A-Z0-9]*\b',
                  lambda m: str(sym[m.group(0)]) if m.group(0) in sym
                  else ('0' if passno == 1 else (_ for _ in ()).throw(
                      KeyError(m.group(0)))), expr)
    if not re.fullmatch(r'[0-9+\- ]+', expr):
        raise ValueError(expr)
    return sum(int(x) for x in re.findall(r'[+-]?\d+', expr.replace(' ', '')))


def encode(op, arg, sym, passno):
    v = lambda e: value(e, sym, passno)
    b = lambda x: bytes([x & 0xFF])
    w = lambda x: struct.pack('<H', x & 0xFFFF)
    args = [a.strip() for a in arg.split(',')] if arg else []
    if op in FIXED:
        return b(FIXED[op])
    if op in JUMP:
        return b(JUMP[op]) + w(v(args[0]))
    if op in ALU_IMM:
        return b(ALU_IMM[op]) + b(v(args[0]))
    if op == 'MOV':
        return b(0x40 + 8 * REG[args[0]] + REG[args[1]])
    if op == 'MVI':
        return b(0x06 + 8 * REG[args[0]]) + b(v(args[1]))
    if op == 'LXI':
        return b(0x01 + 16 * RP[args[0]]) + w(v(args[1]))
    if op == 'INX':
        return b(0x03 + 16 * RP[args[0]])
    if op == 'DCX':
        return b(0x0B + 16 * RP[args[0]])
    if op == 'DAD':
        return b(0x09 + 16 * RP[args[0]])
    if op == 'INR':
        return b(0x04 + 8 * REG[args[0]])
    if op == 'DCR':
        return b(0x05 + 8 * REG[args[0]])
    if op == 'PUSH':
        return b(0xC5 + 16 * PUSH_RP[args[0]])
    if op == 'POP':
        return b(0xC1 + 16 * PUSH_RP[args[0]])
    if op == 'LDA':
        return b(0x3A) + w(v(args[0]))
    if op == 'STA':
        return b(0x32) + w(v(args[0]))
    if op == 'LHLD':
        return b(0x2A) + w(v(args[0]))
    if op == 'SHLD':
        return b(0x22) + w(v(args[0]))
    if op == 'LDAX':
        return b(0x0A + 16 * RP[args[0]])
    if op == 'ORA':
        return b(0xB0 + REG[args[0]])
    if op == 'XRA':
        return b(0xA8 + REG[args[0]])
    if op == 'CMP':
        return b(0xB8 + REG[args[0]])
    if op == 'DB':
        out = bytearray()
        for item in re.findall(r"'[^']*'|[^,]+", arg):
            item = item.strip()
            if item.startswith("'"):
                out += item[1:-1].encode('ascii')
            else:
                out += b(v(item))
        return bytes(out)
    if op == 'DW':
        return b''.join(w(v(a)) for a in args)
    if op == 'DS':
        return bytes(v(args[0]))
    raise ValueError(f'{op} {arg}')


def assemble(text):
    sym = {}
    out = bytearray()
    for passno in (1, 2):
        pc = 0
        out = bytearray()
        for raw in text.replace('\x1a', '').splitlines():
            line = raw.split(';')[0].rstrip()
            if not line.strip():
                continue
            label = None
            if not line[0].isspace():
                m = re.match(r'^([A-Z][A-Z0-9]*):?\s+(.*)$', line)
                if not m:
                    raise ValueError(line)
                label, line = m.group(1), m.group(2)
            parts = line.strip().split(None, 1)
            op = parts[0]
            arg = parts[1] if len(parts) > 1 else ''
            if op == 'EQU':
                sym[label] = value(arg, sym, passno) if arg.strip() != '$' else pc
                continue
            if label:
                sym[label] = pc
            if op == 'ORG':
                pc = value(arg, sym, passno)
                continue
            if op == 'END':
                continue
            data = encode(op, arg, sym, passno)
            if passno == 2:
                out += data
            pc += len(data)
    return bytes(out), sym


def main():
    here = Path(__file__).parent
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else here / 'FORMAT.ASM'
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else here / 'FORMAT.COM'
    binary, sym = assemble(src.read_text(encoding='ascii'))
    dst.write_bytes(binary)
    print(f'{dst.name}: {len(binary)} bytes, '
          f'STKTOP={sym.get("STKTOP", 0):04X}')


if __name__ == '__main__':
    main()
