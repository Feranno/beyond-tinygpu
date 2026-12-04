# Wait for an answer: circuits that remember what they're doing

Memory is on another chip. You ask for a number and it arrives later, but you
don't know how much later. So your circuit has to remember that it asked.

### `busy.sv`, remember one thing

`start` is 1 for a single clock. From then on `busy` is 1, until a clock when
`finish` is 1. Reset makes it 0.

It's a register of one bit.

### `ask.sv`, ask and keep asking

- When `start` is 1, take `address` and put it on `mem_address`. Set `valid` to 1,
  which tells the memory you're asking.
- Hold both steady until `ready` is 1. Then `valid` goes back to 0.
- While you're waiting, ignore `start`.

`address` can change after the first clock, so you need a copy of your own.

### `load.sv`, keep what arrives

Start from your `ask.sv`. On the clock when `ready` is 1, the number is on
`mem_data`, and it's gone one clock later.

- Keep it in `value`, and set `done` to 1.
- Stay like that until `take` is 1. Then `done` goes to 0 and you can start again.

There are now three situations: idle, waiting and done. Give them names, and write
a rule for leaving each one. Here's a door that does that:

```systemverilog
enum logic [1:0] { SHUT, OPENING, OPEN } state;

always_ff @(posedge clk)
  if (reset) state <= SHUT;
  else case (state)
    SHUT:    if (button)  state <= OPENING;
    OPENING: if (at_end)  state <= OPEN;
    OPEN:    if (timeout) state <= SHUT;
  endcase
```

If no rule applies, `state` keeps its value. Waiting takes no code.

### `steps.sv`, wait for the slowest

An instruction takes six steps, numbered 0 to 5. After 5 comes 0 again. Each step
lasts one clock, except step 3. That one lasts until all four `busy` wires are 0.

To ask whether any of four wires is 1, write `|busy`.

Next are the real ones. `rtl/lsu.sv` is your `load.sv` that can also store, and
`rtl/scheduler.sv` is your `steps.sv` that knows when to start and stop.
