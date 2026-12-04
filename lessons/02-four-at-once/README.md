# Four at once: from one ALU to four

Your ball circuit answers for one pixel at a time. Here you'll feed it pixels with
a counter, then do four in every clock. You'll also build the two parts an ALU
needs: a way to choose the sum, and somewhere to keep the numbers.

### `scan.sv`, one pixel per clock

Count through all 256 pixels, then stop.

- On reset, `pixel` becomes 0.
- It goes up by 1 on each clock and stays at 255 when it gets there.
- `done` is 1 while `pixel` is 255.

It's your counter with a place to stop.

### `four.sv`, four pixels per clock

`ball` is finished and answers for one pixel. Place four copies side by side, so
that group 0 gives you pixels 0 to 3, group 1 gives you 4 to 7, and so on.

A `for` loop outside an `always` block places copies of a circuit. This one
places 8 house signs, and each works out its own number:

```systemverilog
for (genvar i = 0; i < 8; i++) begin : house
  logic [7:0] number;             // every copy has its own wires
  assign number = first + i;
  sign u (.number(number), .lit(lit[i]));
end
```

All 8 exist at the same time. Keep the sum on a wire of its own, as here. The
simulator doesn't accept it inside the brackets.

`light[0]` is the first pixel's 8 wires.

### `calc.sv`, choose the sum

`op` says which answer comes out: 0 is `a + b`, 1 is `a - b`, 2 is `a * b` and 3 is
`a & b`, which is AND on each pair of wires.

`case` is a selector with as many inputs as you like:

```systemverilog
always_comb
  case (floor)
    0:       door = lobby;
    1:       door = office;
    default: door = roof;
  endcase
```

### `shelf.sv`, four registers with numbers

- If `write` is 1 on a clock edge, register `write_number` takes `value`.
- `read_value` always shows register `read_number`. Reading needs no clock.

Declare several registers with one name, then pick one by its number:

```systemverilog
logic [7:0] score [10];           // score[0] to score[9], 8 bits each
assign best = score[winner];
```

### `whoami.sv`, the register nobody can change

Four ALUs get the same instructions. They only do different work if each one
knows which it is.

Start from your `shelf.sv`. Now register 3 always reads as `id`, whatever anyone
writes to it. The other three still work as before.

Next is the real one: `rtl/registers.sv` has 16 of these and the same two ideas.
