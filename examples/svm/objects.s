; Use namespaces to mimic OOP
include(init.s)
include(memory.s)

; Creates the Integer object in memory
; The layout of data for an object is
; defined here. For Integer the _self
; pointer points to the value attribute.
.namespace Integer

; Allocate memory block of size 1 to store the integer
init:
new:
  store value
  ; It's an integer so remove the decimal part
  store value, [value - (value % 1)]
  push [1]
  call _malloc
  store _self
  mwrite [_self], [value]
  ret [_self]

; NOTE: if you have many attributes, then create a
;       get namespace and add each attributes name
;       as a label, then retrieve those values from
;       memory as defined in the init layout.
;       For example:
;       .namespace Vector2
;       init:
;       new:
;         store x, y
;         push [2]
;         call _malloc
;         store _self
;         mwrite [_self],     [x] ; x sits at _self  in the mem block
;         mwrite [_self + 1], [y] ; y sits at _self + 1 in the mem block
;                                 ; This is the memory layout
;         ret [_self]
;
;       .namespace get
;       x:
;        store _self
;        mread [_self] ; since _self contains value of x
;        ret
;
;       y:
;        store _self
;        mread [_self + 1] ; since _self + 1 contains value of y
;        ret
;       .endnamespace ; get namespace
;
;       delete:
;       destroy:
;          call _free
;          ret
;       .endnamespace ; Vector2 namespace
;
; Then getting the value is simple as calling
; call Vector2::get::x to get the x value
; call Vector2::get::y to get the y value
;
; Same thing can be done for setting the attributes.

; get the value stored in the memory block
get:
  store _self
  mread [_self]
  ret

; set the value in memory
set:
  store _self, value
  mwrite [_self], [value - (value % 1)]
  ret

; Destroy / delete the Integer object
delete:
destroy:
  call _free
  ret

.endnamespace


_main:
  push [1245151 * 3.14]  ; Push the value
  call Integer::new      ; Create a new integer
  store n                ; Store the reference to local variable

  push [n]               ; Push the reference
  call Integer::get      ; get the value

  ; Format and print the returned value
  sprintf %_out, "Integer(%s)", [*(--sp)]
  asis "echo ${_out !}"

  ; Store new value and update it
  push [n], [200]
  call Integer::set

  ; Get the new value and print it
  push [n]
  call Integer::get
  sprintf %_out, "Integer(%s)", [*(--sp)]
  asis "echo ${_out !}"

  ; Destroy the integer object
  push [n]
  call Integer::destroy

  ret [0]
