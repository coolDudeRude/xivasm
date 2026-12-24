; Recursively call a function without returning
; Filling up the database with __vm_return_stack__ entries
; To stop this program, simply type "hlt" into the console.

define(__OVERRIDE_INIT__)
include(init.s)

define(WAIT_TIME, 5)
define(VM_RSP, __vm_return_stack__.pointer)

_init:
  ; Should be release, since debug one might be slow.
  CHECK_PROP(stackvm.buildtype, release, strict, str)
  ; Should have return stack, otherwise exit early.
  CHECK_PROP(stackvm.feature.has_return_stack, TRUE, strict)
  ; Should have a clock, otherwise game might freeze.
  CHECK_PROP(stackvm.feature.has_clock, TRUE, strict)

  ; enable con_notify for fancy ingame counter :^)
  asis "con_notify 1"

  ; Display the program help info.
  asis "echo LOG_INFO(`TO STOP THIS PROGRAM TYPE \"hlt\" INTO THE CONSOLE AND HIT ENTER.')"
  asis "echo LOG_INFO(`THE PROGRAM WILL START AFTER WAIT_TIME seconds.')"

  ; Wait for some time so user can read the info before executing the main function.
  sleep WAIT_TIME
  ret

_main:
  ; Get the value of __vm_return_stack__.pointer
  asis "rpn /vm.rsp /VM_RSP get ="

  ; Print these value to the console
  ; Will flood the console with these messages.
  asis "echo ^1FRAME CNT^7: ${vm.frame !}, ^3RSP^7: ${vm.rsp !}"

  ; Recursively goto _main function
  call _main

  ; Will never reach here anyways...
  ret [0]

