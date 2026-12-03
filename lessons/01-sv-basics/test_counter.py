import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, ReadOnly


@cocotb.test()
async def test_counter(dut):
    width = len(dut.pc)
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    dut.reset.value = 1
    dut.count_enable.value = 0
    dut.jump.value = 0
    dut.jump_addr.value = 0
    await RisingEdge(dut.clk)
    dut.reset.value = 0

    async def step(ce=0, jump=0, addr=0):
        dut.count_enable.value, dut.jump.value, dut.jump_addr.value = ce, jump, addr
        await RisingEdge(dut.clk)
        await ReadOnly()
        pc = int(dut.pc.value)
        await FallingEdge(dut.clk)  # step out of ReadOnly, before the next rising edge
        dut.count_enable.value = dut.jump.value = 0
        return pc

    await ReadOnly()
    assert int(dut.pc.value) == 0, "reset should clear pc"
    await FallingEdge(dut.clk)
    assert await step() == 0, "no CE, no J: pc should hold"
    assert await step(ce=1) == 1
    assert await step(ce=1) == 2
    assert await step(jump=1, addr=9) == 9, "J should load jump_addr"
    assert await step(ce=1, jump=1, addr=3) == 3, "J wins over CE"
    pc = 3
    for _ in range((1 << width) + 2):
        pc = (pc + 1) % (1 << width)
        assert await step(ce=1) == pc, f"counting should wrap at {1 << width}"
