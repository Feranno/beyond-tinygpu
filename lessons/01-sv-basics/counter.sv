// Task 3: a program counter, like your 74LS161.
module counter #(
  parameter int WIDTH = 4
) (
  input  logic             clk,
  input  logic             reset,
  input  logic             count_enable,  // like your "CE" line
  input  logic             jump,          // like your "J" line
  input  logic [WIDTH-1:0] jump_addr,     // from the bus
  output logic [WIDTH-1:0] pc
);

  // TODO: one always_ff block.
  always_ff @(posedge clk) begin
    if (reset) pc <= 0;
    if (jump) pc = jump_addr;
    else if (count_enable) pc <= pc + 1;
  end
endmodule
