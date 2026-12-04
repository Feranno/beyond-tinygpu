// Asks memory for a number and waits.
module ask (
  input  logic       clk,
  input  logic       reset,
  input  logic       start,         // 1 for one clock: ask for this address
  input  logic [7:0] address,
  output logic       valid,         // 1 = we're asking
  output logic [7:0] mem_address,   // what we're asking for
  input  logic       ready          // 1 = memory has answered
);

  // Your code here.

endmodule
