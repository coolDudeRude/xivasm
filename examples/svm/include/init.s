; Program to setup the vm before running the _main function.

;# Check if CHECK_PROP is defined, if not error out.
m4_ifdef(`CHECK_PROP',,`m4_errprint(`'m4___file__`:'m4___line__`: CHECK_PROP macro is not defined')m4_m4exit(`1')')

define(EXIT_SUCCESS, 0)
define(EXIT_FAILURE, 1)

_start:
  call _vm_env_setup ; Required setup stuff
  call _init  ; Initialize everything before calling main
  call _main  ; Call the main function
  call _exit  ; Check the exit code and hlt program execution

_vm_env_setup:
  store $mp, [0] ; Memory pointer
  ret

ifdef(`__OVERRIDE_INIT__',,
`
; Setup anything you want to be ran before the _main func
_init:
  ret
')

ifdef(`__OVERRIDE_EXIT__',,
`
; Ran after _main returns.
_exit:
  store _return_code

  ; exit gracefully when the exit code is zero.
  eval [_return_code == EXIT_SUCCESS]
  jif _exit_success

  ; Print the exit code to the console.
  ;# The __PARENT__ macro stores the name of the parent
  ;# file that included this header
  push "[^1__PARENT__ exited with exit code %s^7]"
  load _return_code
  call _printf1s

_exit_success:
  hlt
')

ifdef(`__NO_HELPERS__',,
`
; Some helper functions.
_print: ; Print the top item from the dbstack to the console
  dot
  ret

; RPN sprintf1s string formatting.
_sprintf1s:
  asis "rpn dbpop dbpop sprintf1s dbpush"
  ret

; Single line code, faster than 3 separate lines
_printf1s:
  asis "rpn dbpop dbpop sprintf1s dbpush; dot; ret"
')
