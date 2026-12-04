import cocotb
from bench import clock, expect, power_on, settle


async def store(dut, number, value):
    await clock(dut, write=1, write_number=number, value=value)
    dut.write.value = 0


@cocotb.test()
async def test_store_one_number(dut):
    await power_on(dut, write=0, write_number=0, value=0, read_number=1)
    await store(dut, 1, 7)
    await settle(dut, read_number=1)
    expect(dut.read_value, 7, "after storing 7 in register 1")


@cocotb.test()
async def test_four_different_numbers(dut):
    await power_on(dut, write=0, write_number=0, value=0, read_number=0)
    for n in range(4):
        await store(dut, n, 10 + n)
    for n in (2, 0, 3, 1):
        await settle(dut, read_number=n)
        expect(dut.read_value, 10 + n, f"in register {n}")


@cocotb.test()
async def test_only_stores_when_told(dut):
    await power_on(dut, write=0, write_number=0, value=0, read_number=2)
    await store(dut, 2, 50)
    await clock(dut, write=0, write_number=2, value=99)
    expect(dut.read_value, 50, "when write is 0")
