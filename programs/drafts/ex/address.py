# Exercise 1: where does a letter's numbers live?
#
# The model turns each letter into 8 numbers. All 27 rows of 8 sit in one
# table in GPU memory, one row after another, starting at word 512:
#
#   512..519  row for "."    (start or end of a word)
#   520..527  row for "a"
#   528..535  row for "b"
#   ...
#
# First, a guess. Without writing any code: at what word does the row for
# "f" start? Write the number here.
guess_f = None

# Now the code. Symbols are numbered "." = 0, "a" = 1, "b" = 2, ... "z" = 26.
ABC = ".abcdefghijklmnopqrstuvwxyz"

def index(letter):
    # TODO: return the letter's number. Hint: ABC.index(letter).
    pass

def address(letter):
    # TODO: return the word where this letter's row starts. Use index(letter).
    pass

# Check it:  python3 programs/ex/check.py address
