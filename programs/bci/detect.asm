; Spike detection: one thread per electrode (96 threads), one 20 ms bin (600 samples) per launch.
; A spike is a downward crossing of the threshold: below now, not below one sample ago.
;   below = 1 - (v - threshold + 256) / 256      (the voltage is kept within +-200, so this never divides a negative)
;   count += below * (1 - below_before)
; Header: 0 voltage base, 1 256 - threshold, 2 256, 3 counts base, 4 samples per bin, 5 samples stored per electrode (601).
MUL R0, %blockIdx, %blockDim
ADD R0, R0, %threadIdx      ; electrode c
CONST R1, 5
LDR R1, R1
MUL R2, R0, R1
CONST R1, 0
LDR R1, R1
ADD R2, R2, R1              ; &v[c][0], the last sample of the previous bin
CONST R10, 1
LDR R10, R10                ; 256 - threshold
CONST R11, 2
LDR R11, R11                ; 256
CONST R12, 1
LDR R3, R2
ADD R3, R3, R10
DIV R3, R3, R11
SUB R4, R12, R3             ; below_before
CONST R5, 0                 ; count
CONST R6, 0                 ; sample
CONST R9, 0
CONST R1, 4
LDR R1, R1                  ; 600
loop:
  ADD R2, R2, R12
  LDR R3, R2                ; v
  ADD R3, R3, R10
  DIV R3, R3, R11
  SUB R3, R12, R3           ; below
  SUB R7, R12, R4           ; 1 - below_before
  MUL R7, R7, R3
  ADD R5, R5, R7            ; count += a new crossing
  ADD R4, R3, R9            ; below_before = below  (R9 is 0)
  ADD R6, R6, R12
  CMP R6, R1
  BRn loop
CONST R1, 3
LDR R1, R1
ADD R1, R1, R0
STR R1, R5                  ; counts[c]
RET
