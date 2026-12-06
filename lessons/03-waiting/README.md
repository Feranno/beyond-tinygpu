# Steps 4–5 · Waiting for memory: circuits that ask, wait any number of clocks, and keep the answer

## Where you are

1. Warm-up: draw with wires. The ball as a fixed circuit.
2. Step 1: registers and logic. Register, adder, program counter.
3. Steps 2–3: four lanes. Four ALUs share one decoder, and each lane has its own registers.
4. **Steps 4–5: waiting for memory** ← you are here.
5. Step 6: one complete core.
6. Step 7: handing out work across two cores.
7. Steps 8–9: shared memory, then your own program draws the ball.

## The problem this step solves

On your breadboard, RAM answered within the same clock step: put an address in
the memory address register, and the byte was on the bus at the next step.

The GPU's memory is on **another chip**. From Start here: memory takes 10 clocks
to answer, and asking and collecting the answer take 3 more, so one trip is 13
clocks. When several lanes ask at once they queue, so a trip can take longer.
**You can't know in advance how long a load will take.**

That breaks the simple rule "do one thing per clock". A circuit that asks for a
number has to:

1. **ask**, and keep asking until memory says it has heard,
2. **wait** any number of clocks, without forgetting what it asked for,
3. **catch** the answer in the single clock it's there, and keep it until it's used.

To do that, the circuit has to remember **what it's doing**: idle, waiting or
done. A circuit that remembers which situation it's in, and has rules for moving
between them, is a **state machine**. Every part of the GPU that touches memory
is one.

Then there's a second problem. All four lanes share one decoder, so they move
from one instruction to the next together. If lane 2's load is slow, the other
three must wait for it. Something has to hold the whole core still until the
**slowest** lane has its number. That's the scheduler.

![Where the load/store unit sits in the GPU](../../docs/img/where-lsu.svg)

## What you'll build

| Task | What it is | Where it goes in the GPU |
|---|---|---|
| `busy.sv` | a 1-bit memory: "I've started and not finished" | the core of every state machine |
| `ask.sv` | asks memory for an address, and holds the question until it's heard | the request half of `rtl/lsu.sv` (load/store unit) |
| `load.sv` | asks, waits, catches the answer and keeps it | `rtl/lsu.sv`, which can also store |
| `steps.sv` | steps through the six stages of an instruction, waiting in one of them | `rtl/scheduler.sv` |

---

## The handshake: `valid` and `ready`

Two circuits that don't share a timetable talk with two wires:

- **`valid`**, from the asker: "I'm asking, and the address on `mem_address` is
  what I want." Once you raise it, keep it **and the address** steady.
- **`ready`**, from memory: "Done. If it was a read, the number is on `mem_data`
  **now**." It's 1 for exactly one clock.

A load that memory takes 3 clocks to answer looks like this, one column per
clock edge:

| Clock | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| `start` (from the core) | 1 | 0 | 0 | 0 | 0 | 0 |
| `valid` (you) | 0 | **1** | 1 | 1 | 1 | 0 |
| `mem_address` (you) | – | 42 | 42 | 42 | 42 | 42 |
| `ready` (memory) | 0 | 0 | 0 | 0 | **1** | 0 |
| `mem_data` (memory) | – | – | – | – | **7** | – |
| `value` (you, in `load.sv`) | – | – | – | – | – | **7** |

At clock 4, memory raises `ready` and the 7 is on `mem_data` for that one clock.
At the edge that ends clock 4, your circuit copies it into `value`, so from
clock 5 `value` is 7. If you look for it one clock later, it's gone.

This same pair of wires is how the fetcher asks program memory for
instructions, and how the memory controller talks to the real memory.

## SystemVerilog you need, explained

### Naming the states: `enum`

```systemverilog
enum logic [1:0] { SHUT, OPENING, OPEN } state;
```

This declares a 2-bit register called `state` and gives its values names:
SHUT = 0, OPENING = 1 and OPEN = 2. The names make the code readable, and the
**Waves** tab shows them instead of numbers.

### Rules for leaving each state: `case` inside `always_ff`

```systemverilog
always_ff @(posedge clk)
  if (reset) state <= SHUT;
  else case (state)
    SHUT:    if (button)  state <= OPENING;
    OPENING: if (at_end)  state <= OPEN;
    OPEN:    if (timeout) state <= SHUT;
  endcase
```

Read it as: "in each state, here's the one thing that moves you on". If no rule
applies, nothing is assigned, so `state` keeps its value. **Waiting takes no
code.** That's how a circuit waits 1 clock or 1,000.

### Outputs from the state

Often an output is simply "am I in this state?":

```systemverilog
assign moving = (state == OPENING);
```

Done this way, the output can never disagree with the state, which removes a
whole class of bugs. Use it for `valid` and `done` in `load.sv`.

### Doing several things at one edge

To set two registers when you leave a state, group them with `begin … end`:

```systemverilog
IDLE: if (start) begin
        mem_address <= address;   // keep my own copy
        state       <= WAITING;
      end
```

### "Any of these wires is 1": `|`

`|busy` ORs all the wires of `busy` together, which gives 1 if any is 1. It's
called a reduction. `&busy` is 1 only if all of them are.

---

## Tasks

### `busy.sv`, remember one thing

**Goal:** `start` is 1 for a single clock. From the next edge on, `busy` is 1,
and it stays 1 until an edge where `finish` is 1. Reset makes it 0.

**What the tests check:**

1. After reset: `busy` is 0.
2. After one clock with `start` = 1: `busy` is 1, and it stays 1 for 4 more
   clocks with `start` back at 0.
3. After `finish` = 1: `busy` is 0, and it stays 0.

**How to think about it:** this is a one-bit register with two ways in, set and
clear. It's the smallest state machine there is (two states: idle and busy).
`start` only lasts one clock, so the register is what remembers it.

<details>
<summary>Hint: the skeleton</summary>

```systemverilog
always_ff @(posedge clk)
  if (reset)       busy <= 0;
  else if (___)    busy <= 0;
  else if (___)    busy <= 1;
```
</details>

### `ask.sv`, ask and keep asking

**Goal:** the asking half of the handshake.

| Port | Meaning |
|---|---|
| `start` (in) | 1 for one clock: please ask for `address` |
| `address` (in) | what to ask for. It can change after that clock |
| `valid` (out) | 1 = I'm asking |
| `mem_address` (out) | the address I'm asking for, steady while `valid` is 1 |
| `ready` (in) | memory has answered |

**Behaviour:**

- When `start` is 1 and you're not already asking: copy `address` into
  `mem_address`, and set `valid` to 1.
- While asking: hold both steady and ignore `start`.
- When `ready` is 1: set `valid` back to 0.

**What the tests check:**

1. After reset `valid` is 0. After `start` with address 42: `valid` is 1 and
   `mem_address` is 42.
2. For 5 clocks, `address` changes to 100, 101 … and `mem_address` must stay 42.
3. After `ready`, `valid` is 0, and the next `start` (address 9) is asked for.
4. A second `start` (address 7) while still waiting must be ignored: `mem_address` stays 42.

**Why you need your own copy of the address:** whoever gave you `address` moves
on straight away. That's test 2. If you wired `mem_address` straight to
`address`, memory would see the address change mid-question. So `mem_address`
must be a register that loads only when you start.

**How to think about it:** `valid` itself is your "am I asking?" state. One
`always_ff`: if not asking and `start`, load the address and raise `valid`;
if asking and `ready`, lower `valid`.

<details>
<summary>Hint: the skeleton</summary>

```systemverilog
always_ff @(posedge clk)
  if (reset) begin
    valid <= 0; mem_address <= 0;
  end else if (!valid) begin
    if (start) begin mem_address <= ___; valid <= ___; end
  end else if (___) valid <= 0;
```
</details>

### `load.sv`, keep what arrives

**Goal:** start from your `ask.sv`. Now also catch the answer and keep it until
someone has used it.

| New port | Meaning |
|---|---|
| `mem_data` (in) | the answer, only during the clock when `ready` is 1 |
| `value` (out) | your copy of the answer |
| `done` (out) | 1 = `value` holds a fresh answer |
| `take` (in) | someone has used `value`, so you can start again |

There are now three situations, so name them:

| State | Outputs | Leave when … | Go to | And also |
|---|---|---|---|---|
| IDLE | `valid` 0, `done` 0 | `start` is 1 | WAITING | copy `address` into `mem_address` |
| WAITING | `valid` 1, `done` 0 | `ready` is 1 | DONE | copy `mem_data` into `value` |
| DONE | `valid` 0, `done` 1 | `take` is 1 | IDLE | |

**What the tests check:**

1. Ask for 42, memory answers 7 after 3 clocks: `value` is 7, `done` is 1 and
   `valid` is 0, and they stay that way for 3 clocks until `take`.
2. After `take`, `done` is 0, and a second load (answer 8) works.
3. Waits of 0, 1, 9, 30 and 2 clocks all work. A wait of 0 means `ready` arrives
   on the very next clock after `start`.

**How to think about it:** declare
`enum logic [1:0] { IDLE, WAITING, DONE } state;`. One `always_ff` with a `case`
on `state`, one rule per row of the table above. Then two `assign`s:
`valid = (state == WAITING)` and `done = (state == DONE)`. Reset `state`,
`mem_address` and `value`.

**Common mistake:** catching `mem_data` a clock late, for example by setting
state to DONE first and copying the data in DONE. By then `mem_data` is gone.
Copy it on the same edge that `ready` is 1.

<details>
<summary>Hint: the skeleton</summary>

```systemverilog
enum logic [1:0] { IDLE, WAITING, DONE } state;

always_ff @(posedge clk)
  if (reset) begin
    state <= IDLE; mem_address <= 0; value <= 0;
  end else case (state)
    IDLE:    if (start) begin mem_address <= address; state <= ___; end
    WAITING: if (ready) begin value <= ___;           state <= ___; end
    DONE:    if (___)   state <= IDLE;
    default: state <= IDLE;
  endcase

assign valid = (state == ___);
assign done  = (state == ___);
```
</details>

**In the GPU:** `rtl/lsu.sv` is this circuit, plus a store path (`STR` raises
`mem_write_valid` instead and waits for `mem_write_ready`). Its states are
IDLE, REQUESTING, WAITING and DONE. Each lane has one, so each thread can load
from its own address.

### `steps.sv`, wait for the slowest

**Goal:** every instruction goes through six stages, one per clock. You met them
in Start here:

| `step` | Stage | What happens |
|---|---|---|
| 0 | FETCH | read the instruction from program memory |
| 1 | DECODE | turn it into control lines |
| 2 | REQUEST | read registers, and start any load or store |
| 3 | **WAIT** | wait until every lane's memory trip is done |
| 4 | EXECUTE | the ALUs calculate |
| 5 | UPDATE | write the result into a register, then go back to 0 |

`busy` has one wire per lane: 1 = this lane is still waiting for memory.

**Behaviour:** `step` goes 0, 1, 2, 3, 4, 5, 0, 1 … one per clock, except that it
stays at 3 while **any** `busy` wire is 1. Reset makes it 0.

**What the tests check:**

1. With `busy` always 0, it goes round 0 to 5 and back, for 14 clocks.
2. At step 3 with `busy` = 1111, it stays at 3 for 5 clocks, then moves to 4 when `busy` is 0.
3. At step 3, `busy` drops one lane at a time (1111, 1110, 1100, 0100, 1000): it
   must stay at 3 until **all** are 0. That's waiting for the slowest.
4. `busy` = 1111 at step 0 must not stop it, because only step 3 waits.

**How to think about it:** a counter, like Step 1, with two exceptions in
priority order. At step 3 with any lane busy, stay. At step 5, go to 0. Use
`|busy` for "any lane busy".

<details>
<summary>Hint: the skeleton</summary>

```systemverilog
always_ff @(posedge clk)
  if (reset)                      step <= 0;
  else if (step == 3 && ___)      step <= 3;
  else if (step == ___)           step <= 0;
  else                            step <= step + 1;
```
</details>

**In the GPU:** `rtl/scheduler.sv` is this circuit with names instead of numbers
(CORE_FETCH … CORE_UPDATE), plus a start (CORE_IDLE), an end (CORE_DONE, when
the program reaches `RET`), and a wait in FETCH too, because program memory is
slow as well.

---

## Check yourself

<details>
<summary>1. Why can't `ask.sv` wire `mem_address` straight to `address`?</summary>

Whoever drives `address` moves on after one clock. Memory needs the address held
steady until it says `ready`, so the circuit keeps its own copy in a register,
loaded only when it starts.
</details>

<details>
<summary>2. Where does "waiting" appear in the code of a state machine?</summary>

Nowhere. If no rule for the current state is true, nothing is assigned and the
state register keeps its value. That's what lets one circuit wait 1 clock or 30.
</details>

<details>
<summary>3. Start here says the first chip's ALU works only 1 clock in 20. Using this lesson, why?</summary>

Each instruction goes through six stages and uses the ALU only in EXECUTE. Most
of the rest is waiting: FETCH waits about 13 clocks for program memory, and WAIT
waits for data memory whenever the instruction is a load or store. The later
steps (keep the program on the chip, overlap instructions, switch to another
warp while one waits) all attack that waiting.
</details>

## Also on the Map for these steps

- In the real LSU, lower `valid` one clock after you raise it instead of
  waiting for `ready`. Three of the 8 tests still pass. Predict which before you
  run them: which tests only look at the first clock of a request?
- In the real scheduler, wait for the first lane only. All 6 tests still pass.
  Write a test in `test/test_scheduler.py` that fails. You need a case where lane
  0 is done but another lane isn't.

## What comes next

You now have every part of a core: registers, ALU, program counter, LSU and
scheduler. Step 6 wires them into `rtl/core.sv`, which runs a real program on 4
lanes. Then Step 7 builds the part that hands groups of threads to two cores.
