import cocotb
from bench import ball, compare, draw


@cocotb.test()
async def test_picture(dut):
    """The same ball your GPU will draw."""
    compare(await draw(dut), ball)
