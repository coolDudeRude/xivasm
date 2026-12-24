; A simple linked list program

define(HEAP_START, `0')
define(__OVERRIDE_INIT__)
include(init.s)

define(`LL_ADD', `
  call _alloc_node
  mwrite [$alloc_ptr], [$1]
  mwrite [$alloc_ptr + 1], [$head]
  store $head, [$alloc_ptr]
')


_init:
  store $heap_ptr, [HEAP_START]
  store $head, [0]
  ret

_alloc_node:
  store $alloc_ptr, [$heap_ptr]
  store $heap_ptr, [$heap_ptr + 2]
  ret


_main:
  LL_ADD(42)
  LL_ADD(100)
  LL_ADD(2000)
  LL_ADD(2**10)
  LL_ADD(451)

  ; Storing a string...
  push "Hello, world!"
  LL_ADD(*(--sp))

  store current, [$head]

_traverse_loop:
  push [current == 0]
  jif _end_traverse

  store %data, [{current}]
  store %current, [current]
  asis "echo ^5Node^7@^2${current}^7 -> ^3${data}^7"
  store current, [{current + 1}]
  jmp _traverse_loop

_end_traverse:
  ret [0]
