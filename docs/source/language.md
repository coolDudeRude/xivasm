# Language

A source file is a list of labels and instructions.

```{literalinclude} ../../examples/svm/hello.s
:language: xivasm
```

## Syntax

A comment starts with `;` or `//` and runs to the end of the line. Line breaks
have no meaning, and instruction names can be written in any case. Strings use
double quotes. In `push` and `sprintf` they cannot contain `;` or `\`.

## Program entry

The examples get their entry point from `include/init.s`. It runs `_init`, then
`_main`, then `_exit`. Return `0` from `_main` to halt normally. Any other value
is printed as an exit code.

Define `__OVERRIDE_INIT__` or `__OVERRIDE_EXIT__` before the include to write
your own `_init` or `_exit`.

## Labels and namespaces

A line such as `name:` defines a label. You can jump to it, call it, or take its
address with `@name`.

```svm
.namespace math
  square:
    store n
    ret [n * n]
.endnamespace

_main:
  push [4]
  call math::square
```

Inside another part of the program, refer to `square` as `math::square`. After
`.using math`, the short name works too.

`.using` must come after the namespace it names. Labels can be used before they
are defined, but each name can be defined only once in a namespace.

## Expressions

Expressions go in square brackets, as in `[a + 1]`. Numbers can be decimal or
hexadecimal with a `0x` prefix.

| Operand | Meaning |
|---|---|
| `x`, `$x`, `%x` | Local, global, console variable |
| `sp` | Stack pointer |
| `{a}` | Memory at `a` |
| `*i` | Stack slot `i` |
| `@label` | Label address |

## Variables

Variables need no declaration. A plain name such as `n` belongs to the current
call. `$n` is shared by the whole program, and `%n` is a console variable that
you can also read and change from the Xonotic console.

Comparisons give `1` or `0` and cannot be chained, so write `[0 < n && n < 10]`.
Arithmetic on two number literals is done during assembly, and dividing by a
literal zero is an error.

Operators are listed here from lowest to highest precedence.

1. `||`
2. `^^`
3. `&&`
4. `|`
5. `^`
6. `&`
7. `==` `!=` `<` `<=` `>` `>=`
8. `+` `-`
9. `*` `/` `%`
10. `**`
11. Prefix `++` `--` `*` `-` `~` `!`
12. Postfix `++` `--`

## Instructions

| Instruction | Effect |
|---|---|
| `push a, ...` | Push strings or `[expr]` |
| `pop`, `dup`, `dot` | Discard, duplicate, print the top |
| `eval [expr]` | Push the result |
| `add sub mul div pow min max mod` | Math, optional number operand |
| `and or not` | Logic |
| `eq ne lt le gt ge` | Compare, optional number operand |
| `store x, [expr]` | Assign |
| `store x, y` | Pop into variables, `y` takes the top |
| `load x, y` | Push variables |
| `sprintf x, "%s", v` | Format into `x` |
| `mread [a]`, `mwrite [a], [v]` | Read, write memory |
| `rload [expr]` | Load from ROM |
| `jmp l`, `jif l` | Jump, jump if true |
| `jmps`, `jifs` | Jump to a target on the stack |
| `call l`, `scall`, `ret [expr]` | Call, VFS call, return |
| `sleep n`, `hlt` | Sleep, halt |
| `asis "cmd"` | Emit a console command |

## Functions

Push the arguments, call the label, and let the function store them in local
names. When you store several at once, the last name takes the top of the stack,
so the names read in the same order as the pushes.

```svm
_sub:
  store a, b
  ret [a - b]

_main:
  push [10], [3]
  call _sub
  store result
  ret [0]
```

`ret [expr]` leaves the value on the stack for the caller. Local variables make
recursion possible.

`[*(--sp)]` removes the top of the stack and uses it inside an expression.

```{literalinclude} ../../examples/svm/factorial.s
:language: xivasm
```

## Printing

`dot` prints the top of the stack. To print a formatted value, build it in a
console variable and echo it.

```svm
sprintf %_out, "count = %s", [n]
asis "echo ${_out}"
```

`sprintf` takes one value. The text after `asis` goes into the script as written,
so it may contain `;` to join console commands.

## Preprocessor

GNU m4 processes every file before the assembler reads it. The original m4
builtins need an `m4_` prefix, as in `m4_dnl`. `include`, `define`, `ifdef` and
`ifelse` work without it.

m4 does not treat `;` or `//` as comments, so it still expands macros and reads
quotes inside them. A stray backquote there can break the build. Start a comment
with `;#` when m4 should leave the rest of the line alone. A `#` without the `;`
reaches the assembler and fails to parse.

| Macro | Purpose |
|---|---|
| `define(name, body)` | Define a macro |
| `include(file)` | Include once |
| `ifdef`, `ifelse` | Conditional assembly |
| `FOR(var, start, cond, step, body)` | Loop |
| `IF(cond, then, else)` | Branch |
| `CHECK_PROP(prop, value, strict, str)` | Check a VM property |

Quote any argument that contains commas or several lines with a backquote and an
apostrophe.

```{literalinclude} ../../examples/svm/loops.s
:language: xivasm
```

| Also defined | Value |
|---|---|
| `TRUE`, `FALSE` | `1` and `0` |
| `LOG_INFO(text)`, `LOG_DEBUG(text)`, `LOG_ERROR(text)` | Coloured console message |
| `UPPERCASE(text)`, `LOWERCASE(text)` | Change case |
| `INCREMENT(name)`, `DECREMENT(name)` | Change a numeric macro by one |
| `__FILENAME__` | Name of the file being assembled |
| `__AS_VERSION__`, `__M4_VERSION__` | Assembler and m4 versions |

The {doc}`macro source <reference/macros/index>` shows how each one expands.

## Example library

These files live in `examples/svm/include`. Add that directory with `-I` to use
them.

`init.s` provides the entry point described above and these helpers.

| Name | Effect |
|---|---|
| `call _print` | Print the top of the stack |
| `call _sprintf1s` | Format using the top two stack items |
| `call _printf1s` | Format and print |
| `EXIT_SUCCESS`, `EXIT_FAILURE` | `0` and `1` |
| `__NO_HELPERS__` | Define before the include to leave out the three functions |

`memory.s` is a small allocator. It keeps track of used memory in `$mp`, which
`init.s` sets to zero.

| Name | Effect |
|---|---|
| `call _malloc` | Takes a size and returns an address, or `NULL` |
| `call _free` | Takes an address from `_malloc` |
| `call _print_block_info` | Takes an address and prints its block header |

```svm
include(init.s)
include(memory.s)

_main:
  push [16]
  call _malloc
  store block
  mwrite [block], [42]
  push [block]
  call _free
  ret [0]
```
