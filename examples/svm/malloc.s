include(init.s)
include(memory.s)

_main:
  ; Create first block, since there are no blocks allocated
  ; this will be the first block.
  push [2000]
  call _malloc
  store blk0
  push [blk0]
  call _print_block_info

  ; Create a new block with bigger size than the prev one. Since
  ; The prev blk is small and is not free, we allocate a new block.
  push [10000]
  call _malloc
  store blk1
  push [blk1]
  call _print_block_info

  ; Free this block
  push [blk1]
  call _free

  ; Request a new block with size smaller than the prev blk. But since
  ; The prev block is large enough and is free, we get the pointer to
  ; that block.
  push [2000]
  call _malloc
  store blk2
  push [blk2]
  call _print_block_info

  ; Free this block.
  push [blk1]
  call _free
  push [blk0]
  call _free

  ; free the first blk and request the blk of the same size. This will
  ; return us a pointer to the first blk.
  push [2000]
  call _malloc
  store blk3
  push [blk3]
  call _print_block_info

  ; Request for an even larger block, since the last blk is free, but the
  ; size if smaller than the requested size, a new block gets allocated.
  push [100000]
  call _malloc
  store blk4
  push [blk4]
  call _print_block_info
  
  ret [0]

