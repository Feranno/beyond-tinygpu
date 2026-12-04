import cocotb
from bench import compare, draw


@cocotb.test()
async def test_picture(dut):
    """Columns 4 to 11 and rows 4 to 11 are white."""
    compare(await draw(dut), lambda column, row: 255 if 4 <= column <= 11 and 4 <= row <= 11 else 0)
