# Draw with wires: your first circuits

A picture is 16 columns by 16 rows. Your circuit is told one pixel's column and
row, and answers with how bright that pixel is. The tests ask it about all 256
pixels and show you what it drew.

There's no clock here. Change the inputs and the output follows, like the adder
on your breadboard.

### `fade.sv`, one line

Column 0 is black, and every column is 16 brighter than the one before.

`assign` connects a wire to a calculation. This one would make `total` follow `a`
and `b`:

```systemverilog
assign total = a + b;
```

### `stripes.sv`, one wire

Odd columns are white (255) and even columns are black.

`column` is four wires. `column[3]` is the leftmost one, worth 8. Which single wire
tells you that a number is odd? To choose between two values:

```systemverilog
assign speed = hurry ? 90 : 30;   // 90 if hurry is 1, otherwise 30
```

### `box.sv`, two conditions

Draw a white box on black. It covers columns 4 to 11 and rows 4 to 11.

`&&` means "and", and `>=` means "at least". When there's more to say than one line
holds, use `always_comb`:

```systemverilog
always_comb
  if (temp >= 30 && sunny) fan = 1;
  else                     fan = 0;
```

### `ball.sv`, the picture your GPU will draw

First work out how far the pixel is from the centre:

(column - 7) × (column - 8) + (row - 7) × (row - 8)

If that's 43 or more, the pixel is black. Otherwise its brightness is 250 minus 5
times the distance.

A module can have wires of its own. Declare one above the line that uses it:

```systemverilog
logic [7:0] distance;
```

### `yours.sv`, no goal picture

Draw anything that uses at least three levels of brightness.
