"""Helpers for the lesson tests: set the switches, pulse the clock, read the LEDs."""
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer
import cocotb


def read(signal):
    """The number on some wires, or None if nothing has set them."""
    v = signal.value
    return int(v) if v.is_resolvable else None


def expect(signal, want, when):
    got = read(signal)
    assert got == want, f"`{signal._name}` should be {want} {when}, but it's {'not set' if got is None else got}"


async def power_on(dut, **inputs):
    """Start the clock, hold reset for two clocks, then let go."""
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    for name, value in inputs.items():
        getattr(dut, name).value = value
    if hasattr(dut, "reset"):
        dut.reset.value = 1
    for _ in range(2):
        await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    if hasattr(dut, "reset"):
        dut.reset.value = 0


async def clock(dut, **inputs):
    """Set some inputs, then pulse the clock once."""
    for name, value in inputs.items():
        getattr(dut, name).value = value
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)


async def settle(dut, **inputs):
    """Set some inputs and give the gates time to respond. No clock."""
    for name, value in inputs.items():
        getattr(dut, name).value = value
    await Timer(1, unit="ns")


def ball(column, row):
    """The picture from the first page of Keep the ALUs busy."""
    distance = (column - 7) * (column - 8) + (row - 7) * (row - 8)
    return 0 if distance >= 43 else 250 - 5 * distance


def show(name, pixels):
    """The playground turns this line into a picture."""
    print(f"PICTURE {name} " + "".join("--" if p is None else f"{p:02x}" for p in pixels), flush=True)


def compare(pixels, rule):
    """Show 256 pixels next to the ones we want, and fail on the first that differs."""
    want = [rule(i % 16, i // 16) for i in range(256)]
    show("Yours", pixels)
    show("Goal", want)
    wrong = [i for i in range(256) if pixels[i] != want[i]]
    if wrong:
        i = wrong[0]
        got = "not set" if pixels[i] is None else pixels[i]
        raise AssertionError(f"{len(wrong)} of 256 pixels are wrong. The first is column {i % 16}, "
                             f"row {i // 16}: it should be {want[i]}, but it's {got}")


async def draw(dut):
    """Ask a circuit with no clock for every pixel."""
    pixels = []
    for i in range(256):
        await settle(dut, column=i % 16, row=i // 16)
        pixels.append(read(dut.light))
    return pixels
