; One generation of Conway's Game of Life on a 32 x 32 grid, one thread per cell.
; Memory: rule table at 0..17, padded 34 x 34 input grid at 32.., output base stored at 20.
; No branches: the rule is a table lookup, rule[neighbours + 9 * alive].
MUL R0, %blockIdx, %blockDim
ADD R0, R0, %threadIdx      ; i = this cell, 0..1023
CONST R1, 32
DIV R2, R0, R1              ; row
MUL R3, R2, R1
SUB R3, R0, R3              ; column
CONST R1, 34
MUL R2, R2, R1
ADD R2, R2, R3
CONST R3, 67
ADD R2, R2, R3              ; p = 32 + (row + 1) * 34 + column + 1
LDR R4, R2                  ; alive: 0 or 1
CONST R6, 1
SUB R7, R2, R6
LDR R5, R7                  ; left
ADD R7, R2, R6
LDR R8, R7                  ; right
ADD R5, R5, R8
CONST R6, 33
SUB R7, R2, R6
LDR R8, R7                  ; up-right
ADD R5, R5, R8
ADD R7, R2, R6
LDR R8, R7                  ; down-left
ADD R5, R5, R8
CONST R6, 34
SUB R7, R2, R6
LDR R8, R7                  ; up
ADD R5, R5, R8
ADD R7, R2, R6
LDR R8, R7                  ; down
ADD R5, R5, R8
CONST R6, 35
SUB R7, R2, R6
LDR R8, R7                  ; up-left
ADD R5, R5, R8
ADD R7, R2, R6
LDR R8, R7                  ; down-right
ADD R5, R5, R8              ; neighbours, 0..8
CONST R6, 9
MUL R7, R4, R6
ADD R7, R7, R5
LDR R8, R7                  ; next = rule[neighbours + 9 * alive]
CONST R6, 20
LDR R6, R6
ADD R6, R6, R0
STR R6, R8                  ; out[i] = next
RET
