// Task 1: an 8-bit register with load enable, like your A register (74LS173s).
module register #(
  parameter int WIDTH = 8
) (
  input  logic             clk,
  input  logic             reset,
  input  logic             load,    // like your "AI" control line
  input  logic [WIDTH-1:0] d,       // from the bus
  output logic [WIDTH-1:0] q
);

  // TODO: one always_ff block.
  always_ff @(posedge clk) begin
    if (reset) q <= 0;
    else if (load) q <= d;
  end 
endmodule
