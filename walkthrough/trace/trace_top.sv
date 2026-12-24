// One core of rtl/gpu.sv, as on the Tiny Tapeout chip, on memory that answers every request in
// LAT clocks, 10 unless overridden (fixed_memory.sv). The switches pick the design: all off is tiny-gpu's design (the
// tinygpu build); WARPS=2 ICL=32 DIV=1 PIPE=1 is beyond-tinygpu's two-warps build. CORES copies the core; they share
// the one program-memory channel.
// `cycles` counts from the clock `start` is seen to the clock `done` rises.
module trace_top #(parameter int WARPS = 1, ICL = 0, DIV = 0, PIPE = 0, LAT = 10, CORES = 1) (
  input  logic        clk,
  input  logic        reset,
  input  logic        start,
  output logic        done,
  input  logic        dcr_write_enable,
  input  logic [7:0]  dcr_write_data,
  output logic [15:0] cycles
);
  logic       pv, pr;  logic [7:0] pa;  logic [15:0] pd;
  logic [3:0] rv, rr, wv, wr;  logic [3:0][7:0] ra, rd, wa, wd;

  gpu #(.NUM_CORES(CORES), .THREADS_PER_BLOCK(4), .DATA_BITS(8), .DATA_ADDR_BITS(8), .DATA_CHANNELS(4), .PROGRAM_CHANNELS(1),
        .WARPS(WARPS), .ICACHE_LINES(ICL), .DIVERGE(DIV), .PIPELINE(PIPE)) gpu_inst (
    .clk, .reset, .start, .done, .dcr_write_enable, .dcr_write_data,
    .program_mem_read_valid (pv), .program_mem_read_address (pa), .program_mem_read_ready (pr), .program_mem_read_data (pd),
    .data_mem_read_valid (rv), .data_mem_read_address (ra), .data_mem_read_ready (rr), .data_mem_read_data (rd),
    .data_mem_write_valid (wv), .data_mem_write_address (wa), .data_mem_write_data (wd), .data_mem_write_ready (wr));

  fixed_memory #(.LAT(LAT)) mem (.clk, .reset,
    .prog_read_valid (pv), .prog_read_address (pa), .prog_read_ready (pr), .prog_read_data (pd),
    .data_read_valid (rv), .data_read_address (ra), .data_read_ready (rr), .data_read_data (rd),
    .data_write_valid (wv), .data_write_address (wa), .data_write_data (wd), .data_write_ready (wr));

  logic running;
  always_ff @(posedge clk) begin
    if (reset) begin running <= 0; cycles <= 0; end
    else if (start && !running && !done) begin running <= 1; cycles <= 1; end
    else if (running && !done) cycles <= cycles + 1;
  end
endmodule
