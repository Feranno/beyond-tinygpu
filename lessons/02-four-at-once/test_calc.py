import cocotb
from bench import expect, settle


async def try_op(dut, op, sign, rule):
    for a, b in [(7, 3), (3, 7), (200, 100), (15, 17), (255, 255), (0, 9)]:
        await settle(dut, op=op, a=a, b=b)
        expect(dut.answer, rule(a, b) % 256, f"for {a} {sign} {b}")


@cocotb.test()
async def test_add(dut):
    await try_op(dut, 0, "+", lambda a, b: a + b)


@cocotb.test()
async def test_subtract(dut):
    await try_op(dut, 1, "-", lambda a, b: a - b)


@cocotb.test()
async def test_multiply(dut):
    await try_op(dut, 2, "*", lambda a, b: a * b)


@cocotb.test()
async def test_and(dut):
    await try_op(dut, 3, "&", lambda a, b: a & b)
