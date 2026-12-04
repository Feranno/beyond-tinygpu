// Asks memory for a number and keeps the answer.
module load (
  input  logic       clk,
  input  logic       reset,
  input  logic       start,
  input  logic [7:0] address,
  output logic       valid,
  output logic [7:0] mem_address,
  input  logic       ready,
  input  logic [7:0] mem_data,      // the answer, only while ready is 1
  output logic [7:0] value,         // your copy of it
  output logic       done,          // 1 = value is here
  input  logic       take           // 1 = someone has used it
);

  // Your code here.

endmodule
