// Four registers. The last one says which ALU this is.
module whoami (
  input  logic       clk,
  input  logic [7:0] id,             // this ALU's number
  input  logic       write,
  input  logic [1:0] write_number,
  input  logic [7:0] value,
  input  logic [1:0] read_number,
  output logic [7:0] read_value
);

  // Your code here.

endmodule
