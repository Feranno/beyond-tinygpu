import cocotb
from bench import ball, compare, settle


@cocotb.test()
async def test_picture(dut):
    """64 groups of four make the whole ball."""
    pixels = []
    for group in range(64):
        await settle(dut, group=group)
        bits = str(dut.light.value).rjust(32, "z")
        for lane in range(4):
            byte = bits[24 - 8 * lane:32 - 8 * lane]
            pixels.append(int(byte, 2) if set(byte) <= {"0", "1"} else None)
    compare(pixels, ball)
