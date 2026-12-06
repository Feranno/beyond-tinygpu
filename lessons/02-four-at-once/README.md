# Steps 2–3 · Four lanes: one decoder drives four ALUs, and each lane keeps its own registers

## Where you are

1. Warm-up: draw with wires. The ball as a fixed circuit.
2. Step 1: registers and logic. Register, adder, program counter, and `scan.sv` here.
3. **Steps 2–3: four lanes** ← you are here.
4. Steps 4–5: waiting for memory. Circuits that ask, wait and keep the answer.
5. Step 6: one complete core.
6. Step 7: handing out work across two cores.
7. Steps 8–9: shared memory, then your own program draws the ball.

## The problem this step solves

Your Step 1 computer draws one pixel at a time. On the chip in Start here that
takes 123,072 clocks for the ball. Every pixel runs **the same program** on
different numbers, so Start here's first fix is:

> If you built four computers, their four control units would send out the same
> signals. So keep one control unit, copy only the ALU and its registers, and
> wire all four copies to it.

Picture `ADD R1, R2, R3` arriving at one decoder, which sends the same control
lines to four ALUs. Each ALU reads its **own** R2 and R3:

| | Lane 0 | Lane 1 | Lane 2 | Lane 3 |
|---|---|---|---|---|
| R2 | 3 | 10 | 7 | 100 |
| R3 | 4 | 20 | 7 | 50 |
| R1 after ADD | 7 | 30 | 14 | 150 |

Four new words, used from here to the end:

- **Lane**: one ALU plus its own registers. This GPU has 4 lanes per core.
- **Thread**: one run of the program, here one pixel. A lane runs one thread at a time.
- **Decoder**: the circuit that turns a 16-bit instruction into control lines. It
  replaces your two microcode EEPROMs, and there's one per core, shared by all 4 lanes.
- **SIMT** (single instruction, multiple threads): one decoder, many lanes, each
  on its own data.

That leaves two questions, and this lesson answers both:

1. **How do you build 4 copies of a circuit without writing it 4 times?** With a
   `for` loop that places copies (`four.sv`). Then you give the ALU a selector so
   one set of control lines chooses its operation (`calc.sv`).
2. **If all four lanes get identical instructions, how do they ever hold
   different numbers?** Each lane needs registers chosen by number (`shelf.sv`),
   and one register that's different in every lane from the start: its own lane
   number (`whoami.sv`). Then the real `rtl/registers.sv`.

![Where the registers sit in the GPU](../../docs/img/where-registers.svg)

## What you'll build

| Task | What it is | Where it goes in the GPU |
|---|---|---|
| `scan.sv` | a counter that visits pixels 0 to 255, then stops | the idea behind stepping through threads |
| `four.sv` | four copies of the ball circuit, side by side | the core's four lanes (`rtl/core.sv` places 4 ALUs the same way) |
| `calc.sv` | an ALU that chooses +, −, × or AND | the `case` inside `rtl/alu.sv` |
| `shelf.sv` | four registers, written and read by number | the register file, `rtl/registers.sv` |
| `whoami.sv` | the same, but register 3 always holds the lane's number | R13 to R15 in `rtl/registers.sv` |

---

## SystemVerilog you need, explained

### Placing copies with a `for` loop (`genvar`)

```systemverilog
for (genvar i = 0; i < 8; i++) begin : house
  logic [7:0] number;             // every copy gets its own wire called number
  assign number = first + i;
  sign u (.number(number), .lit(lit[i]));
end
```

- This loop **does not run** on the chip. The tools unroll it once, when they
  build the circuit, into 8 copies that all exist side by side, as if you had
  written the block 8 times with `i` = 0, 1, … 7.
- `genvar i` is the loop counter for building. It's a fixed number in each copy,
  not a wire.
- `begin : house` names the block. A name is required, and each copy is called
  `house[0]`, `house[1]` and so on. That's how the **Waves** tab lists them.
- `sign u (...)` places one instance of the module `sign`, called `u`, inside each
  copy.

**Icarus limitation:** put the calculation on a wire of its own, as `number` is
above. If you write `.number(first + i)` inside the brackets, Icarus stops with
"A reference to a wire or reg (`i') is not allowed in a constant expression". The
message is misleading: the code is valid SystemVerilog that this simulator
doesn't support.

### Packed arrays: a bundle of buses

```systemverilog
output logic [3:0][7:0] light   // 4 groups of 8 wires = 32 wires
```

`light[0]` is the first group of 8 wires (bits 7 to 0), `light[1]` the next (bits
15 to 8), and so on. "Packed" means the 32 wires sit next to each other, so the
whole thing can also be treated as one 32-bit number. That's how the test reads it.

### `case`: a selector with many inputs

```systemverilog
always_comb
  case (floor)
    0:       door = lobby;
    1:       door = office;
    default: door = roof;
  endcase
```

This is a multiplexer: `floor` chooses which input reaches `door`. `default`
covers every value you didn't list. Always include it in `always_comb`, so every
path sets the output and no latch is built.

### `&` and `&&` are different

- `a & b` is AND **on each pair of wires**: 12 & 10 is 1100 & 1010 = 1000, which is 8.
- `a && b` is "both are non-zero", and gives a single 0 or 1.

`calc.sv` needs `&`.

### Unpacked arrays: many registers with one name

```systemverilog
logic [7:0] score [10];          // score[0] to score[9], each 8 bits
always_ff @(posedge clk)
  if (save) score[player] <= points;   // write the one that player picks
assign best = score[winner];           // read the one that winner picks
```

- The size **after** the name (`[10]`) is how many registers there are. The size
  **before** it (`[7:0]`) is how wide each one is.
- `score[player]` with a wire as the index builds a selector. Writing builds a
  decoder that enables one register. Reading builds a multiplexer, and needs no
  clock: change `winner` and `best` follows straight away.

This is exactly your breadboard's RAM chip: an address chooses one of 16 bytes.

---

## Tasks

### `scan.sv`, one pixel per clock

**Goal:** count through all 256 pixels, then stop.

| Port | Meaning |
|---|---|
| `pixel` (8 bits) | which pixel to draw now. 0 after reset, up by 1 each clock, then stays at 255 |
| `done` (1 bit) | 1 while `pixel` is 255, otherwise 0 |

**What the tests check:**

1. After reset: `pixel` is 0 and `done` is 0.
2. For 256 clocks it records the pixel you point at, and draws the ball there.
   Missing pixels show as gaps in the picture.
3. After 254 clocks, `done` is still 0. For the next 5 clocks, `pixel` is 255
   and `done` is 1, so it must stop rather than wrap round to 0.

**How to think about it:** this is your Step 1 counter with a stop. `pixel` is a
register (`always_ff`). `done` depends only on `pixel`, so it's combinational: an
`assign` that compares `pixel` with 255.

**Common mistake:** making `done` a register too. Then it turns on one clock
late, and test 3 fails.

<details>
<summary>Hint: the skeleton</summary>

```systemverilog
always_ff @(posedge clk)
  if (reset)              pixel <= 0;
  else if (pixel != ___)  pixel <= pixel + 1;

assign done = (pixel == ___);
```
</details>

### `four.sv`, four pixels per clock

**Goal:** `ball` is already written at the top of the file. It takes one pixel
number (0 to 255) and gives its brightness. Place four copies, so that group 0
gives pixels 0 to 3, group 1 gives pixels 4 to 7, and group 63 gives pixels 252 to 255.

| Port | Meaning |
|---|---|
| `group` (6 bits, 0 to 63) | which four pixels to draw |
| `light[0]` to `light[3]` | the brightness of the group's first to fourth pixel |

**The arithmetic:** in group `g`, copy `i` draws pixel `4 × g + i`. For group 2,
the four copies draw pixels 8, 9, 10 and 11.

**What the test checks:** it sets `group` to every value from 0 to 63 and builds
the full picture from the four outputs of each group.

**How to think about it:** this is the house-sign example with `ball` in place of
`sign`. Inside the loop, declare a wire for this copy's pixel number, `assign` it
`group * 4 + i`, and place one `ball` connected to it and to `light[i]`.

<details>
<summary>Hint: the skeleton</summary>

```systemverilog
for (genvar i = 0; i < 4; i++) begin : lane
  logic [7:0] pixel;
  assign pixel = ___;
  ball u (.pixel(pixel), .light(___));
end
```
</details>

**What you just built:** four lanes. The ball circuit is fixed, but the shape is
the GPU's: copies that share their input (`group`, like the shared decoder) and
each add their own number (`i`, like the lane number you'll meet in `whoami.sv`).

### `calc.sv`, choose the sum

**Goal:** a small ALU. `op` chooses which answer comes out:

| `op` | `answer` |
|---|---|
| 0 | `a + b` |
| 1 | `a - b` |
| 2 | `a * b` |
| 3 | `a & b` (AND on each pair of wires) |

All answers keep only the bottom 8 bits, so 200 + 100 gives 44 (300 − 256) and
3 − 7 gives 252.

**What the tests check:** each operation on six pairs: (7, 3), (3, 7), (200, 100),
(15, 17), (255, 255) and (0, 9).

**How to think about it:** an `always_comb` with a `case` on `op`. Each branch
computes one answer. In hardware, all four calculations happen all the time,
and the `case` only chooses which one reaches `answer`.

<details>
<summary>Hint: the skeleton</summary>

```systemverilog
always_comb
  case (op)
    0:       answer = a + b;
    1:       answer = ___;
    2:       answer = ___;
    default: answer = ___;
  endcase
```
</details>

**In the GPU:** `rtl/alu.sv` has this exact `case`, with ADD, SUB, MUL and DIV.
The decoder sets `alu_op` from the instruction's top 4 bits (the opcode), and
all four lanes' ALUs receive the same `alu_op`.

### `shelf.sv`, four registers with numbers

**Goal:** four 8-bit registers, numbered 0 to 3.

| Port | Meaning |
|---|---|
| `write` | 1 = on this clock edge, store `value` |
| `write_number` | which register to store it in |
| `value` | the number to store |
| `read_number` | which register to show |
| `read_value` | that register's number, straight away, with no clock |

There's no reset: like real register files, these start empty, and the tests
never read a register before writing it.

**What the tests check:**

1. Store 7 in register 1, then read register 1: 7.
2. Store 10, 11, 12 and 13 in registers 0 to 3, then read them in the order 2, 0, 3, 1.
3. Store 50 in register 2, then present 99 with `write = 0`: it must still read 50.

**How to think about it:** declare `logic [7:0] regs [4];`. Writing is sequential
(`always_ff`, an `if (write)`, and the index on the left). Reading is
combinational (`assign`, with the index on the right). Two separate pieces of hardware.

<details>
<summary>Hint: the skeleton</summary>

```systemverilog
logic [7:0] regs [4];

always_ff @(posedge clk)
  if (write) regs[___] <= value;

assign read_value = regs[___];
```
</details>

**Why numbers instead of control lines?** Your breadboard had a pair of lines per
register: AI to load A, AO to put it on the bus. With 16 registers that's 32
lines. Here the decoder sends a 4-bit **number** instead, and the register file
works out which register it means. That's how `ADD R1, R2, R3` fits in 16 bits:
4 bits each for "write R1", "read R2" and "read R3".

### `whoami.sv`, the register nobody can change

**The problem:** every lane gets the same instructions. `CONST R2, 3` puts 3 in
R2 in all four lanes. Lanes that start the same and do the same things stay the
same forever. Something has to differ from the start: the lane's own number.

**Goal:** start from your `shelf.sv`. Now register 3 always reads as `id` (this
lane's number), whatever anyone writes to it. Registers 0 to 2 work as before.

**What the tests check:**

1. With `id = 2`, reading register 3 gives 2, without anything being stored.
2. With `id = 1`, store 99 in register 3, then read it: still 1.
3. With `id = 3`, store 20, 21 and 22 in registers 0 to 2, and 99 in register 3.
   Registers 0 to 2 must still read 20, 21 and 22.

**How to think about it:** change the reading side. When `read_number` is 3,
show `id`. Otherwise show `regs[read_number]`. That's a `? :`. To be strict,
also refuse writes when `write_number` is 3, as the real GPU does.

<details>
<summary>Hint: the skeleton</summary>

```systemverilog
always_ff @(posedge clk)
  if (write && write_number != 3) regs[write_number] <= value;

assign read_value = (read_number == 3) ? ___ : regs[read_number];
```
</details>

**How a program uses it** (from Start here, Step 3): in the real GPU, R15 holds
the lane number (0 to 3), R14 holds the group size (4) and R13 holds the group
number. Every thread works out its own pixel like this:

```
MUL R0, R13, R14      ; group 2, lane 1:  2 × 4 = 8
ADD R0, R0, R15       ;                   8 + 1 = 9  → this thread draws pixel 9
```

That's the same `4 × g + i` you wired in `four.sv`, now done by a program.

---

## Also on the Map for these steps

These have no automatic test. Tick them by hand on the Map.

<details>
<summary>In the GPU's own `rtl/alu.sv`, change `rs - rt` to `rt - rs`. Predict which tests fail.</summary>

Only tests that check a subtraction's answer can notice, because 7 − 3 becomes
3 − 7 = 252. Those are `test_edge_cases` and `test_random`. The other three
(`test_reset_clears_output`, `test_holds_without_execute` and
`test_holds_when_disabled`) check that the output clears or stays still, so
they pass whatever the ALU computes. That shows what a test can and can't catch.
Run `make test-alu` to check, then change it back.
</details>

<details>
<summary>Write the 16 bits of `SUB R4, R4, R5` by hand, then check with the assembler.</summary>

From the ISA table in the main `README.md`: SUB is opcode `0100`, then `rd`, `rs`
and `rt`, 4 bits each. That's 0100 · 0100 · 0100 · 0101, or `4445` in hex. Check it:

```sh
echo "SUB R4, R4, R5" > /tmp/one.asm
python3 asm/assembler.py /tmp/one.asm
```
</details>

<details>
<summary>Design problem: the GPU needs an AND instruction. Which files change?</summary>

Think it through before you open anything: the opcode list (`rtl/gpu_pkg.sv`),
the decoder that turns it into control lines (`rtl/decoder.sv`), the ALU's `case`
and the width of `alu_op` (`rtl/alu.sv`, which has 4 operations in 2 bits, so
there's no room left), the assembler (`asm/assembler.py`), and the tests for each.
Watch the free opcodes: `1010` to `1110` are unused.
</details>

## Check yourself

<details>
<summary>1. A `for (genvar …)` loop with 4 copies: does it take 4 clocks to run?</summary>

No time at all. It doesn't run. It builds 4 circuits that all exist at once and
work at the same moment.
</details>

<details>
<summary>2. The decoder tells every lane to write R1. Does lane 3 overwrite lane 0's answer?</summary>

No. Each lane has its own register file, so there are four registers called R1,
one per lane.
</details>

<details>
<summary>3. In `shelf.sv`, why does writing need a clock and reading not?</summary>

Writing changes what's stored, which flip-flops only do on a clock edge. Reading
is a multiplexer: `read_number` picks which register's wires connect to
`read_value`, and that connection follows its inputs straight away.
</details>

## What comes next

Your lanes can compute and keep numbers. But the ball's pixels have to be
**stored in memory**, and memory is on another chip that takes about 10 clocks to
answer, sometimes more. A circuit that has to wait for an unknown time must
remember that it asked. Steps 4–5 build that.
