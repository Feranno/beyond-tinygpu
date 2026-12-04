import cocotb
from bench import compare, draw


@cocotb.test()
async def test_picture(dut):
    """Each column is 16 brighter than the last."""
    compare(await draw(dut), lambda column, row: column * 16)
