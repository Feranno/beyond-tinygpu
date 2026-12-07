; Hidden layer: one thread per hidden unit j (64 threads).
;   a[j] = tanh( W1[j] . (E[c0], E[c1], E[c2]) + b1[j] )
; The embedding lookup happens here too: the 3 context letters are at mem[2..4].
; tanh is a table: index = (sum + off) / step, which is never negative.
; Header: 0 off, 1 step, 2-4 context, 8 tanh, 9 E, 10 W1, 11 b1, 12 W2, 13 b2, 14 a, 15 scores.
MUL R0, %blockIdx, %blockDim
ADD R0, R0, %threadIdx      ; j
CONST R1, 24
MUL R2, R0, R1
CONST R3, 10
LDR R3, R3
ADD R2, R2, R3              ; &W1[j][0]
CONST R3, 11
LDR R3, R3
ADD R3, R3, R0
LDR R5, R3                  ; sum = b1[j]
CONST R6, 2                 ; &context[0]
CONST R7, 1
CONST R12, 5
letter:
  LDR R8, R6                ; c = context letter
  CONST R9, 8
  MUL R8, R8, R9
  CONST R9, 9
  LDR R9, R9
  ADD R8, R8, R9            ; &E[c][0]
  CONST R10, 0
  CONST R11, 8
dim:
    LDR R3, R2              ; W1[j][k]
    LDR R4, R8              ; E[c][t]
    MUL R3, R3, R4
    ADD R5, R5, R3          ; sum += W1 * E
    ADD R2, R2, R7
    ADD R8, R8, R7
    ADD R10, R10, R7
    CMP R10, R11
    BRn dim
  ADD R6, R6, R7
  CMP R6, R12
  BRn letter
CONST R3, 0
LDR R3, R3
ADD R5, R5, R3              ; sum + off
CONST R3, 1
LDR R3, R3
DIV R5, R5, R3              ; table index, 0..255
CONST R3, 8
LDR R3, R3
ADD R5, R5, R3
LDR R5, R5                  ; a = tanh[index]
CONST R3, 14
LDR R3, R3
ADD R3, R3, R0
STR R3, R5                  ; a[j]
RET
