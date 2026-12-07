; Output layer: one thread per letter i (27 threads).
;   score[i] = W2[i] . a + b2[i]
MUL R0, %blockIdx, %blockDim
ADD R0, R0, %threadIdx      ; i
CONST R1, 64
MUL R2, R0, R1
CONST R3, 12
LDR R3, R3
ADD R2, R2, R3              ; &W2[i][0]
CONST R4, 14
LDR R4, R4                  ; &a[0]
CONST R3, 13
LDR R3, R3
ADD R3, R3, R0
LDR R5, R3                  ; score = b2[i]
CONST R6, 0
CONST R7, 1
loop:
  LDR R8, R2                ; W2[i][j]
  LDR R9, R4                ; a[j]
  MUL R8, R8, R9
  ADD R5, R5, R8
  ADD R2, R2, R7
  ADD R4, R4, R7
  ADD R6, R6, R7
  CMP R6, R1
  BRn loop
CONST R3, 15
LDR R3, R3
ADD R3, R3, R0
STR R3, R5                  ; score[i]
RET
