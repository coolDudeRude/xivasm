; StackVM Memory Allocator, a primitive implementation

;# NOTE: include `init.s` this library depends on it.
;#       The user of this library might already had
;#       included `init.s`, there are include guards
;#       in place so this is fine to include again.
include(init.s)

define(NULL, -1)      ;# Since memory can't start from negative integers.
                      ;# FIXME: Find a better value for NULL
define(HEADER_SIZE, 3)

; --------------------------
;     Malloc
; --------------------------
_malloc:
  store size                      ; Store the requested block size
  eval [size <= 0]                ; If the size is zero or below return NULL
  jif _malloc_fail

  push [size]                     ; Look for a free block with the requested
  call _get_free_block            ; size. If found then return the pointer
  store block_ptr                 ; to that block. Otherwise if no free block
  eval [block_ptr != NULL]        ; of the requested size exists, we proceed
  jif _malloc_success             ; forward and create a new block of the
                                  ; requested size.

  push [size]                     ; Allocate a new block
  call _create_new_block
  store block_ptr
  eval [block_ptr == NULL]        ; If allocation failed for some reason.
  jif _malloc_fail                ; Then return NULL

_malloc_success:  ret [block_ptr + HEADER_SIZE]
_blk_not_found:
_malloc_fail:     ret [NULL]


; TODO: Make _get_free_block split blocks which is larger in size.
;       Or join contiguous blocks to create larger blocks.
; Look for a free memory block
_get_free_block:
  store req_size
  store curr, [0] ; FIXME: Use malloc for memory allocation otherwise
                  ;        Shit can break. Since it starts looking from
                  ;        memory address 0.

_search_loop:
  eval [curr >= $mp]          ; If we have reached the edge boundary of the memory
  jif _blk_not_found          ; then there are no free memory blocks available.

  store is_alloc, [{curr}]        ; Get the use status of the current block
  store block_size, [{curr + 1}]  ; Get the block size of the current block

  ; Check if the requirements are met for the block to be reused.
  eval [is_alloc == 0 && block_size >= req_size]
  jif _found_block

  store curr, [{curr + 2}]  ; Get the memory address of the next block.
  jmp _search_loop          ; And continue the search.

_found_block:
  mwrite [curr], [1] ; Header[0] = 1
  ret [curr]

; Create a new block.
_create_new_block:
  store size                            ; Store the required size.
  store block_start, [$mp]              ; Store the start of the new block.
  store $mp, [$mp + size + HEADER_SIZE] ; Compute the start of the next block.
                                        ; And also increment the memory pointer.

  ; Write the block header.
  mwrite [block_start], [1]             ; Header[0] flag indicating if the block is in use.
  mwrite [block_start + 1], [size]      ; Header[1] Stores the size of the block.
  mwrite [block_start + 2], [$mp]       ; Header[2] Stores the start of the next block.
  ret [block_start]                     ; Return the pointer to the block start.

; ---------------------
;       Free
; ---------------------
; Mark the block as free.
_free:
  store ptr
  eval [ptr == NULL || ptr < 0]     ; Return if Null or below zero
  jif _free_done
  mwrite [ptr - HEADER_SIZE], [0]   ; header[0] = 0
_free_done:
  ret


; ----------------------------------
;  Print the Block info the Console
; ----------------------------------
; Takes the pointer from _malloc
_print_block_info:
  store blk_ptr
  eval [blk_ptr == NULL]
  jif _pbi_empty_blk

  store blk_start, [blk_ptr - HEADER_SIZE]

  sprintf %_blk, "BLK@%s", [blk_start]
  sprintf %_free, "INUSE=%s", [{blk_start}]
  sprintf %_size, "SIZE=%s", [{blk_start + 1}]
  sprintf %_next, "NEXT=%s", [{blk_start + 2}]
  asis "echo ${_blk}(${_free}, ${_size}, ${_next})"
_pbi_empty_blk:
  ret

