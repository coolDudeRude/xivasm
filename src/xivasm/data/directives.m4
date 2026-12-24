m4_divert(-1)
# This file provides the necessary directives for xivasm
# With some quality of life features

# Track the include depth
m4_define(__INCLUDE_DEPTH__, 0)

# Constant variables
m4_define(__xiv_uppers, `ABCDEFGHIJKLMNOPQRESTUVWXYZ')
m4_define(__xiv_lowers, `abcdefghijklmnopqrestuvwxyz')

# Helper function to increment or decrement a value (int) of a macro.
m4_define(`INCREMENT', `m4_define(`$1', m4_eval($1 + 1))')
m4_define(`DECREMENT', `m4_define(`$1', m4_eval($1 - 1))')

# Convert text to upper or lowercase.
m4_define(`UPPERCASE', `m4_translit(`$1', __xiv_lowers, __xiv_uppers)')
m4_define(`LOWERCASE', `m4_translit(`$1', __xiv_uppers, __xiv_lowers)')

# Define macros
m4_define(`define', `m4_define($@)')

# Include files from the cwd or include paths.

m4_define(`_INC_GUARD', `__'UPPERCASE(m4_translit(`$1', `.', `_'))`_H__')
m4_define(`include', `m4_ifdef(_INC_GUARD(`$1'),,`m4_dnl
m4_define(_INC_GUARD(`$1'), `1')m4_dnl
m4_define(`__PARENT__', m4___file__)m4_dnl
INCREMENT(`__INCLUDE_DEPTH__')m4_dnl
m4_builtin(`include', `$1')m4_dnl
m4_undefine(`__PARENT__')m4_dnl
DECREMENT(`__INCLUDE_DEPTH__')m4_dnl
')')

# Test if a macro is defined.
m4_define(`ifdef', `m4_ifdef($@)')

# Test Include Depth
m4_define(`IFDEPTH', `m4_ifelse(__INCLUDE_DEPTH__, $1, `$2', `$3')')

# ifelse
m4_define(ifelse, `m4_ifelse($@)')

m4_define(__FILE__, `m4___file__')
m4_define(__LINE__, `m4___line__')

# Helper macros for formatting the strings for logging
define(LOG_INFO, `[^2INFO^7] ^3$1^7')
define(LOG_DEBUG, `[^4DEBUG^7] ^3$1^7')
define(LOG_ERROR, `[^1ERROR^7] ^3$1^7')

# Primitives
define(TRUE, 1)
define(FALSE, 0)

# Helper macro to query stackvm properties
m4_ifdef(`__SVM__', `
define(`__PROP_CNT__', `0')
define(`CHECK_PROP',
`define(`__PROP_CNT__', m4_incr(__PROP_CNT__))
  asis "rpn /$1 get crc16 65535 == dbpush"
  jif __propchk_`'__PROP_CNT__`'_unknown_prop
  ifelse(`$4', `str',
  `asis "rpn /$1 get crc16 \"/$2\" crc16 == dbpush"',
  `asis "rpn /$1 get $2 == dbpush"')
  jif __propchk_`'__PROP_CNT__`'_success
  asis "$ECHO LOG_ERROR(``Property ^2$1^7^3 != $2'')"
  asis "rpn /$1 get \"/LOG_INFO(`'Property ^2$1^7 = ^3%s^7`')\" sprintf1s dbpush"
  dot
  ifelse(`$3', `strict', `push [1] call _exit')
__propchk_`'__PROP_CNT__`'_unknown_prop:
  asis "$ECHO LOG_ERROR(``Unknown Property: ^2$1^7'')"
  ifelse(`$3', `strict', `push [1] call _exit')
__propchk_`'__PROP_CNT__`'_success:')

define(`__FOR_LOOP_CNT__', `0')

# FOR(<itr>, <val>, <cond>, <post>, <body>)
define(`FOR',
`m4_pushdef(`__LOCAL_ID__', __FOR_LOOP_CNT__)m4_dnl
define(`__FOR_LOOP_CNT__', m4_incr(__FOR_LOOP_CNT__))m4_dnl
 store $1, [$2]
 _loop_`'__LOCAL_ID__:
 eval [!($3)]
 jif _exit_loop_`'__LOCAL_ID__
 $5
 $4
 jmp _loop_`'__LOCAL_ID__
 _exit_loop_`'__LOCAL_ID__:
m4_popdef(`__LOCAL_ID__')m4_dnl
')

define(`__IF_CNT__', `0')
# IF(<test>, <true>, <else>)
define(`IF',
`m4_pushdef(`__LOCAL_IF_ID__', __IF_CNT__)m4_dnl
define(`__IF_CNT__', m4_incr(__IF_CNT__))m4_dnl
  eval [!($1)]
  jif _if_`'__LOCAL_IF_ID__`'_cond_false
  $2
  jmp _if_`'__LOCAL_IF_ID__`'_exit
_if_`'__LOCAL_IF_ID__`'_cond_false:
  $3
_if_`'__LOCAL_IF_ID__`'_exit:
m4_popdef(`__LOCAL_IF_ID__')m4_dnl
')
')

m4_divert(0)m4_dnl
