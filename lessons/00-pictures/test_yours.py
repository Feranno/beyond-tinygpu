import cocotb
from bench import draw, show


@cocotb.test()
async def test_picture(dut):
    """Any picture with at least three levels of brightness."""
    pixels = await draw(dut)
    show("Yours", pixels)
    assert None not in pixels, "Some pixels aren't set"
    levels = len(set(pixels))
    assert levels >= 3, f"Your picture has {levels} level{'s' if levels > 1 else ''} of brightness. Use at least 3"
