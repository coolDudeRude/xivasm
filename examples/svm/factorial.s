; Calculates 8 factorial

include(init.s)

_factorial:
  store n
  IF(n < 1,
    `ret [1]',

    `eval [n - 1]
     call _factorial
     eval [*(--sp) * n]
     ret
  ')

_main:
  push "^5FACTORIAL^3(^18^3) = ^2%s^7"
  push [8]
  call _factorial
  call _printf1s
  ret [EXIT_SUCCESS]
