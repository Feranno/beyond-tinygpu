# Records the ball, every clock, on one core of rtl/gpu.sv with memory at 10 clocks.
#   make                 both designs: ball_tiny.json and ball_two_warps.json
#   make DESIGN=tiny     tiny-gpu's design (every switch off)
#   make DESIGN=two-warps   the two-warps build (two warps, instruction cache, divergence, fetch-ahead)
SIM ?= icarus
TOPLEVEL_LANG = verilog
DESIGN ?= both
RTL := $(abspath ../../rtl)
TWO_WARPS ?= -Ptrace_top.WARPS=2 -Ptrace_top.ICL=$(ICL) -Ptrace_top.DIV=1 -Ptrace_top.PIPE=1
ICL ?= 32

ifeq ($(DESIGN),both)
all:
	$(MAKE) DESIGN=tiny
	$(MAKE) DESIGN=two-warps
else
VERILOG_SOURCES = $(RTL)/gpu_pkg.sv $(filter-out $(RTL)/gpu_pkg.sv,$(wildcard $(RTL)/*.sv)) $(CURDIR)/fixed_memory.sv $(CURDIR)/trace_top.sv
COCOTB_TOPLEVEL     = trace_top
COCOTB_TEST_MODULES = trace
SIM_BUILD           = sim_build/$(DESIGN)
COMPILE_ARGS += -g2012
ifeq ($(DESIGN),two-warps)
COMPILE_ARGS += $(TWO_WARPS)
endif
export DESIGN
include $(shell cocotb-config --makefiles)/Makefile.sim
endif
