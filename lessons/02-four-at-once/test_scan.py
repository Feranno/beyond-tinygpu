import cocotb
from bench import ball, clock, compare, expect, power_on, read


@cocotb.test()
async def test_starts_at_zero(dut):
    await power_on(dut)
    expect(dut.pixel, 0, "after reset")
    expect(dut.done, 0, "at the start")


@cocotb.test()
async def test_visits_every_pixel(dut):
    """Draws the ball at the pixels your circuit points to."""
    await power_on(dut)
    pixels = [None] * 256
    for _ in range(256):
        i = read(dut.pixel)
        if i is not None:
            pixels[i] = ball(i % 16, i // 16)
        await clock(dut)
    compare(pixels, ball)


@cocotb.test()
async def test_stops_at_the_end(dut):
    await power_on(dut)
    for _ in range(254):
        await clock(dut)
    expect(dut.done, 0, "one pixel before the end")
    for _ in range(5):
        await clock(dut)
        expect(dut.pixel, 255, "at the end")
        expect(dut.done, 1, "at the end")
