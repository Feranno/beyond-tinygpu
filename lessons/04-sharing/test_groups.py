import cocotb
from bench import expect, settle


@cocotb.test()
async def test_exact_groups(dut):
    for threads in (0, 4, 8, 252):
        await settle(dut, threads=threads)
        expect(dut.count, threads // 4, f"for {threads} threads")


@cocotb.test()
async def test_leftover_threads(dut):
    for threads in (1, 2, 3, 5, 10, 253, 255):
        await settle(dut, threads=threads)
        expect(dut.count, threads // 4 + 1, f"for {threads} threads")
