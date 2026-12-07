; Decoder: one thread per output (x and y velocity), once per 20 ms bin.
;   velocity[o] = b[o] + W[o] . counts       (a linear decoder fit in Python)
; Header: 3 counts base, 6 W base, 7 b base, 8 velocity base, 9 electrodes (96).
MUL R0, %blockIdx, %blockDim
ADD R0, R0, %threadIdx      ; o
CONST R1, 9
LDR R1, R1                  ; 96
MUL R2, R0, R1
CONST R3, 6
LDR R3, R3
ADD R2, R2, R3              ; &W[o][0]
CONST R4, 3
LDR R4, R4                  ; &counts[0]
CONST R3, 7
LDR R3, R3
ADD R3, R3, R0
LDR R5, R3                  ; v = b[o]
CONST R6, 0
CONST R7, 1
loop:
  LDR R8, R2
  LDR R9, R4
  MUL R8, R8, R9
  ADD R5, R5, R8            ; v += W[o][c] * count[c]
  ADD R2, R2, R7
  ADD R4, R4, R7
  ADD R6, R6, R7
  CMP R6, R1
  BRn loop
CONST R3, 8
LDR R3, R3
ADD R3, R3, R0
STR R3, R5
RET
