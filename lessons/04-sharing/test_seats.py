import cocotb
from bench import expect, settle


async def check(dut, threads, group, want):
    await settle(dut, threads=threads, group=group)
    expect(dut.count, want, f"in group {group} of {threads} threads")


@cocotb.test()
async def test_full_groups(dut):
    for group in (0, 1):
        await check(dut, 10, group, 4)
    await check(dut, 8, 1, 4)


@cocotb.test()
async def test_last_group(dut):
    await check(dut, 10, 2, 2)
    await check(dut, 1, 0, 1)
    await check(dut, 255, 63, 3)


@cocotb.test()
async def test_past_the_end(dut):
    for threads, group in ((10, 3), (8, 2), (0, 0), (5, 60)):
        await check(dut, threads, group, 0)
