# Step 7 · Handing out work: split the threads into groups of four and deal them to two cores

## Where you are

1. Warm-up: draw with wires. The ball as a fixed circuit.
2. Step 1: registers and logic. Register, adder, program counter.
3. Steps 2–3: four lanes. Four ALUs share one decoder, and each lane has its own registers.
4. Steps 4–5: waiting for memory. Circuits that ask, wait and keep the answer.
5. Step 6: one complete core, `rtl/core.sv`.
6. **Step 7: handing out work** ← you are here.
7. Steps 8–9: shared memory, then your own program draws the ball.

## The problem this step solves

One core has 4 lanes, so it runs 4 threads at a time. The ball has 256 pixels,
so 256 threads. Start here's next fix is to **copy the whole machine**: a second
core, with its own decoder and scheduler, so it can be at a different place in
the program. Two cores draw the ball in 5,526 clocks.

But the host (the computer that launches the job) only says one thing: "run 256
threads". Something on the GPU has to:

1. **cut** the threads into groups of 4 (one group per core-load),
2. **work out** how many threads are in each group, because the last one can be short,
3. **hand** the next group to whichever core is free, never the same group twice,
4. **count** finished groups, so it knows when the whole job is done.

That circuit is the **dispatcher**. The four tasks below are those four jobs, one each.

Words you'll meet in `rtl/` and in Start here:

- **Block**: a group of threads that one core runs together. Here a block is 4
  threads, the same as a core's lane count.
- **Block number**: which group a core is working on. The core puts it in R13
  (`%blockIdx`), so each thread can work out its own pixel:
  `R13 × 4 + R15` (Steps 2–3).

![Where the dispatcher sits in the GPU](../../docs/img/where-dispatcher.svg)

## What you'll build

| Task | Job | In `rtl/dispatcher.sv` |
|---|---|---|
| `groups.sv` | how many groups do N threads need? | the total number of blocks |
| `seats.sv` | how many threads are in group g? | `core_thread_count`, with a short last block |
| `finished.sv` | how many groups are finished? | the count that decides `done` |
| `deal.sv` | give each free core the next group | `core_start` and `core_block_id` |

---

## SystemVerilog you need, explained

### Division throws away the remainder

`10 / 4` is 2, not 2.5. The 2 left-over threads are simply lost. To round **up**
instead, add one less than the divisor first: `(10 + 3) / 4` = 13 / 4 = 3.

Dividing by 4 is free in hardware, just like multiplying by 16 was in the
warm-up. It drops the bottom 2 wires.

### Widths again: where the bits go when a sum doesn't fit

`threads` is 8 bits, so it holds 0 to 255. `threads + 3` can be 258, which needs
9 bits. What happens depends on where you put the sum:

```systemverilog
assign count = (threads + 3) / 4;     // fine: worked out at 32 bits, because 3 is 32 bits wide

logic [7:0] padded;
assign padded = threads + 3;          // 255 + 3 = 258 doesn't fit in 8 bits: padded is 2
assign count  = padded / 4;           // so 255 threads gives 0 groups
```

The test checks 253 and 255 threads to catch exactly this. A wire you declare
yourself is only as wide as you say.

### Two `if`s in one `always_ff`: the last one wins

```systemverilog
always_ff @(posedge clk) begin
  if (done[0]) count <= count + 1;
  if (done[1]) count <= count + 1;
end
```

When both are 1, both lines read the **old** `count` (that's what `<=` means) and
both write `count + 1`. The second wins, so two finished groups count as one.
To add two things in one clock, add them in one expression:

```systemverilog
count <= count + done[0] + done[1];   // each done wire is a 0 or 1
```

### `case` on several wires at once

```systemverilog
case (free)          // free is 2 wires: free[1] free[0]
  2'b01: …           // only core 0 is free
  2'b10: …           // only core 1 is free
  2'b11: …           // both
  default: ;         // neither: do nothing
endcase
```

`2'b01` means "2 bits wide, binary 01". Written this way, the case reads like
the truth table it is.

---

## Tasks

### `groups.sv`, how many groups?

**Goal:** `threads` (0 to 255) in groups of 4. Any leftover threads still need a
group. 10 threads make 3 groups, 8 make 2, and 0 make 0.

**What the tests check:**

1. Exact multiples: 0, 4, 8 and 252 threads give 0, 1, 2 and 63.
2. Leftovers: 1, 2, 3, 5, 10, 253 and 255 give 1, 1, 1, 2, 3, 64 and 64.

**How to think about it:** round up with "add 3, then divide by 4", and don't
let the sum lose its top bit (see the widths section above).

<details>
<summary>Hint: nearly the answer</summary>

```systemverilog
assign count = (threads + ___) / 4;
```
</details>

### `seats.sv`, how many in this group?

**Goal:** every group has 4 threads except the last, which has whatever is left.
With 10 threads, groups 0 and 1 have 4, group 2 has 2, and group 3 or later has 0.

| Port | Meaning |
|---|---|
| `threads` (8 bits) | the total |
| `group` (6 bits) | which group, starting at 0 |
| `count` (3 bits, 0 to 4) | threads in that group |

**What the tests check:**

1. Full groups: groups 0 and 1 of 10 threads, and group 1 of 8, give 4.
2. Last groups: group 2 of 10 gives 2, group 0 of 1 gives 1, and group 63 of 255 gives 3.
3. Past the end: group 3 of 10, group 2 of 8, group 0 of 0 and group 60 of 5 give 0.

**How to think about it:** group `g` starts at thread `4 × g`. Call that `first`.
Then there are three cases:

1. `threads <= first`: the group is past the end, so 0.
2. `threads - first >= 4`: a full group, so 4.
3. Otherwise: `threads - first`, the leftovers.

Check case 1 **first**. Otherwise `threads - first` goes negative, wraps round to
a big number, and looks like a full group.

**Common mistake:** `count` is only 3 bits wide, so assigning it `threads - first`
directly keeps the bottom 3 bits. 10 − 0 = 10 = 1010 in binary becomes 010, which
is 2. The cases prevent that.

<details>
<summary>Hint: the skeleton</summary>

```systemverilog
logic [8:0] first;
assign first = group * 4;

always_comb
  if (threads <= first)          count = ___;
  else if (threads - first >= 4) count = ___;
  else                           count = ___;
```
</details>

### `finished.sv`, count them all

**Goal:** `done[0]` is 1 for one clock when core 0 finishes a group, and
`done[1]` does the same for core 1. Count how many groups have finished since
reset. **Both can finish in the same clock.**

**What the tests check:**

1. After reset, 0. Core 0 finishes, then core 1: 2.
2. Both finish in the same clock: 2. Then core 0 again: 3.

**How to think about it:** a register that adds 0, 1 or 2 each clock. Read the
"last one wins" section above before you start. It's exactly the bug test 2 is
there to catch.

<details>
<summary>Hint: the skeleton</summary>

```systemverilog
always_ff @(posedge clk)
  if (reset) count <= 0;
  else       count <= count + ___ + ___;
```
</details>

### `deal.sv`, hand out the next one

**Goal:** when `free[0]` is 1, core 0 gets the next group's number in `job0`. Core 1
works the same way with `free[1]` and `job1`. The first group is 0.

- A core keeps its `job` until it's free again.
- If both are free in the same clock, core 0 gets the next group and core 1 the
  one after it.
- No group is ever handed out twice.

**What the tests check:**

1. Core 0 free four times in a row: `job0` is 0, 1, 2, 3.
2. Core 0 free once, then core 1 free twice: `job0` stays 0, and `job1` is 2.
3. Both free twice: first `job0` = 0 and `job1` = 1, then 2 and 3.
4. 100 clocks with the cores free at random: every handout must be the next number.

**How to think about it:** you need one more register than the outputs, `next`,
which holds the next group nobody has had yet. Each clock:

| `free` | `job0` | `job1` | `next` |
|---|---|---|---|
| 00 | keeps | keeps | keeps |
| 01 | ← `next` | keeps | + 1 |
| 10 | keeps | ← `next` | + 1 |
| 11 | ← `next` | ← `next + 1` | + 2 |

That table is your `case`. Reset `next`, `job0` and `job1` to 0.

<details>
<summary>Hint: the skeleton</summary>

```systemverilog
logic [7:0] next;

always_ff @(posedge clk)
  if (reset) begin next <= 0; job0 <= 0; job1 <= 0; end
  else case (free)
    2'b01: begin job0 <= next; next <= next + 1; end
    2'b10: begin ___ end
    2'b11: begin ___ end
    default: ;
  endcase
```
</details>

---

## Check yourself

<details>
<summary>1. Why does the last group of 255 threads have 3 threads, not 4?</summary>

63 full groups hold 252 threads. 255 − 252 = 3 are left, so group 63 has 3. In the
real GPU, the core is told this (`core_thread_count`) and switches off its fourth
lane, so that lane doesn't draw a pixel that doesn't exist.
</details>

<details>
<summary>2. Why does `deal.sv` need a `next` register at all?</summary>

`job0` and `job1` say what each core is working on now. Neither says which group
is the next unclaimed one, especially after the cores have been free in
different orders. `next` is the dispatcher's own memory of how far through the
job it has got.
</details>

<details>
<summary>3. Start here says two cores draw the ball in 5,526 clocks, but two warps get the same speed with 11,456 fewer gates. What does a second core copy that a warp doesn't?</summary>

A second core copies the ALUs, decoder, fetcher and scheduler. A warp copies
only the registers, and shares ALUs that were sitting idle while the first warp
waited for memory. Cores add arithmetic; warps keep the arithmetic you already
have busy.
</details>

## What comes next

`rtl/dispatcher.sv` is these four circuits working together. It also holds idle
cores in reset (`core_reset`), starts them (`core_start`), and raises `done` when
every group has finished. Then Step 8 makes two cores share one memory, and
Step 9 is the payoff: your own program, assembled and run on your GPU, draws the ball.
