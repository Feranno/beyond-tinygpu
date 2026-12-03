import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, ReadOnly


async def clock_in(dut, load, d):
    """Set the switches, pulse the clock, read the LEDs."""
    dut.load.value = load
    dut.d.value = d
    await RisingEdge(dut.clk)
    await ReadOnly()
    q = int(dut.q.value)
    await FallingEdge(dut.clk)  # step out of ReadOnly, before the next rising edge
    dut.load.value = 0
    return q


@cocotb.test()
async def test_register(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    dut.reset.value = 1
    dut.load.value = 0
    dut.d.value = 0
    await RisingEdge(dut.clk)
    await ReadOnly()
    assert dut.q.value == 0, "reset should clear q"
    await FallingEdge(dut.clk)
    dut.reset.value = 0

    assert await clock_in(dut, 1, 42) == 42, "load=1 should store d"
    assert await clock_in(dut, 0, 99) == 42, "load=0 should keep the old value"
    assert await clock_in(dut, 1, 255) == 255
    assert await clock_in(dut, 0, 0) == 255
