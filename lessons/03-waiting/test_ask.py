import cocotb
from bench import clock, expect, power_on

IDLE = dict(start=0, address=0, ready=0)


@cocotb.test()
async def test_asks(dut):
    await power_on(dut, **IDLE)
    expect(dut.valid, 0, "after reset")
    await clock(dut, start=1, address=42)
    expect(dut.valid, 1, "after start")
    expect(dut.mem_address, 42, "after start")


@cocotb.test()
async def test_holds_still_while_waiting(dut):
    await power_on(dut, **IDLE)
    await clock(dut, start=1, address=42)
    for n in range(5):
        await clock(dut, start=0, address=100 + n)
        expect(dut.valid, 1, "until memory answers")
        expect(dut.mem_address, 42, "until memory answers")


@cocotb.test()
async def test_stops_when_answered(dut):
    await power_on(dut, **IDLE)
    await clock(dut, start=1, address=42)
    await clock(dut, start=0, ready=1)
    expect(dut.valid, 0, "after ready")
    await clock(dut, ready=0)
    await clock(dut, start=1, address=9)
    expect(dut.mem_address, 9, "for the next question")


@cocotb.test()
async def test_ignores_start_while_waiting(dut):
    await power_on(dut, **IDLE)
    await clock(dut, start=1, address=42)
    await clock(dut, start=1, address=7)
    expect(dut.mem_address, 42, "when a second start arrives too early")
