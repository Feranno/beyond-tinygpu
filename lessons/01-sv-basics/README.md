# Step 1 · Registers and logic: rebuild your breadboard's register, ALU and program counter in SystemVerilog

## Where you are

1. Warm-up: draw with wires. The ball as a fixed circuit, with no clock.
2. **Step 1: registers and logic** ← you are here.
3. Steps 2–3: four lanes. Four ALUs share one decoder, and each knows its own number.
4. Steps 4–5: waiting for memory. Circuits that ask, wait and keep the answer.
5. Step 6: one complete core.
6. Step 7: handing out work across two cores.
7. Steps 8–9: shared memory, then your own program draws the ball.

**Start here** begins with a chip that "works like an 8-bit breadboard computer:
one ALU, some registers, and a control unit that steps through the
instructions". That chip takes 123,072 clocks to draw the ball, and its ALU does
useful work in only 1 clock out of 20. Every later step makes it faster, but
first you need its parts. In this step you write three of them, all of which
you've already built from 74-series chips:

| You write | On your breadboard it was | In the GPU it becomes |
|---|---|---|
| `register.sv` | the A register (74LS173s) | each of the 16 registers per thread in `rtl/registers.sv` |
| `adder.sv` | the ALU (74LS283s plus XOR gates) | the ADD and SUB parts of `rtl/alu.sv` |
| `counter.sv` | the program counter (74LS161) | the "go to the next instruction, or branch" part of `rtl/pc.sv` |

The Map also lists `scan.sv` (in the next folder) under this step. It's the same
counter, used to point at the 256 pixels one by one.

## What you'll learn

- **Sequential logic**: circuits that remember, using `always_ff` and a clock.
- Why sequential logic uses `<=` while combinational logic uses `=`. This is the
  single most important rule in SystemVerilog.
- **Reset**: making every register start at a known value.
- **Parameters**: one module that can be built at any width.
- How a cocotb test is your DIP switches, clock button and LEDs.

---

## 1. The one idea that matters most

**SystemVerilog describes hardware, not steps.** In Python, line 2 runs after
line 1. In SystemVerilog, every line describes a chip or wire that exists all
the time, like everything on your breadboard. Nothing "runs". Signals change,
and everything connected to them reacts.

If you're ever confused, ask "what chips and wires does this line build?"

## 2. Your breadboard, translated

| On your breadboard | In SystemVerilog |
|---|---|
| A chip with pins | a `module` with ports |
| 8 wires of the bus | `logic [7:0] bus;` |
| A wire that's high or low | `logic x;` holding `0` or `1` |
| A floating wire, or a tri-state output that's off | `z` (high impedance) |
| A wire you can't be sure of (just powered on) | `x` (unknown) |
| 74LS283 adder, logic gates | `assign` or `always_comb` (combinational logic) |
| 74LS173 register, flip-flops | `always_ff @(posedge clk)` (sequential logic) |
| The 555 clock module | a `clk` input, toggled by the test |
| Control lines (AI, AO, RI, CE, J …) | 1-bit inputs such as `load` and `count_enable` |
| Microcode EEPROMs | a decoder (`rtl/decoder.sv`) |
| Placing a chip and wiring it up | creating an instance of a module |
| DIP switches and LEDs | a cocotb test in Python |

`x` matters more than you'd expect. A register with no reset starts as `x` in
the simulator, and anything calculated from `x` is also `x`. If a test says a
value is "not set", an `x` has spread from a register you never reset.

## 3. A module is a chip

Here is your A register: 8 flip-flops, a load line and a clock.

```systemverilog
module a_register (
  input  logic       clk,
  input  logic       load,   // your "AI" control line
  input  logic [7:0] d,      // from the bus
  output logic [7:0] q       // to the ALU and the bus
);
  always_ff @(posedge clk) begin
    if (load)
      q <= d;
  end
endmodule
```

Read it as hardware. On every rising edge of `clk`, if `load` is 1, the 8
flip-flops copy `d`. Otherwise they keep their value. That's exactly the '173.

- `always_ff @(posedge clk)` means "flip-flops that change only on the rising
  edge of `clk`". `posedge` is the moment the clock goes from 0 to 1.
- `begin` … `end` groups several lines, like `{ }` in other languages. You can
  drop them when there's only one statement.
- Keeping a value needs no code. If no line assigns `q` on a clock edge, `q`
  stays the same. That's what a flip-flop does.

## 4. Two kinds of hardware

**Combinational** (your adder, your gates, everything in the warm-up): the output
depends only on the inputs **right now**. No clock, and no memory.

```systemverilog
assign sum = a + b;           // one line: an adder

always_comb begin              // several lines: still only gates
  if (subtract) result = a - b;
  else          result = a + b;
end
```

**Sequential** (your registers and program counter): the output only changes on
the clock edge, and keeps its value in between. This is memory.

```systemverilog
always_ff @(posedge clk) begin
  if (reset)   count <= 0;
  else if (ce) count <= count + 1;   // your "CE" counter enable
end
```

The rules that keep you out of trouble:

| | Combinational | Sequential |
|---|---|---|
| Block | `assign` or `always_comb` | `always_ff @(posedge clk)` |
| Assignment | `=` | `<=` |
| You must | give every output a value on every path, or you build a latch by accident | handle `reset`, so nothing starts as `x` |

### Why `<=` in `always_ff`?

On your breadboard, when the clock rises, every register samples its input at
the same instant. `<=` means exactly that: work out every right-hand side
first, using the values from just before the edge, then update everything
together. So this swaps two registers, as it would in hardware:

```systemverilog
always_ff @(posedge clk) begin
  a <= b;
  b <= a;     // reads the OLD a, from before this edge
end
```

With `=`, the second line would read the `a` that the first line just changed,
and both would end up holding `b`. That's software, not hardware. Real chips
don't do that, so the simulation would disagree with the chip you'd build.

### Order of `if`s is priority

```systemverilog
if (reset)       pc <= 0;
else if (jump)   pc <= jump_addr;
else if (ce)     pc <= pc + 1;
```

The first condition that's true wins, and the rest are ignored. Here reset beats
jump, and jump beats count. If you write two separate `if`s instead
(`if (reset) …; if (jump) …;`), both can assign `pc` on the same edge, and the
**last** one wins. Then a jump would beat reset, which is rarely what you want.

## 5. Parameters: a chip you can resize

Your registers were 8 bits because the chips were. In SystemVerilog the width is
a setting:

```systemverilog
module register #(parameter int WIDTH = 8) (
  input  logic             clk,
  input  logic [WIDTH-1:0] d,      // WIDTH wires, numbered WIDTH-1 down to 0
  output logic [WIDTH-1:0] q
);
```

That's how this GPU is 8-bit by default but can be rebuilt as 16-bit with one
setting (`make test DATA_BITS=16`). Two literals work at any width: `'0` means
all zeros, and `'1` means all ones.

## 6. Wiring chips together: instances

```systemverilog
a_register reg_a (       // the chip type, then a name for this copy
  .clk  (clk),           // .pin (the wire it connects to)
  .load (ai),
  .d    (bus),
  .q    (a_out)
);
```

You can place as many copies as you like. A GPU core is "the same ALU, placed 4
times", and Step 2 does exactly that.

## 7. Testing: cocotb is your DIP switches and LEDs

You used to set switches, press the clock button and look at the LEDs. A cocotb
test does the same in Python:

```python
dut.load.value = 1          # flip a switch
dut.d.value = 42
await RisingEdge(dut.clk)   # pulse the clock
await ReadOnly()            # let everything settle, then look
assert dut.q.value == 42    # check the LEDs
```

`dut` ("device under test") is your module, and every port is a field on it. The
**Test file** tab shows the whole test. Read it when a test fails: the inputs it
set are right there.

---

## Tasks

Each `.sv` file already has its ports. You write the inside. Press **Run** (⌘
Enter) in the playground, or from this folder run `make register`, `make adder`,
`make counter`, or `make` for all three.

### Task 1 · `register.sv`, your A register

**Ports:** `clk`, `reset`, `load`, `d` and `q`, with a `WIDTH` parameter (8 by default).

**Behaviour:**

| On a rising clock edge, if … | then `q` … |
|---|---|
| `reset` is 1 | becomes 0 |
| otherwise, `load` is 1 | becomes `d` |
| otherwise | keeps its value |

**What the test does:** holds reset for one clock and checks that `q` is 0.
Then it loads 42 (expects 42), tries `d = 99` with `load = 0` (still expects 42),
loads 255, and checks that 255 stays.

**How to think about it:** one `always_ff` block, three cases in priority
order, and `<=` everywhere. The third case needs no code.

<details>
<summary>Hint: the skeleton</summary>

```systemverilog
always_ff @(posedge clk)
  if (reset)     q <= ___;
  else if (___)  q <= ___;
```
</details>

### Task 2 · `adder.sv`, your ALU

**Ports:** `a`, `b`, `subtract`, `result` and `carry`. Combinational only, with no clock.

**Behaviour:**

- `subtract = 0`: `result = a + b`
- `subtract = 1`: `result = a - b`
- `carry` is the bit that falls off the top, like your carry flag.

**What the test does:** tries 206 pairs of numbers (some special ones, such as
255 + 1 and 255 + 255, then 200 random pairs), each as an add and as a subtract,
and checks both `result` and `carry`.

**Do it the breadboard way.** Your breadboard subtracted by inverting B with XOR
gates and setting the adder's carry-in to 1. That's two's complement:
a − b = a + (not b) + 1. The test expects the carry that this method gives, so
using `-` alone won't get `carry` right.

Two new pieces of syntax:

- `~b` inverts every wire of `b` (NOT on each bit).
- `{carry, result}` glues two signals into one wider one, top bits first. If
  `result` is 8 bits, `{carry, result}` is 9 bits, so you can catch the bit that
  falls off the top:

```systemverilog
{carry, result} = a + b;    // a 9-bit answer: bit 8 goes to carry
```

**What carry means when subtracting:** for 7 − 5, the adder computes
7 + 250 + 1 = 258, which is 1 0000 0010 in binary. The result is 2 and carry is
1. For 5 − 7 it computes 5 + 248 + 1 = 254, so carry is 0. When you subtract,
carry 1 means "no borrow" (a ≥ b), and carry 0 means b was bigger. That's why
your breadboard's JC could test for a ≥ b.

**The trap: invert `b` on its own wire first.** You'd expect
`{carry, result} = a + ~b + 1;` to work. It doesn't, and the test fails on
`carry`. SystemVerilog widens every number in a sum to the width of the answer
(9 bits here) **before** applying `~`. So `b` = 5 (0 0000 0101) inverts to
1 1111 1010, with a 1 in bit 8 that your XOR gates never made, and that extra
bit flips `carry`. Give the inverted value its own 8-bit wire, so it's inverted
at 8 bits:

```systemverilog
logic [WIDTH-1:0] b_inv;
assign b_inv = ~b;           // inverted at 8 bits, like your XOR gates
```

This rule (operands are widened to the answer's width first) explains most of
the "my maths is right but the bits are wrong" bugs you'll meet.

<details>
<summary>Hint: the skeleton</summary>

```systemverilog
logic [WIDTH-1:0] b_inv;
assign b_inv = ~b;

always_comb
  if (subtract) {carry, result} = a + ___ + 1;
  else          {carry, result} = a + b;
```
</details>

### Task 3 · `counter.sv`, your program counter

**Ports:** `clk`, `reset`, `count_enable`, `jump`, `jump_addr` and `pc`, with
`WIDTH = 4`, so `pc` goes from 0 to 15, like your 16-byte RAM.

**Behaviour, on each rising edge, in priority order:**

1. `reset` is 1: `pc` becomes 0.
2. `jump` is 1: `pc` becomes `jump_addr` (your J line).
3. `count_enable` is 1: `pc` goes up by 1 (your CE line), wrapping from 15 to 0.
4. Otherwise `pc` keeps its value.

**What the test does:** resets, checks that `pc` holds with nothing enabled,
counts to 2, jumps to 9, then sets **both** jump (to 3) and count_enable and
expects 3, because jump wins. Then it counts 18 more times and checks the wrap
from 15 back to 0.

**Wrapping is free.** `pc + 1` on 4 wires turns 15 into 0 by itself, because the
fifth bit is dropped. You don't need an `if` for it.

**Common mistakes:**

- Using `=` in `always_ff`. The test may still pass here, but it describes
  something different from a real chip (see the design problem on the Map).
- Writing `if (reset) …; if (jump) …;` as two separate `if`s. Then a jump on the
  same edge as reset wins over reset. Use `else if`.

<details>
<summary>Hint: the skeleton</summary>

```systemverilog
always_ff @(posedge clk)
  if (reset)             pc <= '0;
  else if (___)          pc <= ___;
  else if (count_enable) pc <= ___;
```
</details>

---

## Check yourself

<details>
<summary>1. Why does `always_ff` use `<=` and not `=`?</summary>

Because every flip-flop in a real chip samples its input at the same instant, the
clock edge. `<=` models that: every right-hand side is read before anything
changes. `=` would let later lines see values that earlier lines just changed,
which no real chip does.
</details>

<details>
<summary>2. Is your adder sequential or combinational? How can you tell from the code alone?</summary>

Combinational. It has no `clk`, uses `always_comb` (or `assign`) and `=`, and every
output is set on every path. Nothing is remembered between one input and the next.
</details>

<details>
<summary>3. In the swap example, what would happen with `=` instead of `<=`?</summary>

`a = b;` copies b into a straight away. Then `b = a;` reads the new a, which is
already b. Both end up holding the old b, and the old a is lost.
</details>

<details>
<summary>4. Open `rtl/alu.sv`. Which part is combinational and which is sequential? Why is the result stored in a register?</summary>

The `case` that picks `rs + rt`, `rs - rt` and so on is combinational. The
`always_ff` that copies the answer into `alu_out` when `execute` is 1 is
sequential. The result is stored because the GPU uses it one clock later, in the
UPDATE stage, when it's written into a register. By then the inputs may have
changed.
</details>

## What comes next

You have a register, an ALU and a program counter, which is enough for one
computer that does one pixel at a time. Start here's answer to "too slow" is to
copy the ALU four times and drive all four with one decoder. Steps 2–3 do that:
four pixels in every clock, an ALU that chooses its operation, and registers
picked by number.
