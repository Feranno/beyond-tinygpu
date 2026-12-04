// Gives each free core the next group.
module deal (
  input  logic       clk,
  input  logic       reset,
  input  logic [1:0] free,   // one wire for each core: 1 = give me a group
  output logic [7:0] job0,   // the group core 0 is working on
  output logic [7:0] job1    // the group core 1 is working on
);

  // Your code here.

endmodule
