# xivasm

An assembler for [stackvm-xonotic](https://github.com/coolDudeRude/stackvm-xonotic),
a virtual machine written entirely in Quake/DarkPlaces console commands and run
inside Xonotic. `xivasm` turns assembly source into a `.cfg` script for the VM.

## Features

- GNU m4 preprocessor with include guards and `FOR`, `IF` and `CHECK_PROP` macros
- Labels, namespaces and `.using`
- Expressions in brackets, such as `[a + 1]`
- `asis` to emit a console command unchanged (see [sprintf.s](/examples/svm/sprintf.s))
- Symbol comments in the output with `-g`

## How it works

1. GNU m4 expands macros and includes.
2. A [Lark](https://github.com/lark-parser/lark) LALR parser reads the result.
3. Labels are resolved to instruction addresses.
4. Each instruction becomes a console alias, `vm.rom.N`.

## Installation

Requires Python 3.11 or newer, GNU m4 and a Unix-like system.

```bash
git clone https://github.com/coolDudeRude/xivasm
cd xivasm
python -m venv .venv
source .venv/bin/activate
pip install .
```

For development, use `pip install --editable .` instead.

## Quick start

[hello.s](/examples/svm/hello.s):

```svm
include(init.s)

_main:
  push "Hello, world!"
  dot
  ret [0]
```

Assemble it:

```bash
xivasm -I examples/svm/include examples/svm/hello.s -o hello.cfg
```

Copy `hello.cfg` into your Xonotic data directory, `exec` it from the console and
start it as described by stackvm-xonotic.

## Standard library

[libxiv](https://github.com/coolDudeRude/libxiv) is a reusable library for
xivasm programs, similar in role to libc. It is in early development.

| Module   | Provides                                    |
| -------- | ------------------------------------------- |
| `crt0.s` | Program entry, VM setup and exit codes      |
| `io.s`   | Printing and string formatting              |
| `log.s`  | Log messages                                |
| `sys.s`  | `exit`, `abort`, `panic` and `assert`       |
| `math.s` | Rounding, integer division, `gcd`, `sqrt`   |

Clone it, and pass its `include/svm` directory with `-I`:

```bash
git clone https://github.com/coolDudeRude/libxiv
xivasm -I libxiv/include/svm main.s -o main.cfg
```

Include `crt0.s` first, then the modules you need:

```svm
include(crt0.s)
include(io.s)

_main:
  push "Hello, world!"
  call io::print
  ret [EXIT_SUCCESS]
```

## Limitations

- Xonotic truncates scripts larger than 655,360 bytes. Splitting the output into
  chunks with a loader script is planned.
- There are no object files or linker. Each run takes one source file, so pull in
  others with `include()`.
- String literals cannot contain `;` or `\`.

## License

MIT
