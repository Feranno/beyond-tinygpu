import cocotb
from bench import clock, expect, power_on


@cocotb.test()
async def test_goes_round(dut):
    await power_on(dut, busy=0)
    for n in range(14):
        expect(dut.step, n % 6, f"after {n} clocks")
        await clock(dut)


@cocotb.test()
async def test_waits_in_step_3(dut):
    await power_on(dut, busy=0)
    for _ in range(3):
        await clock(dut)
    for _ in range(5):
        await clock(dut, busy=0b1111)
        expect(dut.step, 3, "while the ALUs are busy")
    await clock(dut, busy=0)
    expect(dut.step, 4, "once nobody is busy")


@cocotb.test()
async def test_waits_for_the_slowest(dut):
    await power_on(dut, busy=0)
    for _ in range(3):
        await clock(dut)
    for busy in (0b1111, 0b1110, 0b1100, 0b0100, 0b1000):
        await clock(dut, busy=busy)
        expect(dut.step, 3, f"while busy is {busy:04b}")
    await clock(dut, busy=0)
    expect(dut.step, 4, "once nobody is busy")


@cocotb.test()
async def test_busy_only_matters_in_step_3(dut):
    await power_on(dut, busy=0)
    await clock(dut, busy=0b1111)
    expect(dut.step, 1, "because only step 3 waits")
