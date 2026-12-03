# Lesson 1 practice. From this folder:
#   make register | make adder | make counter | make (all three)
SIM ?= icarus
TOPLEVEL_LANG = verilog
COMPILE_ARGS += -g2012

TASKS := register adder counter
.PHONY: all $(TASKS)
all: $(TASKS)

$(TASKS):
	-$(MAKE) --no-print-directory sim TASK=$@

ifdef TASK
VERILOG_SOURCES     = $(CURDIR)/$(TASK).sv
COCOTB_TOPLEVEL     = $(TASK)
COCOTB_TEST_MODULES = test_$(TASK)
SIM_BUILD           = sim_build/$(TASK)
include $(shell cocotb-config --makefiles)/Makefile.sim
endif

clean::
	rm -rf sim_build results.xml __pycache__
