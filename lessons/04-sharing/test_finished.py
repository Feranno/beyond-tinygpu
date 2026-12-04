import cocotb
from bench import clock, expect, power_on


@cocotb.test()
async def test_one_at_a_time(dut):
    await power_on(dut, done=0)
    expect(dut.count, 0, "after reset")
    await clock(dut, done=0b01)
    await clock(dut, done=0b00)
    await clock(dut, done=0b10)
    expect(dut.count, 2, "after each core finished one")


@cocotb.test()
async def test_both_at_once(dut):
    await power_on(dut, done=0)
    await clock(dut, done=0b11)
    expect(dut.count, 2, "when both finish in the same clock")
    await clock(dut, done=0b01)
    expect(dut.count, 3, "after one more")
