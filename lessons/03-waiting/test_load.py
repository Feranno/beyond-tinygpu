import cocotb
from bench import clock, expect, power_on

OFF = dict(start=0, address=0, ready=0, mem_data=0, take=0)


async def ask_for(dut, address, wait, answer):
    await clock(dut, start=1, address=address)
    for _ in range(wait):
        await clock(dut, start=0, address=0)
        expect(dut.valid, 1, "while waiting")
        expect(dut.done, 0, "while waiting")
        expect(dut.mem_address, address, "while waiting")
    await clock(dut, start=0, ready=1, mem_data=answer)
    dut.ready.value, dut.mem_data.value = 0, 0


@cocotb.test()
async def test_keeps_the_answer(dut):
    await power_on(dut, **OFF)
    await ask_for(dut, 42, 3, 7)
    for _ in range(3):
        expect(dut.value, 7, "after memory answered 7")
        expect(dut.done, 1, "until someone takes the value")
        expect(dut.valid, 0, "once memory has answered")
        await clock(dut)


@cocotb.test()
async def test_take_frees_it(dut):
    await power_on(dut, **OFF)
    await ask_for(dut, 42, 1, 7)
    await clock(dut, take=1)
    expect(dut.done, 0, "after take")
    dut.take.value = 0
    await ask_for(dut, 43, 2, 8)
    expect(dut.value, 8, "on the second load")


@cocotb.test()
async def test_any_wait(dut):
    """Memory can take any number of clocks."""
    await power_on(dut, **OFF)
    for wait in (0, 1, 9, 30, 2):
        await ask_for(dut, wait + 5, wait, wait + 100)
        expect(dut.value, wait + 100, f"after a wait of {wait}")
        await clock(dut, take=1)
        dut.take.value = 0
