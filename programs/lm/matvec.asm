; y = W x for a 16 x 16 matrix: the step every transformer layer repeats.
; One thread per output row. Memory: mem[0] = 16 (size), x at 16..31, W at 64.. (row-major),
; mem[2] = where y goes. Weights and inputs are signed integers (fixed point).
MUL R0, %blockIdx, %blockDim
ADD R0, R0, %threadIdx      ; row i
CONST R1, 0
LDR R1, R1                  ; n = 16
MUL R2, R0, R1
CONST R3, 64
ADD R2, R2, R3              ; &W[i][0]
CONST R4, 16                ; &x[0]
CONST R5, 0                 ; sum
CONST R6, 0                 ; k
CONST R7, 1
loop:
  LDR R8, R2                ; W[i][k]
  LDR R9, R4                ; x[k]
  MUL R8, R8, R9
  ADD R5, R5, R8            ; sum += W[i][k] * x[k]
  ADD R2, R2, R7
  ADD R4, R4, R7
  ADD R6, R6, R7
  CMP R6, R1
  BRn loop                  ; every thread loops 16 times, so they stay together
CONST R3, 2
LDR R3, R3
ADD R3, R3, R0
STR R3, R5                  ; y[i] = sum
RET
