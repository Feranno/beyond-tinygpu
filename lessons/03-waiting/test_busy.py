import cocotb
from bench import clock, expect, power_on


@cocotb.test()
async def test_starts_idle(dut):
    await power_on(dut, start=0, finish=0)
    expect(dut.busy, 0, "after reset")


@cocotb.test()
async def test_remembers_the_start(dut):
    await power_on(dut, start=0, finish=0)
    await clock(dut, start=1)
    expect(dut.busy, 1, "after start")
    for _ in range(4):
        await clock(dut, start=0)
        expect(dut.busy, 1, "while the job runs, even though start is 0 again")


@cocotb.test()
async def test_finishes(dut):
    await power_on(dut, start=0, finish=0)
    await clock(dut, start=1)
    await clock(dut, start=0, finish=1)
    expect(dut.busy, 0, "after finish")
    await clock(dut, finish=0)
    expect(dut.busy, 0, "until the next start")
