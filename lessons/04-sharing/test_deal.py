import cocotb
import random

from bench import clock, expect, power_on


@cocotb.test()
async def test_one_core(dut):
    await power_on(dut, free=0)
    for n in range(4):
        await clock(dut, free=0b01)
        expect(dut.job0, n, f"the {['first', 'second', 'third', 'fourth'][n]} time core 0 is free")


@cocotb.test()
async def test_keeps_its_job(dut):
    await power_on(dut, free=0)
    await clock(dut, free=0b01)
    await clock(dut, free=0b10)
    await clock(dut, free=0b10)
    expect(dut.job0, 0, "because core 0 isn't free yet")
    expect(dut.job1, 2, "after core 1 was free twice")


@cocotb.test()
async def test_both_free_at_once(dut):
    await power_on(dut, free=0)
    await clock(dut, free=0b11)
    expect(dut.job0, 0, "when both are free")
    expect(dut.job1, 1, "when both are free")
    await clock(dut, free=0b11)
    expect(dut.job0, 2, "the second time both are free")
    expect(dut.job1, 3, "the second time both are free")


@cocotb.test()
async def test_no_group_twice(dut):
    """A long run in which the cores are free at random times."""
    await power_on(dut, free=0)
    rng, upcoming = random.Random(4), 0
    for _ in range(100):
        free = rng.randrange(4)
        await clock(dut, free=free)
        for core, job in enumerate((dut.job0, dut.job1)):
            if free >> core & 1:
                expect(job, upcoming, "because it's the next group")
                upcoming += 1
