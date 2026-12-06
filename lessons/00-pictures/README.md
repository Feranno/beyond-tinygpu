# Warm-up · Draw with wires: your first circuits answer "how bright is this pixel?"

## Where you are

The goal of the whole project, from **Start here** ([Keep the ALUs busy](https://feranno.github.io/build-a-gpu/)):
build a GPU that draws a 16 × 16 picture of a ball as fast as possible. Each of
the 256 pixels needs the same small calculation, and no pixel needs another
pixel's answer. That independence is the reason GPUs exist: many copies of the
same circuit can work on many pixels at once.

The path through the playground:

1. **Warm-up: draw with wires** ← you are here. The ball as a fixed circuit.
2. Step 1: registers and logic. Circuits that remember and count.
3. Steps 2–3: four lanes. Four copies of the ALU share one decoder, and each knows its own number.
4. Steps 4–5: waiting for memory. Circuits that ask, wait and keep the answer.
5. Step 6: one complete core.
6. Step 7: handing out work across two cores.
7. Steps 8–9: shared memory, then your own program draws the ball on your GPU.

In this lesson you build the ball **as a circuit** that computes one pixel's
brightness from its position. Later the GPU computes exactly the same formula,
but as a program that 256 threads run. Writing it once as a plain circuit first
means you'll recognise the arithmetic when the program shows up.

## What you'll learn

- What a `module` is, and how its ports work.
- How to describe a circuit with no clock, using `assign` and `always_comb`.
- How bits and widths work: 4 wires hold 0 to 15, and 8 wires hold 0 to 255.
- How to read a test failure and the picture the playground draws.

You won't need a clock until Step 1.

---

## The idea: a circuit as a lookup from position to brightness

Every file in this lesson has the same three ports:

| Port | Direction | Width | Meaning |
|---|---|---|---|
| `column` | input | 4 bits (0 to 15) | 0 is the left edge, 15 the right |
| `row` | input | 4 bits (0 to 15) | 0 is the top, 15 the bottom |
| `light` | output | 8 bits (0 to 255) | 0 is black, 255 is white |

The test acts like a screen. For each of the 256 pixels, it sets `column` and
`row`, waits a nanosecond for the gates to settle, and reads `light`. Then it
draws two pictures side by side in the **Results** tab: **Yours** and **Goal**.

Think of your breadboard's adder (the 74LS283). You set the DIP switches for A
and B, and the LEDs showed the sum straight away, with no clock pulse. Every
circuit in this lesson works like that. Change the inputs and the output
follows. A circuit like this is **combinational**.

## SystemVerilog you need, explained

### A module is a chip

```systemverilog
module fade (
  input  logic [3:0] column,   // 4 wires in
  input  logic [3:0] row,      // 4 more wires in
  output logic [7:0] light     // 8 wires out
);
  // the inside of the chip goes here
endmodule
```

- `module fade ( ... );` names the chip and lists its pins. `endmodule` closes it.
- `input` and `output` are pin directions, like the pins on a 74-series chip.
- `logic` is the type for any wire or register. It's the only type you'll need.
- `[3:0]` means 4 wires, numbered 3 down to 0. Wire 3 is worth 8, wire 2 is
  worth 4, wire 1 is worth 2 and wire 0 is worth 1. So `[3:0]` holds 0 to 15 and
  `[7:0]` holds 0 to 255.
- `column[0]` is a single wire: the 1s bit. `column[3:2]` is the top two wires.

The ports are already written in every file. You only write the inside.

### `assign`: one output, one formula

```systemverilog
assign total = a + b;
```

This doesn't run once, like a line of Python. It builds an adder whose output is
permanently wired to `total`. Whenever `a` or `b` changes, `total` changes too.
You can only `assign` each wire once, because one wire can't be driven by two
circuits.

Arithmetic you can use: `+`, `-`, `*`, `/`, comparisons (`==`, `!=`, `<`, `<=`,
`>`, `>=`), "and" (`&&`), "or" (`||`) and "not" (`!`).

### `? :`, choose between two values

```systemverilog
assign speed = hurry ? 90 : 30;   // 90 if hurry is 1, otherwise 30
```

This is a **multiplexer** (mux): a switch with two inputs and one output. The
condition before `?` picks which input comes out.

### `always_comb`, when one line isn't enough

```systemverilog
always_comb
  if (temp >= 30 && sunny) fan = 1;
  else                     fan = 0;
```

`always_comb` means "the gates described in here". It's still combinational,
with no clock and no memory, and it lets you use `if`/`else` and several lines.
Inside it, use `=`.

**The rule:** every output must get a value on **every** path through the
`if`s. If you write `if (x) fan = 1;` with no `else`, the simulator must keep
`fan`'s old value when `x` is 0. That means memory, which this kind of circuit
can't have, so you've accidentally built a latch. Always finish with an `else`.

### Wires of your own

You can declare a wire inside the module, give it a value, and use it:

```systemverilog
logic [7:0] distance;                // declare it, above where it's used
assign distance = column + row;      // give it a value
assign light = distance * 2;         // use it
```

### Widths: what happens when numbers don't fit

SystemVerilog works out each calculation as wide as its widest part. A plain
number like `16` counts as 32 bits wide. So `column * 16` is worked out with
32 bits, then cut down to the 8 bits of `light`. That's why `15 * 16 = 240`
fits, but `16 * 16 = 256` would become 0, because only the bottom 8 bits are kept.

### How to read a failure

A failing test says something like:

```
37 of 256 pixels are wrong. The first is column 4, row 0: it should be 64, but it's 0
```

Look at that one pixel. Work out by hand what your code gives for column 4,
row 0, and what it should give. "Not set" means `light` was never given a
value: you forgot an `assign`, or a path through your `if` leaves it empty.

---

## Tasks

### `fade.sv`, brighter from left to right

**Goal:** column 0 is black (0), and every column is 16 brighter than the one
before. Column 1 is 16, column 2 is 32, and column 15 is 240. The row doesn't
matter.

**How to think about it:** you need a formula that turns 0 into 0, 1 into 16 and
15 into 240. That's a single `assign`.

**What the test checks:** all 256 pixels against that rule.

<details>
<summary>Hint 1</summary>

Brightness is 16 times the column. `row` isn't used at all, and that's fine.
</details>

<details>
<summary>Hint 2: nearly the answer</summary>

```systemverilog
assign light = column * ___;
```
</details>

**In hardware:** multiplying by 16 is free. It's the same as shifting the 4
column wires up by 4 places, so it needs no gates at all. `{column, 4'b0000}`
(glue four zero wires under the column) builds exactly the same thing.

### `stripes.sv`, one wire

**Goal:** odd columns (1, 3, 5 …) are white (255), and even columns are black (0).

**How to think about it:** write a few column numbers in binary: 1 = 0001,
2 = 0010, 3 = 0011, 4 = 0100. Which wire is 1 for every odd number and 0 for every
even one? Use that wire as the condition of a `? :`.

**What the test checks:** all 256 pixels.

<details>
<summary>Hint 1</summary>

The 1s wire, `column[0]`, is 1 exactly when the number is odd.
</details>

<details>
<summary>Hint 2: nearly the answer</summary>

```systemverilog
assign light = column[0] ? ___ : ___;
```
</details>

**In hardware:** this costs one mux. No adder, and no comparison. Reading one
bit of a number is often the cheapest test there is.

### `box.sv`, two conditions

**Goal:** a white box on black. The box covers columns 4 to 11 and rows 4 to 11,
both ends included. That's 8 × 8 = 64 white pixels.

**How to think about it:** a pixel is white if four things are all true: column
at least 4, column at most 11, row at least 4, and row at most 11. Join them
with `&&`. It's too long for one tidy line, so use `always_comb` with `if`/`else`.

**Common mistake:** writing `4 <= column <= 11` like in maths. SystemVerilog
reads that as `(4 <= column) <= 11`, which compares a 0 or 1 with 11 and is
always true. Write the two comparisons separately and join them with `&&`.

<details>
<summary>Hint: nearly the answer</summary>

```systemverilog
always_comb
  if (column >= 4 && column <= 11 && ___ && ___) light = 255;
  else                                          light = ___;
```
</details>

### `ball.sv`, the picture your GPU will draw

**Goal:** the shaded ball from the top of Start here. The tests use this rule
for every pixel:

1. `distance = (column - 7) × (column - 8) + (row - 7) × (row - 8)`
2. If `distance` is 43 or more, the pixel is black (0).
3. Otherwise, `light = 250 - 5 × distance`.

**What the formula means:** the centre of a 16-pixel picture is at 7.5, between
pixel 7 and pixel 8. `(column - 7) × (column - 8)` is (column − 7.5)² − 0.25, so
it's the squared horizontal distance from the centre, without needing
fractions. Add the same for rows and you have the squared distance from the
centre (Pythagoras without the square root). Below 43 means within about 6.6
pixels of the centre. At the centre `distance` is 0, so the pixel is 250
(nearly white). Near the edge it's 42, so 250 − 210 = 40 (dim). That makes a
ball that's bright in the middle and darker towards the edge.

Check it by hand for column 8, row 8: (1 × 0) + (1 × 0) = 0, so light is 250.
For column 2, row 7: (−5 × −6) + (0 × −1) = 30, so light is 250 − 150 = 100.

**How to build it:**

1. Declare a wire `logic [7:0] distance;`.
2. `assign` it the formula above.
3. `assign light` with a `? :` that picks 0 or `250 - 5 * distance`.

**"But column − 7 is negative when column is 2!"** Good thing to notice. The
wires don't hold negative numbers: 2 − 7 wraps round to a huge positive number.
But multiplying and adding wrapped numbers, then keeping only the bottom 8 bits,
gives exactly the same bits as the true answer. This is the same two's
complement trick your breadboard used for subtraction. The biggest true
`distance` is 112 (in a corner), which fits in 8 bits, so the result comes out
right.

<details>
<summary>Hint: the skeleton</summary>

```systemverilog
logic [7:0] distance;
assign distance = (column - 7) * (column - 8) + ___;
assign light = distance >= 43 ? ___ : ___;
```
</details>

**In the GPU:** this formula becomes a **kernel**, a short program of about 25
instructions (MUL, SUB, ADD, CMP, branch, store). Each of the 256 pixels runs it as
one **thread**. Start here counts the clocks that program takes on each design
you could build.

### `yours.sv`, no goal picture

**Goal:** draw anything you like that uses at least three levels of brightness.
Some ideas:

- A diagonal gradient: `(column + row) * 8`.
- A ring: the ball, but black where `distance` is under 10.
- A checkerboard in two greys on a black border. `column[0] ^ row[0]` is 1 on
  alternate squares (`^` is XOR), but on its own it gives only two levels, so
  you need a third for the border.

The test checks that every pixel has a value and that there are at least three
different brightness levels. Then it shows your picture.

---

## Check yourself

<details>
<summary>1. Why does none of these circuits need a clock?</summary>

None of them has to remember anything. The output depends only on the current
`column` and `row`, so it can follow them straight away, like the adder on your
breadboard. A clock is only needed when a circuit has to keep a value from one
moment to the next.
</details>

<details>
<summary>2. What goes wrong if you write `if (column[0]) light = 255;` inside `always_comb` with no `else`?</summary>

When `column[0]` is 0, nothing sets `light`, so it has to keep its last value.
That needs memory, which a combinational circuit can't have, so the tools build
a latch, which is almost always a bug. Always set every output on every path.
</details>

<details>
<summary>3. `fade` multiplies by 16. Why does that cost no gates?</summary>

Multiplying by 16 shifts the bits up four places. In hardware that's only a
change in which wire goes where: the column wires connect to `light[7:4]`, and
`light[3:0]` connect to 0.
</details>

## What comes next

These circuits answer for one pixel, the one whose position you give them.
Something still has to step through all 256 positions, and that needs a circuit
that **remembers** where it is. Step 1 adds the clock: registers, an adder for
your ALU and a counter.
