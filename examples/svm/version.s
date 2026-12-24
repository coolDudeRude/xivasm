; Print the version of Preprocessor and Assembler
; Used to compile this program.
include(init.s)

_main:
  ; Print the version of assembler
  push "Program created using xivasm __AS_VERSION__"
  call _print

  ; Print the version of preprocessor (GNU m4)
  push "Using GNU m4 __M4_VERSION__ as Preprocessor Frontend"
  call _print

  ret [0]
