#!/usr/bin/env python3
"""Independent LP64 integer-edge oracle for interpreter and native codegen.

The operands are initialized volatile objects so optimization cannot replace
all arithmetic with compile-time constants. Constant-operand variants exercise
the strength reduction path separately. Every signed result is representable;
there is no division by zero, MIN/-1, signed overflow, or invalid shift.
"""
import argparse
from dataclasses import dataclass
import json
import pathlib
import platform
import re
import shutil
import subprocess
import tempfile


@dataclass(frozen=True)
class Case:
    label: str
    types: tuple[str, str]
    initial: tuple[str, str]
    checks: tuple[tuple[str, str], ...]


def signed_literal(value, width):
    suffix = "L" if width == 64 else ""
    minimum = -(1 << (width - 1))
    if value == minimum:
        # A positive magnitude of INT_MIN/LONG_MIN is not representable.
        return f"(-{-minimum - 1}{suffix}-1{suffix})"
    return f"{value}{suffix}"


def unsigned_literal(value, width):
    return f"{value}{'UL' if width == 64 else 'U'}"


def unsigned_cases():
    for width in (32, 64):
        kind = "unsigned long" if width == 64 else "unsigned int"
        mask = (1 << width) - 1
        values = (0, 1, 2, 3, 127, 128, 255, 256,
                  (1 << (width // 2)) - 1, 1 << (width // 2),
                  (1 << (width - 1)) - 1, 1 << (width - 1), mask - 1, mask)
        lit = lambda value: unsigned_literal(value, width)
        for a in values:
            for b in (1, 3, mask, 1 << (width - 1)):
                shift = (a + b) % width
                dynamic = b % width
                checks = (
                    ("a+b", lit((a + b) & mask)),
                    ("a*b", lit((a * b) & mask)),
                    ("a/b", lit(a // b)),
                    ("a%b", lit(a % b)),
                    (f"a/{lit(b)}", lit(a // b)),
                    (f"a%{lit(b)}", lit(a % b)),
                    (f"a*{lit(b)}", lit((a * b) & mask)),
                    (f"a>>{shift}", lit(a >> shift)),
                    (f"a<<{shift}", lit((a << shift) & mask)),
                    (f"a>>(b&{width - 1})", lit(a >> dynamic)),
                    (f"a<<(b&{width - 1})", lit((a << dynamic) & mask)),
                    ("a<b", str(int(a < b))),
                )
                yield Case(f"u{width}: {a}, {b}", (kind, kind),
                           (lit(a), lit(b)), checks)


def signed_cases():
    for width in (32, 64):
        kind = "long" if width == 64 else "int"
        unsigned = "unsigned long" if width == 64 else "unsigned int"
        mask = (1 << width) - 1
        lo, hi = -(1 << (width - 1)), (1 << (width - 1)) - 1
        lit = lambda value: signed_literal(value, width)
        for a in (lo, lo + 1, -7, -1, 0, 1, 7, hi):
            for b in (-3, 1, 3):
                # Python // rounds down; C17 truncates toward zero.
                q = (abs(a) // abs(b)) * (-1 if (a < 0) != (b < 0) else 1)
                remainder = a - q * b
                checks = (
                    ("a/b", lit(q)), ("a%b", lit(remainder)),
                    (f"a/({lit(b)})", lit(q)), (f"a%({lit(b)})", lit(remainder)),
                    ("a<b", str(int(a < b))),
                    (f"({unsigned})a", unsigned_literal(a & mask, width)),
                )
                yield Case(f"s{width}: {a}, {b}", (kind, kind),
                           (lit(a), lit(b)), checks)


def mixed_cases():
    for a in (-(1 << 31), -1, 0, 1, (1 << 31) - 1):
        for b in (0, 1, 1 << 31, (1 << 32) - 1):
            # int+uint32 -> uint32, int+ulong -> ulong, long+uint32 -> long.
            for left, right, signed_width, unsigned_width, wraps in (
                ("int", "unsigned int", 32, 32, True),
                ("int", "unsigned long", 32, 64, True),
                ("long", "unsigned int", 64, 32, False),
            ):
                mask = (1 << unsigned_width) - 1
                converted = a & mask if wraps else a
                total = (converted + b) & mask if wraps else converted + b
                expected = unsigned_literal(total, unsigned_width) if wraps else signed_literal(total, 64)
                checks = (("a<b", str(int(converted < b))),
                          ("a==b", str(int(converted == b))), ("a+b", expected))
                yield Case(f"{left}/{right}: {a}, {b}", (left, right),
                           (signed_literal(a, signed_width), unsigned_literal(b, unsigned_width)),
                           checks)


def render(cases):
    assert 0 < len(cases) < 256, "each failing case must have a unique process exit"
    lines = []
    for index, case in enumerate(cases, 1):
        left, right = case.types
        a, b = case.initial
        lines.append(f"static volatile {left} x{index}={a};")
        lines.append(f"static volatile {right} y{index}={b};")
        predicates = " && ".join(f"(({expr})==({expected}))" for expr, expected in case.checks)
        lines.append(f"static int check{index}(void){{ {left} a=x{index}; "
                     f"{right} b=y{index}; return {predicates}; }}")
    lines.append("int main(void){")
    lines.extend(f"if(!check{i}())return {i};" for i in range(1, len(cases) + 1))
    lines.append("return 0;}")
    return "\n".join(lines) + "\n"


def run(argv):
    result = subprocess.run([str(arg) for arg in argv], capture_output=True,
                            text=True, timeout=45)
    return result


def require_success(result, label):
    assert result.returncode == 0, (label, result)


def check_exit(result, cases, label, expected=0):
    if result.returncode != expected or result.stdout or result.stderr:
        index = result.returncode
        case = cases[index - 1] if 0 < index <= len(cases) else None
        raise AssertionError((label, result, case))


def check_interpreter(compiler, path, level, cases, expected=0):
    result = run([compiler, level, "-fverify-each", "--interpret", path])
    require_success(result, ("interpreter", level))
    match = re.fullmatch(r"interpret main => (-?\d+)\s*", result.stdout)
    actual = int(match.group(1)) if match else None
    case = cases[actual - 1] if actual is not None and 0 < actual <= len(cases) else None
    assert actual == expected and not result.stderr, (level, result, case)


def verify(compiler, root, cases, *, label, expected=0):
    source = root / f"{label}.c"
    source.write_text(render(cases), encoding="utf-8")
    native = platform.system() == "Linux" and platform.machine() == "x86_64"
    references = [path for name in ("gcc", "clang") if (path := shutil.which(name))] if native else []
    if native:
        assert references, "native verification requires GCC or Clang"
    for level in ("-O0", "-O2"):
        check_interpreter(compiler, source, level, cases, expected)
        obj = root / f"{label}{level}.o"
        require_success(run([compiler, level, "-fverify-each", "-c", source, "-o", obj]),
                        ("original ELF", level))
        if native:
            binary = root / f"{label}-cinder{level}"
            require_success(run(["cc", "-no-pie", obj, "-o", binary]), ("link", level))
            check_exit(run([binary]), cases, ("original native", level), expected)
            for reference in references:
                binary = root / f"{label}-{pathlib.Path(reference).name}{level}"
                require_success(run([reference, "-std=c17", level, source, "-o", binary]),
                                (reference, level))
                check_exit(run([binary]), cases, (reference, level), expected)
    return native, len(references)


def measure_objects(root):
    """Count static instructions; not execution counts or timing."""
    objdump = shutil.which("objdump")
    if not objdump:
        raise RuntimeError("--measure requires GNU objdump")
    results = {}
    for level in ("-O0", "-O2"):
        path = root / f"edges{level}.o"
        result = run([objdump, "-d", "--no-show-raw-insn", path])
        require_success(result, ("disassembly", level))
        mnemonics = re.findall(r"^\s*[0-9a-f]+:\s+([a-z][a-z0-9.]*)\b",
                               result.stdout, re.MULTILINE)
        assert mnemonics, (level, "no decoded instructions")
        results[level] = {
            "instructions": len(mnemonics),
            "division_instructions": sum(bool(re.fullmatch(r"i?div[bwlq]?", m))
                                         for m in mnemonics),
            "shift_instructions": sum(bool(re.fullmatch(r"(?:shr|sar|shl|sal)[bwlq]?", m))
                                      for m in mnemonics),
            "object_bytes": path.stat().st_size,
        }
    print(json.dumps({"kind": "static-disassembly", "levels": results}, sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("compiler", type=pathlib.Path)
    parser.add_argument("--measure", action="store_true", help="report static ELF instruction counts using objdump")
    args = parser.parse_args()
    compiler = args.compiler.resolve()
    cases = [*unsigned_cases(), *signed_cases(), *mixed_cases()]
    assert len(cases) == 220 and sum(len(case.checks) for case in cases) == 1812
    # A deliberately wrong oracle value must be observable by every tested path.
    first = cases[0]
    wrong = Case(first.label, first.types, first.initial,
                 ((first.checks[0][0], "2U"), *first.checks[1:]))
    with tempfile.TemporaryDirectory(prefix="cinder-integer-edges-") as directory:
        root = pathlib.Path(directory)
        native, references = verify(compiler, root, cases, label="edges")
        verify(compiler, root, [wrong], label="negative-oracle", expected=1)
        if args.measure:
            measure_objects(root)
    print(f"integer boundaries: {len(cases)} operand pairs, "
          f"{sum(len(case.checks) for case in cases)} oracle comparisons per path; "
          f"2 interpreter/object levels, native={native}, reference compilers={references}; "
          "negative oracle rejected")


if __name__ == "__main__":
    main()
