#!/usr/bin/env python3
"""Assemble cbios.asm and optionally patch it into the drive A image.

This is a small two-pass assembler covering only the instruction
subset used by cbios.asm. It exists so the CBIOS can be rebuilt
without a Z80 assembler installation. The output for the original
cbios.asm is byte-identical to the shipped cbios.bin.

Usage:
    python3 build_cbios.py            # cbios.asm -> cbios.bin
    python3 build_cbios.py --patch    # also patch cpm22-1a.dsk
"""

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CBIOS_DISK_OFFSET = 0x1680  # system tracks: track 0 sector 19 (skewed)

REG = {"B": 0, "C": 1, "D": 2, "E": 3, "H": 4, "L": 5, "(HL)": 6, "A": 7}
RP = {"BC": 0, "DE": 1, "HL": 2, "SP": 3}
COND = {"NZ": 0, "Z": 1, "NC": 2, "C": 3, "PO": 4, "PE": 5, "P": 6, "M": 7}


def eval_expr(expr, symbols):
    expr = expr.strip()
    expr = re.sub(r"\b([0-9][0-9A-Fa-f]*)[Hh]\b",
                  lambda m: str(int(m.group(1), 16)), expr)
    expr = re.sub(r"\b[A-Za-z_][A-Za-z0-9_]*\b",
                  lambda m: str(symbols[m.group(0)]), expr)
    if not re.fullmatch(r"[0-9+\-*/() ]+", expr):
        raise ValueError(f"bad expression: {expr!r}")
    return eval(expr)  # noqa: S307 - digits and operators only


def split_operands(text):
    parts, depth, cur, in_str = [], 0, "", False
    for ch in text:
        if ch == '"':
            in_str = not in_str
        if not in_str:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
            elif ch == "," and depth == 0:
                parts.append(cur.strip())
                cur = ""
                continue
        cur += ch
    if cur.strip():
        parts.append(cur.strip())
    return parts


def parse(source):
    """Yield (label, mnemonic, operands) per line."""
    for raw in source.splitlines():
        line = raw.split(";")[0].rstrip()
        if not line.strip():
            continue
        label = None
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*):?\s+(.*)$", line)
        if not line[0].isspace() and m:
            label, line = m.group(1), m.group(2)
        elif not line[0].isspace() and line.endswith(":"):
            label, line = line[:-1], ""
        line = line.strip()
        if not line:
            yield label, None, []
            continue
        parts = line.split(None, 1)
        mnemonic = parts[0].upper()
        operands = split_operands(parts[1]) if len(parts) > 1 else []
        yield label, mnemonic, operands


def instr_size(mnemonic, ops):
    if mnemonic in ("DI", "LDIR", "RET") and not ops:
        return 2 if mnemonic == "LDIR" else 1
    if mnemonic == "RET":
        return 1
    if mnemonic in ("PUSH", "POP"):
        return 1
    if mnemonic in ("JP", "CALL"):
        return 3
    if mnemonic == "JR":
        return 2
    if mnemonic in ("IN", "OUT"):
        return 2
    if mnemonic in ("INC", "DEC"):
        return 1
    if mnemonic == "ADD":
        return 2 if ops[0] == "A" else 1
    if mnemonic in ("XOR", "OR", "AND", "CP"):
        return 1 if ops[0] in REG else 2
    if mnemonic == "LD":
        dst, src = ops
        if dst in RP:
            return 3
        if dst in REG and src in REG:
            return 1
        if dst == "A" and src.startswith("("):
            return 1 if src == "(HL)" else 3
        if src == "A" and dst.startswith("("):
            return 1 if dst == "(HL)" else 3
        if dst == "(HL)" or src == "(HL)":
            return 1
        if dst in REG:
            return 2
        if dst.startswith("("):  # LD (nn),HL
            return 3
    raise ValueError(f"unsupported: {mnemonic} {ops}")


def encode(mnemonic, ops, pc, symbols):
    def val(expr):
        return eval_expr(expr, symbols)

    if mnemonic == "DI":
        return bytes([0xF3])
    if mnemonic == "LDIR":
        return bytes([0xED, 0xB0])
    if mnemonic == "RET":
        return bytes([0xC9 if not ops else 0xC0 | COND[ops[0]] << 3])
    if mnemonic in ("PUSH", "POP"):
        base = 0xC5 if mnemonic == "PUSH" else 0xC1
        rp = {"BC": 0, "DE": 1, "HL": 2, "AF": 3}[ops[0]]
        return bytes([base | rp << 4])
    if mnemonic in ("JP", "CALL"):
        if len(ops) == 2:
            opcode = (0xC2 if mnemonic == "JP" else 0xC4) | COND[ops[0]] << 3
            target = val(ops[1])
        else:
            opcode = 0xC3 if mnemonic == "JP" else 0xCD
            target = val(ops[0])
        return bytes([opcode, target & 0xFF, target >> 8 & 0xFF])
    if mnemonic == "JR":
        if len(ops) == 2:
            opcode = 0x20 | COND[ops[0]] << 3
            target = val(ops[1])
        else:
            opcode = 0x18
            target = val(ops[0])
        disp = target - (pc + 2)
        if not -128 <= disp <= 127:
            raise ValueError(f"JR out of range at {pc:04X}")
        return bytes([opcode, disp & 0xFF])
    if mnemonic == "IN":
        return bytes([0xDB, val(ops[1][1:-1]) & 0xFF])
    if mnemonic == "OUT":
        return bytes([0xD3, val(ops[0][1:-1]) & 0xFF])
    if mnemonic in ("INC", "DEC"):
        if ops[0] in RP:
            base = 0x03 if mnemonic == "INC" else 0x0B
            return bytes([base | RP[ops[0]] << 4])
        base = 0x04 if mnemonic == "INC" else 0x05
        return bytes([base | REG[ops[0]] << 3])
    if mnemonic == "ADD":
        if ops[0] == "A":
            return bytes([0xC6, val(ops[1]) & 0xFF])
        return bytes([0x09 | RP[ops[1]] << 4])
    if mnemonic in ("XOR", "OR", "AND", "CP"):
        alu = {"XOR": 5, "OR": 6, "AND": 4, "CP": 7}[mnemonic]
        if ops[0] in REG:
            return bytes([0x80 | alu << 3 | REG[ops[0]]])
        return bytes([0xC6 | alu << 3, val(ops[0]) & 0xFF])
    if mnemonic == "LD":
        dst, src = ops
        if dst in RP:
            v = val(src)
            return bytes([0x01 | RP[dst] << 4, v & 0xFF, v >> 8 & 0xFF])
        if dst in REG and src in REG:
            return bytes([0x40 | REG[dst] << 3 | REG[src]])
        if dst == "A" and src.startswith("(") and src != "(HL)":
            v = val(src[1:-1])
            return bytes([0x3A, v & 0xFF, v >> 8 & 0xFF])
        if src == "A" and dst.startswith("(") and dst != "(HL)":
            v = val(dst[1:-1])
            return bytes([0x32, v & 0xFF, v >> 8 & 0xFF])
        if dst.startswith("(") and src == "HL":
            v = val(dst[1:-1])
            return bytes([0x22, v & 0xFF, v >> 8 & 0xFF])
        if dst in REG:
            return bytes([0x06 | REG[dst] << 3, val(src) & 0xFF])
    raise ValueError(f"unsupported: {mnemonic} {ops}")


def assemble(source):
    lines = list(parse(source))
    symbols = {}
    # Pass 1: symbols and sizes. EQU values may reference earlier symbols.
    pc = 0
    org = 0
    for label, mnemonic, ops in lines:
        if mnemonic == "EQU":
            symbols[label] = eval_expr(ops[0], symbols)
            continue
        if label:
            symbols[label] = pc
        if mnemonic is None:
            continue
        if mnemonic == "ORG":
            pc = org = eval_expr(ops[0], symbols)
        elif mnemonic == "DB":
            pc += sum(len(op) - 2 if op.startswith('"') else 1 for op in ops)
        elif mnemonic == "DW":
            pc += 2 * len(ops)
        elif mnemonic == "DS":
            pc += eval_expr(ops[0], symbols)
        elif mnemonic == "END":
            break
        else:
            pc += instr_size(mnemonic, ops)
    # Pass 2: emit.
    out = bytearray()
    pc = org
    for label, mnemonic, ops in lines:
        if mnemonic in (None, "EQU"):
            continue
        if mnemonic == "ORG":
            pc = eval_expr(ops[0], symbols)
        elif mnemonic == "DB":
            for op in ops:
                if op.startswith('"'):
                    data = op[1:-1].encode("ascii")
                else:
                    data = bytes([eval_expr(op, symbols) & 0xFF])
                out += data
                pc += len(data)
        elif mnemonic == "DW":
            for op in ops:
                v = eval_expr(op, symbols)
                out += bytes([v & 0xFF, v >> 8 & 0xFF])
                pc += 2
        elif mnemonic == "DS":
            count = eval_expr(ops[0], symbols)
            fill = eval_expr(ops[1], symbols) & 0xFF if len(ops) > 1 else 0
            out += bytes([fill]) * count
            pc += count
        elif mnemonic == "END":
            break
        else:
            data = encode(mnemonic, ops, pc, symbols)
            out += data
            pc += len(data)
    return bytes(out), symbols


def main():
    source = (HERE / "cbios.asm").read_text()
    binary, symbols = assemble(source)
    (HERE / "cbios.bin").write_bytes(binary)
    print(f"cbios.bin: {len(binary)} bytes, "
          f"CODEEND={symbols['CODEEND']:04X}")
    if "--patch" in sys.argv:
        disk_path = HERE / "cpm22-1a.dsk"
        disk = bytearray(disk_path.read_bytes())
        end = CBIOS_DISK_OFFSET + len(binary)
        disk[CBIOS_DISK_OFFSET:end] = binary
        disk_path.write_bytes(disk)
        print(f"patched {disk_path.name} at {CBIOS_DISK_OFFSET:04X}")


if __name__ == "__main__":
    main()
