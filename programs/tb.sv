// Bench for the whole GPU: loads a program and data, runs one launch, dumps
// memory, and accounts for every core clock by stage. Memory answers `LAT`
// clocks later than the fastest possible (0 = on-chip SRAM).
`timescale 1ns/1ns
// BEYOND: the GPU has the beyond-tiny-gpu switches (solutions/rtl): pass them, and find each
// core under cores[g].u. EXTENDED: at least one switch is on, so the cores are sm.sv.
`ifdef BEYOND
  `define CORE(g) dut.cores[g].u.core_inst
`else
  `define CORE(g) dut.cores[g].core_inst
`endif
module tb;
  import gpu_pkg::*;
  parameter int CORES = 2, LANES = 4, DW = 32, AW = 16, DCH = 4, PCH = 1, LAT = 0, WARPS = 1, ICL = 0, DIV = 0, PIPE = 0;
  localparam int DEPTH = 1 << AW;
  logic clk = 0, reset = 1, start = 0, done, dcr_we = 0;
  logic [DW-1:0] dcr_data = 0;
  logic [PCH-1:0] prv, prr = 0;  logic [PCH-1:0][7:0] pra;  logic [PCH-1:0][15:0] prd = 0;
  logic [DCH-1:0] rv, rr = 0, wv, wr = 0;  logic [DCH-1:0][AW-1:0] ra, wa;  logic [DCH-1:0][DW-1:0] rd = 0, wd;
  logic [15:0] pmem [256];  logic [DW-1:0] dmem [DEPTH];
  int pcnt [PCH], dcnt [DCH];
  longint cyc = 0, st [8], instr = 0, laneinstr = 0, loads = 0, stores = 0, maxcyc = 50000000, mathops = 0, fetches = 0;
  int threads = 0;
  longint cst [CORES][8], cin [CORES], cli [CORES];

  gpu #(.NUM_CORES(CORES), .THREADS_PER_BLOCK(LANES), .DATA_BITS(DW), .DATA_ADDR_BITS(AW),
        .DATA_CHANNELS(DCH), .PROGRAM_CHANNELS(PCH)
`ifdef BEYOND
        , .WARPS(WARPS), .ICACHE_LINES(ICL), .DIVERGE(DIV), .PIPELINE(PIPE)
`endif
        ) dut (
    .clk, .reset, .start, .done, .dcr_write_enable(dcr_we), .dcr_write_data(dcr_data),
    .program_mem_read_valid(prv), .program_mem_read_address(pra), .program_mem_read_ready(prr), .program_mem_read_data(prd),
    .data_mem_read_valid(rv), .data_mem_read_address(ra), .data_mem_read_ready(rr), .data_mem_read_data(rd),
    .data_mem_write_valid(wv), .data_mem_write_address(wa), .data_mem_write_data(wd), .data_mem_write_ready(wr));

  always #5 clk = ~clk;

  always @(negedge clk) begin
    for (int c = 0; c < PCH; c++)
      if (prr[c]) begin prr[c] = 0; pcnt[c] = LAT; end
      else if (prv[c]) begin if (pcnt[c] == 0) begin prr[c] = 1; prd[c] = pmem[pra[c]]; if (start) fetches++; end else pcnt[c]--; end
    for (int c = 0; c < DCH; c++)
      if (rr[c] || wr[c]) begin rr[c] = 0; wr[c] = 0; dcnt[c] = LAT; end
      else if (rv[c] || wv[c]) begin
        if (dcnt[c] == 0) begin
          if (rv[c]) begin rr[c] = 1; rd[c] = dmem[ra[c]]; loads++; end
          else begin wr[c] = 1; dmem[wa[c]] = wd[c]; stores++; end
        end else dcnt[c]--;
      end
  end

  for (genvar g = 0; g < CORES; g++) begin : mon
    // ALU operations done: lanes that ran CMP/ADD/SUB/MUL/DIV this clock (for utilization)
    always @(negedge clk) if (start && !done) begin
`ifdef EXTENDED
      if (`CORE(g).x_any && `CORE(g).x_math)
        for (int l = 0; l < LANES; l++) mathops += `CORE(g).x_en[l];
`else
      if (`CORE(g).core_state == CORE_EXECUTE && `CORE(g).instruction[15:12] >= 2 && `CORE(g).instruction[15:12] <= 6)
        mathops += dut.core_thread_count[g];
`endif
    end
    always @(negedge clk) if (start && !done) begin
      cst[g][`CORE(g).core_state]++;
      if (`CORE(g).core_state == CORE_UPDATE) begin
        cin[g]++; cli[g] += dut.core_thread_count[g];
      end
    end
  end

  // Trace: what core 0's threads did, one line per finished instruction (+trace=FILE +steps=N).
  int tf = 0, steps = 60, seen = 0;
  logic [DW-1:0] t_rs [LANES], t_rt [LANES], t_alu [LANES], t_lsu [LANES];
  for (genvar l = 0; l < LANES; l++) begin : tr
    assign t_rs[l]  = `CORE(0).thread[l].rs_data;
    assign t_rt[l]  = `CORE(0).thread[l].rt_data;
    assign t_alu[l] = `CORE(0).thread[l].alu_out;
    assign t_lsu[l] = `CORE(0).thread[l].lsu_out;
  end
  always @(negedge clk) if (tf != 0 && start && seen < steps && `CORE(0).core_state == CORE_UPDATE) begin
    seen++;
    $fwrite(tf, "%0d %0d %h", cyc, `CORE(0).current_pc, `CORE(0).instruction);
    for (int l = 0; l < LANES; l++) $fwrite(tf, " %h,%h,%h,%h", t_rs[l], t_rt[l], t_alu[l], t_lsu[l]);
    $fwrite(tf, "\n");
  end

  // Stages: every clock, what core 0's warps are doing (+stages=FILE). One line per clock: a letter
  // per warp (I idle, F fetch, D decode, R request, W wait for memory, Q queued for the ALUs,
  // X execute, U update, . done), then 1 if core 0's ALUs did arithmetic that clock.
  int sf = 0;
  function automatic byte stage_letter(core_state_t s, logic queued);
    case (s)
      CORE_IDLE: return "I";  CORE_FETCH: return "F";  CORE_DECODE: return "D";  CORE_REQUEST: return "R";
      CORE_WAIT: return queued ? "Q" : "W";  CORE_EXECUTE: return "X";  CORE_UPDATE: return "U";  default: return ".";
    endcase
  endfunction
  always @(negedge clk) if (sf != 0 && start && !done) begin
`ifdef EXTENDED
    for (int w = 0; w < WARPS; w++) $fwrite(sf, "%c", stage_letter(`CORE(0).warp_state[w], `CORE(0).want_exec[w]));
    $fwrite(sf, "%0d\n", `CORE(0).x_any && `CORE(0).x_math);
`else
    $fwrite(sf, "%c%0d\n", stage_letter(`CORE(0).core_state, 1'b0),
      `CORE(0).core_state == CORE_EXECUTE && `CORE(0).instruction[15:12] >= 2 && `CORE(0).instruction[15:12] <= 6);
`endif
  end

  initial begin
    string p, d, o, tn, sn;
    for (int i = 0; i < DEPTH; i++) dmem[i] = 0;
    for (int i = 0; i < 256; i++) pmem[i] = 16'hF000;
    for (int c = 0; c < PCH; c++) pcnt[c] = LAT;
    for (int c = 0; c < DCH; c++) dcnt[c] = LAT;
    for (int c = 0; c < CORES; c++) begin cin[c] = 0; cli[c] = 0; for (int s = 0; s < 8; s++) cst[c][s] = 0; end
    void'($value$plusargs("prog=%s", p)); void'($value$plusargs("data=%s", d)); void'($value$plusargs("out=%s", o));
    void'($value$plusargs("threads=%d", threads)); void'($value$plusargs("max=%d", maxcyc));
    void'($value$plusargs("steps=%d", steps));
    if ($value$plusargs("trace=%s", tn)) tf = $fopen(tn, "w");
    if ($value$plusargs("stages=%s", sn)) sf = $fopen(sn, "w");
    $readmemh(p, pmem); $readmemh(d, dmem);
    repeat (2) @(negedge clk);
    reset = 0; dcr_we = 1; dcr_data = threads;
    @(negedge clk); dcr_we = 0; start = 1;
    while (!done && cyc < maxcyc) begin @(posedge clk); #1 cyc++; end
    for (int c = 0; c < CORES; c++) begin instr += cin[c]; laneinstr += cli[c]; for (int s = 0; s < 8; s++) st[s] = (c ? st[s] : 0) + cst[c][s]; end
    $display("RESULT done=%0d cycles=%0d instr=%0d laneinstr=%0d loads=%0d stores=%0d idle=%0d fetch=%0d decode=%0d request=%0d wait=%0d execute=%0d update=%0d coredone=%0d mathops=%0d fetches=%0d",
      done, cyc, instr, laneinstr, loads, stores, st[0], st[1], st[2], st[3], st[4], st[5], st[6], st[7], mathops, fetches);
    if (tf != 0) $fclose(tf);
    if (sf != 0) $fclose(sf);
    $writememh(o, dmem);
    $finish;
  end
endmodule
