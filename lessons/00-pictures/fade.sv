// Black on the left, brighter towards the right.
module fade (
  input  logic [3:0] column,   // 0 is the left edge, 15 the right
  input  logic [3:0] row,      // 0 is the top, 15 the bottom
  output logic [7:0] light     // 0 is black, 255 is white
);

  // Your code here.

endmodule
