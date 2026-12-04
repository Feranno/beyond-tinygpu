# Share the work: many jobs, two workers

One core runs four threads at a time. With more threads than that, and two cores,
something has to split up the work and hand it out.

### `groups.sv`, how many groups?

10 threads in groups of four make 3 groups. 8 threads make 2, and 0 make 0.

`/` divides and throws away the remainder. What do you add first, so that a
leftover thread still gets a group?

### `seats.sv`, how many in this group?

Every group has 4 threads, apart from the last, which has whatever is left. With
10 threads, groups 0 and 1 have 4 and group 2 has 2. Any later group has 0.

### `finished.sv`, count them all

`done[0]` is 1 for one clock when core 0 finishes a group, and `done[1]` does the same
for core 1. Count how many groups have finished since reset.

Both can finish in the same clock.

### `deal.sv`, hand out the next one

When `free[0]` is 1, core 0 gets the next group's number in `job0`. Core 1 works the
same way. The first group is 0.

If both are free in the same clock, core 0 goes first. Two cores must never get
the same group.

Next is the real one. `rtl/dispatcher.sv` is these four circuits working together.
