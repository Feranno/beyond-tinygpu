"""Checks an exercise in programs/ex.  Usage:  python3 programs/ex/check.py address"""
import importlib.util, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def fail(msg):
    print("FAIL  " + msg)
    sys.exit(1)

def check_address():
    m = load("address")
    E = json.loads((HERE.parent / "lm" / "model.json").read_text())["E"]   # 27 rows of 8
    mem = {512 + r * 8 + k: v for r, row in enumerate(E) for k, v in enumerate(row)}
    abc = ".abcdefghijklmnopqrstuvwxyz"

    if m.guess_f is None:
        fail('guess_f is still None. Write your guess for where "f" starts before writing any code.')

    if m.index("a") is None:
        fail('index("a") returned None. Fill in index().')
    if m.index(".") != 0:
        fail(f'index(".") is {m.index(".")}, but "." comes first, so it is 0.')
    if m.index("a") == 0:
        fail('index("a") is 0, but 0 belongs to ".". Every letter is one place later: a is 1, z is 26.')
    for c in abc:
        if m.index(c) != abc.index(c):
            fail(f'index("{c}") is {m.index(c)}; it should be {abc.index(c)}.')

    if m.address("a") is None:
        fail('address("a") returned None. Fill in address().')
    for c in abc:
        got, want = m.address(c), 512 + abc.index(c) * 8
        if got == want:
            continue
        if got == abc.index(c) * 8:
            fail(f'address("{c}") is {got}: that is where the row sits inside the table, but the table starts at word 512. Add 512.')
        if got == 512 + abc.index(c):
            fail(f'address("{c}") is {got}, so rows overlap: "{c}" would read {[mem[got + k] for k in range(8)]}, '
                 f'part of other letters\' rows. Each row is 8 words long, so step by index × 8, not index.')
        fail(f'address("{c}") is {got}; it should be {want} (512 + {abc.index(c)} × 8).')

    gf = 512 + 6 * 8
    print("PASS  every letter's row starts where the GPU expects it.\n")
    print(f"  Your guess for \"f\": {m.guess_f}.  Actual: {gf}" + ("  ✓" if m.guess_f == gf else f"  (512 + 6 × 8: f is letter 6, and each row before it is 8 words)"))
    print('\n  The context "far" loads these 24 numbers, the input to the next exercise:')
    for c in "far":
        a = m.address(c)
        print(f"    {c}  address {a}:  {[mem[a + k] for k in range(8)]}")
    print("\n  On the GPU, hidden.asm does the same thing in 6 instructions per letter:")
    print("    LDR   R8, R6        ; c = the letter's number")
    print("    CONST R9, 8")
    print("    MUL   R8, R8, R9    ; index × 8")
    print("    CONST R9, 9")
    print("    LDR   R9, R9        ; 512, kept in header word 9 (CONST only holds 0–255)")
    print("    ADD   R8, R8, R9    ; 512 + index × 8")

CHECKS = {"address": check_address}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in CHECKS:
        sys.exit("usage: python3 programs/ex/check.py " + "|".join(CHECKS))
    CHECKS[sys.argv[1]]()
