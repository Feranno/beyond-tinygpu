# Records the ball, every clock, on one core of rtl/gpu.sv with memory at 10 clocks.
#   make                    all six designs
#   make DESIGN=tiny        tiny-gpu's design (every switch off)
#   make DESIGN=divergence  per-thread PCs
#   make DESIGN=cache       per-thread PCs and instruction cache
#   make DESIGN=pipeline    per-thread PCs, cache and fetch-ahead
#   make DESIGN=fetchahead  per-thread PCs and fetch-ahead, no cache
#   make DESIGN=two-warps   two warps, cache, divergence and fetch-ahead
#   make DESIGN=warps WARPS=4 LINES=0 LAT=20   clocks only, with divergence: WARPS warps, LINES cache lines, memory at LAT clocks
#   ... CORES=2 DIV=0                          the same with 2 cores, and DIV=0 for tiny-gpu's follow-thread-0 branches
#   make sweep              the builds modules G1, G2 and G6 compare, written to ball_warps_*.json (then run ../prep_run.py)
#   make DESIGN=tiny LAT=4  memory that answers in 4 clocks instead of 10; writes ball_tiny_lat4.json
SIM ?= icarus
TOPLEVEL_LANG = verilog
DESIGN ?= both
RTL := ../../rtl
TWO_WARPS ?= -Ptrace_top.WARPS=2 -Ptrace_top.ICL=$(ICL) -Ptrace_top.DIV=1 -Ptrace_top.PIPE=1
ICL ?= 32
LAT ?= 10
DESIGNS := tiny divergence cache pipeline fetchahead two-warps
WARPS ?= 1
LINES ?= 0
CORES ?= 1
DIV ?= 1
# warps, cache lines, latency; includes the rows modules G2 and G6 use (the 2-core build G1 quotes is added after them)
comma := ,
SWEEP := 1,0,10 2,0,10 4,0,10 1,32,10 2,32,10 4,32,10 4,0,15 2,32,15 1,0,20 2,0,20 4,0,20 1,32,20 2,32,20 4,32,20

ifeq ($(DESIGN),both)
.PHONY: all sweep
all:
	$(foreach design,$(DESIGNS),$(MAKE) DESIGN=$(design) && ) true
sweep:
	rm -f ball_warps_*.json
	$(foreach s,$(SWEEP),$(MAKE) DESIGN=warps WARPS=$(word 1,$(subst $(comma), ,$(s))) LINES=$(word 2,$(subst $(comma), ,$(s))) LAT=$(word 3,$(subst $(comma), ,$(s))) && ) true
	$(MAKE) DESIGN=warps WARPS=1 LINES=0 LAT=10 CORES=2 DIV=0
else
VERILOG_SOURCES = $(RTL)/gpu_pkg.sv $(filter-out $(RTL)/gpu_pkg.sv,$(wildcard $(RTL)/*.sv)) fixed_memory.sv trace_top.sv
COCOTB_TOPLEVEL     = trace_top
COCOTB_TEST_MODULES = trace
SIM_BUILD           = sim_build/$(DESIGN)$(if $(filter-out 10,$(LAT)),-lat$(LAT))
COMPILE_ARGS += -g2012 -Ptrace_top.LAT=$(LAT)
ifeq ($(filter $(DESIGN),$(DESIGNS) warps),)
$(error Unknown DESIGN=$(DESIGN))
endif
ifeq ($(DESIGN),warps)
COMPILE_ARGS += -Ptrace_top.WARPS=$(WARPS) -Ptrace_top.ICL=$(LINES) -Ptrace_top.DIV=$(DIV) -Ptrace_top.CORES=$(CORES)
SIM_BUILD = sim_build/warps-w$(WARPS)-c$(LINES)-lat$(LAT)-x$(CORES)-d$(DIV)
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
