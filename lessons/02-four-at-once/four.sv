// Finished: the brightness of one pixel, from 0 to 255.
module ball (
  input  logic [7:0] pixel,
  output logic [7:0] light
);
  logic [3:0] column, row;
  logic [7:0] distance;
  assign {row, column} = pixel;
  assign distance = (column - 7) * (column - 8) + (row - 7) * (row - 8);
  assign light = distance >= 43 ? 0 : 250 - 5 * distance;
endmodule

// Four pixels at once.
module four (
  input  logic [5:0]      group,   // 0 means pixels 0 to 3, 1 means pixels 4 to 7...
  output logic [3:0][7:0] light    // light[0] is the first pixel of the group
);

  // Your code here.

endmodule
