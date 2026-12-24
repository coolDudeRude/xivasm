# Usage

Installation is covered on the {doc}`home page <index>`.

## Assemble a program

`xivasm` takes one source file and writes one script. The examples include
`init.s` from their `include` directory, so pass that directory with `-I`.

```bash
cd examples/svm
xivasm -I include hello.s -o hello.cfg
```

To build a program from several files, include them from the main file.

| Option | Description |
|---|---|
| `-o PATH` | Output file, `a.cfg` by default |
| `-I DIR` | Add a directory to the include path |
| `-D NAME[=VALUE]` | Define an m4 macro |
| `-E` | Stop after preprocessing and print the result, or write it to `-o` |
| `-g` | Add a comment with the name, address and source position of each label |
| `-v` | Show more log output. Repeat it for more detail |
| `--version` | Print the version |

## Run it in Xonotic

1. Set up [stackvm-xonotic](https://github.com/coolDudeRude/stackvm-xonotic).
2. Copy your `.cfg` file into the Xonotic data directory.
3. Load it from the console with `exec hello.cfg`.
4. Start the program as the stackvm-xonotic instructions describe.

Xonotic cuts off scripts larger than 655,360 bytes, so keep the output under
that size.
