# Records the ball, every clock, on one core of rtl/gpu.sv with memory at 10 clocks.
#   make                    all five designs
#   make DESIGN=tiny        tiny-gpu's design (every switch off)
#   make DESIGN=divergence  per-thread PCs
#   make DESIGN=cache       per-thread PCs and instruction cache
#   make DESIGN=pipeline    per-thread PCs, cache and fetch-ahead
#   make DESIGN=fetchahead  per-thread PCs and fetch-ahead, no cache
#   make DESIGN=two-warps   two warps, cache, divergence and fetch-ahead
#   make DESIGN=tiny LAT=4  memory that answers in 4 clocks instead of 10; writes ball_tiny_lat4.json
SIM ?= icarus
TOPLEVEL_LANG = verilog
DESIGN ?= both
RTL := ../../rtl
TWO_WARPS ?= -Ptrace_top.WARPS=2 -Ptrace_top.ICL=$(ICL) -Ptrace_top.DIV=1 -Ptrace_top.PIPE=1
ICL ?= 32
LAT ?= 10
DESIGNS := tiny divergence cache pipeline fetchahead two-warps

ifeq ($(DESIGN),both)
all:
	$(foreach design,$(DESIGNS),$(MAKE) DESIGN=$(design) && ) true
else
VERILOG_SOURCES = $(RTL)/gpu_pkg.sv $(filter-out $(RTL)/gpu_pkg.sv,$(wildcard $(RTL)/*.sv)) fixed_memory.sv trace_top.sv
COCOTB_TOPLEVEL     = trace_top
COCOTB_TEST_MODULES = trace
SIM_BUILD           = sim_build/$(DESIGN)$(if $(filter-out 10,$(LAT)),-lat$(LAT))
COMPILE_ARGS += -g2012 -Ptrace_top.LAT=$(LAT)
ifeq ($(filter $(DESIGN),$(DESIGNS)),)
$(error Unknown DESIGN=$(DESIGN))
endif
ifeq ($(DESIGN),divergence)
COMPILE_ARGS += -Ptrace_top.DIV=1
endif
ifeq ($(DESIGN),cache)
COMPILE_ARGS += -Ptrace_top.DIV=1 -Ptrace_top.ICL=$(ICL)
endif
ifeq ($(DESIGN),pipeline)
COMPILE_ARGS += -Ptrace_top.DIV=1 -Ptrace_top.ICL=$(ICL) -Ptrace_top.PIPE=1
endif
ifeq ($(DESIGN),fetchahead)
COMPILE_ARGS += -Ptrace_top.DIV=1 -Ptrace_top.PIPE=1
endif
ifeq ($(DESIGN),two-warps)
COMPILE_ARGS += $(TWO_WARPS)
endif
export DESIGN ICL LAT TWO_WARPS
include $(shell cocotb-config --makefiles)/Makefile.sim
endif
