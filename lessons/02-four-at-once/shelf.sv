// Four registers, chosen by number.
module shelf (
  input  logic       clk,
  input  logic       write,          // 1 = store value on this clock edge
  input  logic [1:0] write_number,   // which register to store it in
  input  logic [7:0] value,
  input  logic [1:0] read_number,    // which register to show
  output logic [7:0] read_value
);

  // Your code here.

endmodule
