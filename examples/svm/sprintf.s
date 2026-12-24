; This program is to demonstrate the use of sprintf1s
; who's definition is moved to examples/svm/includes/init.s
include(init.s)

define(PRINT_CVAR, `asis "echo ${$1 !}"')

_main:
  sprintf %_out, "Running VM version %s", [%VM_VERSION]
  PRINT_CVAR(_out)
  sprintf %_out, "Using Libdirectives version %s", [%LIBDIRECTIVES_VERSION]
  PRINT_CVAR(_out)
  ret [0]
