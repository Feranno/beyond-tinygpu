import cocotb
from bench import compare, draw


@cocotb.test()
async def test_picture(dut):
    """Odd columns are white."""
    compare(await draw(dut), lambda column, row: 255 if column % 2 else 0)
