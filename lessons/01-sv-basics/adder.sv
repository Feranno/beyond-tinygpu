// Task 2: an adder/subtractor, like your ALU (74LS283s plus XOR gates).
// Combinational: no clock.
module adder #(
  parameter int WIDTH = 8
) (
  input  logic [WIDTH-1:0] a,
  input  logic [WIDTH-1:0] b,
  input  logic             subtract,  // like your "SU" control line
  output logic [WIDTH-1:0] result,
  output logic             carry       // carry out of the top bit
);

  // TODO: an always_comb block (or assign statements).
  // assign sum = a + b;
  
  logic [WIDTH-1:0] b_inv;
  assign b_inv = ~b;
 
  always_comb begin
    if (subtract) {carry, result} = a + b_inv + 1;
    else          {carry, result} = a + b;
  end

endmodule
