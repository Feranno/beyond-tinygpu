# Lesson 1: SystemVerilog through your 8-bit computer

You already built a computer out of chips and wires. SystemVerilog is just a
way to *write down* that breadboard as text, so a program can simulate it
(and, later, a tool can turn it into a real chip or FPGA).

## 1. The one idea that matters most

**SystemVerilog describes hardware, not steps.** In Python, line 2 runs after
line 1. In SystemVerilog, every line describes a chip or a wire that exists
*all the time*, all at once, like everything on your breadboard. Nothing "runs".
Signals just change, and everything connected to them reacts.

If you keep asking "what chips and wires does this line make?", you will never
be confused by SystemVerilog.

## 2. Your breadboard, translated

| On your breadboard | In SystemVerilog |
|---|---|
| A chip with pins | a `module` with ports |
| 8 wires of the bus | `logic [7:0] bus;` |
| A wire that's high or low | `logic x;` holding `0` or `1` |
| A floating wire / tri-state output | `z` (high-impedance) |
| A wire you can't be sure of (just powered on) | `x` (unknown) |
| 74LS283 adder, logic gates | `assign` or `always_comb` (combinational logic) |
| 74LS173 register, flip-flops | `always_ff @(posedge clk)` (sequential logic) |
| The clock module | a `clk` input, toggled by the testbench |
| Control word (AI, AO, RI, CE, J...) | 1-bit control inputs like `load`, `enable` |
| Microcode EEPROM | a decoder (ours is `rtl/decoder.sv`) |
| Placing a chip and wiring it up | instantiating a module |
| DIP switches and LEDs to test it | a cocotb test in Python |

## 3. A module is a chip

Here is your A register (a 74LS173 pair: load enable, 8 data in, 8 data out):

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

Read it as hardware: 8 flip-flops. On every rising clock edge, if `load` is
high, they copy `d`. Otherwise they keep their value. That's exactly the '173.

- `input` / `output` are pin directions.
- `logic [7:0]` is an 8-bit bus. Bit 7 is the left (most significant) one.
  `q[0]` is one wire, `q[3:0]` is the low four wires.
- `logic` is the only type you need for signals. (Old Verilog had `wire` and
  `reg`, which confuses everyone. `logic` replaces both.)

## 4. Two kinds of hardware: combinational and sequential

**Combinational** (your adder, gates): the output is a function of the inputs
*right now*. Change an input and the output changes a moment later. No clock.

```systemverilog
assign sum = a + b;           // one line: an 8-bit adder chip

always_comb begin              // several lines: still just gates
  if (subtract) result = a - b;
  else          result = a + b;
end
```

**Sequential** (your registers, program counter): the output only changes on
the clock edge. This is memory: it *remembers* between edges.

```systemverilog
always_ff @(posedge clk) begin
  if (reset)     count <= 0;
  else if (ce)   count <= count + 1;   // your "CE" counter enable
end
```

Rules that keep you out of trouble:

| | Combinational | Sequential |
|---|---|---|
| Block | `assign` or `always_comb` | `always_ff @(posedge clk)` |
| Assignment | `=` | `<=` |
| Must... | give every output a value on every path (or you accidentally build a latch) | handle `reset` so nothing starts as `x` |

### Why `<=` in `always_ff`?

On your breadboard, when the clock rises, *every* register samples the bus at
the same instant. `<=` means exactly that: "compute all the right-hand sides
first, then update everything together". So this swaps two registers, just
like it would in real hardware:

```systemverilog
always_ff @(posedge clk) begin
  a <= b;
  b <= a;     // uses the OLD a, not the one assigned above
end
```

## 5. Parameters: a chip you can resize

Your registers were 8 bits because the chips were. In SystemVerilog the width
can be a knob:

```systemverilog
module register #(parameter int WIDTH = 8) (
  input  logic             clk,
  input  logic [WIDTH-1:0] d,
  output logic [WIDTH-1:0] q
);
```

That's how this GPU can be 8-bit by default but rebuilt as 16-bit with one
setting. Two handy literals that work at any width: `'0` (all zeros) and `'1`
(all ones).

## 6. Wiring chips together: instantiation

```systemverilog
a_register reg_a (       // chip type, then the name of this copy
  .clk  (clk),           // .pin (wire it connects to)
  .load (ai),
  .d    (bus),
  .q    (a_out)
);
```

You can place as many copies as you like. A GPU core is literally "the same
ALU, placed 4 times", and that's how we'll build it.

## 7. Testing: cocotb is your DIP switches and LEDs

You used to set switches, pulse the clock and look at LEDs. A cocotb test does
the same in Python:

```python
dut.load.value = 1          # flip a switch
dut.d.value = 42
await RisingEdge(dut.clk)   # pulse the clock
await ReadOnly()            # let everything settle, then look
assert dut.q.value == 42    # check the LEDs
```

`dut` ("device under test") is your module. Every port is a field on it.

---

## Practice

Three small chips from your 8-bit computer. Each `.sv` file in this folder has
its ports already written. You write the inside. Run from this folder:

```sh
make register   # task 1
make adder      # task 2
make counter    # task 3
make            # all three
```

Each test fails until your chip is right. Read the test file too. Learning to
read a test is half of lesson 2.

### Task 1: `register.sv`, your A register

Ports: `clk`, `reset`, `load`, `d`, `q`, with a `WIDTH` parameter.
- On reset, `q` becomes 0.
- On a clock edge with `load` high, `q` takes `d`.
- Otherwise `q` keeps its value.

### Task 2: `adder.sv`, your ALU

Ports: `a`, `b`, `subtract`, `result`, `carry`. Combinational only, no clock.
- `subtract = 0`: `result = a + b`
- `subtract = 1`: `result = a - b`
- `carry` is the bit that falls off the top (the carry out of an add, like your
  carry flag).

Your breadboard ALU did subtraction by inverting B and setting carry-in to 1
(two's complement). Try writing it that way instead of using `-`. Hint: a
`WIDTH+1`-bit sum gives you the carry for free:
`{carry, result} = a + b_maybe_inverted + carry_in;`
(`{x, y}` glues signals together, top bits first.)

### Task 3: `counter.sv`, your program counter

Ports: `clk`, `reset`, `count_enable`, `jump`, `jump_addr`, `pc`.
- On reset, `pc` becomes 0.
- If `jump` is high on a clock edge, `pc` takes `jump_addr` (your "J" line).
- Else if `count_enable` is high, `pc` goes up by 1 (your "CE" line), and wraps
  from all-ones back to 0.
- Jump wins if both are high.

## Check your understanding

Answer these in the project thread (a sentence each is plenty):

1. In your own words, why does `always_ff` use `<=` and not `=`?
2. Is your adder in task 2 sequential or combinational? How can you tell from the code alone?
3. In the swap example in section 4, what would happen with `=` instead of `<=`?
4. Look at `rtl/alu.sv` in this repo. Which part is combinational and which part is sequential? Why do you think the result is stored in a register?
