# Top-level targets.
#   make test                 the 52 unit tests against rtl/
#   make test-alu             one module's tests
#   make test-registers TEST=test_reset_values   only matching tests
#   make test DATA_BITS=16    at another data width
#   make walkthrough          open the step-through at http://localhost:8804
#   make clean
UNITS := alu decoder pc dcr fetcher mem_controller registers lsu scheduler dispatcher core gpu

# Extra parameters per unit test (so tests cover more than the defaults)
PARAMS_registers := THREAD_ID=2
PARAMS_mem_controller := NUM_CONSUMERS=4 NUM_CHANNELS=2
TESTS := $(addprefix test-,$(UNITS))

.PHONY: test walkthrough clean $(TESTS)

test: $(TESTS)

$(TESTS):
	$(MAKE) -C test DUT=$(@:test-%=%) $(if $(DATA_BITS),DATA_BITS=$(DATA_BITS)) PARAMS="$(PARAMS_$(@:test-%=%))" $(if $(TEST),TEST="$(TEST)") $(if $(RTL),RTL="$(RTL)")

walkthrough:
	$(MAKE) -C walkthrough serve

clean:
	rm -rf test/sim_build test/results.xml test/__pycache__ test/*.vcd test/*.fst walkthrough/trace/sim_build walkthrough/trace/results.xml
