// Goes round the six steps of an instruction.
module steps (
  input  logic       clk,
  input  logic       reset,
  input  logic [3:0] busy,   // one wire for each ALU: 1 = still waiting for memory
  output logic [2:0] step    // 0 to 5
);

  // Your code here.

endmodule
