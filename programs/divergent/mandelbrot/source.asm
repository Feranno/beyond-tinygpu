; mandelbrot with a real early exit (BRz out): each pixel stops when it escapes.
; Lines before `loop:` are the saved mandelbrot's, unchanged. Needs DIVERGE: on tiny-gpu every lane follows thread 0.
MUL R0, %blockIdx, %blockDim
ADD R0, R0, %threadIdx
CONST R1, 72
DIV R2, R0, R1
MUL R3, R2, R1
SUB R3, R0, R3
CONST R4, 200
ADD R4, R4, R2
LDR R4, R4
CONST R5, 0
LDR R5, R5
ADD R5, R5, R3
LDR R5, R5
CONST R2, 1
LDR R2, R2
ADD R0, R0, R2
CONST R6, 0
CONST R7, 0
CONST R8, 1
CONST R9, 0
CONST R10, 24
CONST R1, 2
LDR R1, R1
CONST R11, 3
LDR R11, R11
loop:
  MUL R2, R6, R6        ; a = zr*zr
  MUL R3, R7, R7        ; b = zi*zi
  MUL R7, R7, R6        ; c = zr*zi
  ADD R7, R7, R7        ; 2c
  SUB R6, R2, R3        ; a - b
  ADD R2, R2, R3        ; a + b
  CONST R3, 4
  LDR R3, R3            ; 4 * 4096 * 4096
  SUB R2, R2, R3
  DIV R2, R2, R11       ; 1 while |z| <= 2, 0 once it has escaped
  CONST R3, 0
  CMP R2, R3
  BRz out               ; escaped: this pixel stops now; the others keep going
  ADD R9, R9, R2        ; count += 1
  ADD R6, R6, R11
  DIV R6, R6, R1
  ADD R6, R6, R5        ; zr = (a - b) / 4096 + cr
  ADD R7, R7, R11
  DIV R7, R7, R1
  ADD R7, R7, R4        ; zi = 2c / 4096 + ci
  CONST R2, 1
  SUB R10, R10, R2
  CMP R10, R2
  BRzp loop             ; at most 24 rounds
out:
  STR R0, R9
  RET
