# Rigor checklist

The bar is [nvglow's measurement rules](https://github.com/nevinliang/nvglow/blob/HEAD/docs/measurement.md).
Copy the list you need into your notes and tick it off there.

## A module is done when

- [ ] What it must do was written down before the code.
- [ ] The provided tests pass.
- [ ] Random inputs match a simple Python model, and the random seed is printed.
- [ ] Three bugs were planted on purpose, one at a time, and the tests caught each one.
- [ ] I can explain every line without notes.

## A result counts when

- [ ] The program's output matches the software model.
- [ ] Useful cycles and stalled cycles, each stall with a named cause, add up to the total.
- [ ] The prediction was committed before the run.
- [ ] One command reproduces it, and the report records the settings, seed and commit.
- [ ] Failed runs are reported as failed, never as zero or left out.
- [ ] Runs being compared differ only in the setting under test.
- [ ] It says what it does not show.
