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

```text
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

## Limitations

- Xonotic truncates scripts larger than 655,360 bytes. Splitting the output into
  chunks with a loader script is planned.
- There are no object files or linker. Each run takes one source file, so pull in
  others with `include()`.
- String literals cannot contain `;` or `\`.

## License

MIT
