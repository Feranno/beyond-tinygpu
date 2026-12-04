import cocotb
from bench import clock, expect, power_on, settle

IDLE = dict(write=0, write_number=0, value=0, read_number=3)


@cocotb.test()
async def test_knows_its_number(dut):
    await power_on(dut, id=2, **IDLE)
    expect(dut.read_value, 2, "in register 3 when id is 2")


@cocotb.test()
async def test_nobody_can_change_it(dut):
    await power_on(dut, id=1, **IDLE)
    await clock(dut, write=1, write_number=3, value=99)
    await clock(dut, write=0)
    expect(dut.read_value, 1, "in register 3 after someone tried to store 99 there")


@cocotb.test()
async def test_the_others_still_work(dut):
    await power_on(dut, id=3, **IDLE)
    for n in range(3):
        await clock(dut, write=1, write_number=n, value=20 + n)
    await clock(dut, write=1, write_number=3, value=99)
    dut.write.value = 0
    for n in range(3):
        await settle(dut, read_number=n)
        expect(dut.read_value, 20 + n, f"in register {n}")
