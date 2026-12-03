import random

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_adder(dut):
    width = len(dut.a)
    mask = (1 << width) - 1
    rng = random.Random(1)
    cases = [(0, 0), (1, 1), (mask, 1), (5, 7), (7, 5), (mask, mask)]
    cases += [(rng.randrange(mask + 1), rng.randrange(mask + 1)) for _ in range(200)]
    for a, b in cases:
        for sub in (0, 1):
            dut.a.value, dut.b.value, dut.subtract.value = a, b, sub
            await Timer(1, unit="ns")   # no clock: just let the gates settle
            full = a + ((~b & mask) + 1 if sub else b)
            exp_result, exp_carry = full & mask, (full >> width) & 1
            got = (int(dut.result.value), int(dut.carry.value))
            op = "-" if sub else "+"
            assert got == (exp_result, exp_carry), \
                f"{a} {op} {b}: got result={got[0]} carry={got[1]}, want {exp_result} carry={exp_carry}"
