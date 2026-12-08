// alu.sv: your alu. You write all of it.
// Follow the guide on the left, one part at a time.

module alu (
  input logic [1:0] op,
  input logic [7:0] rs,
  input logic [7:0] rt,
  output logic [7:0] result,
  output logic [2:0] nzp
);
  
  always_comb begin
    case (op)
      2'b00: result = rs + rt;
      2'b01: result = rs - rt;
      2'b10:  result = rs * rt;
      2'b11: result = (rt == 0) ? 8'hFF : rs / rt;
     endcase
  assign nzp = {rs < rt, rs == rt, rs > rt};
  end
endmodule
