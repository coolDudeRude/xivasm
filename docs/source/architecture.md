# Architecture

`xivasm` reads one source file and writes a Xonotic script. The work happens in
four stages.

## Pipeline

```{graphviz}
digraph pipeline {
  rankdir=LR;
  nodesep=0.35;

  src      [label="source file", fillcolor="#80b9f3", color="#1a5fa8"];
  pre      [label="Preprocessor", URL="../autoapi/xivasm/preprocessor/index.html", target="_top"];
  expanded [label="expanded source", fillcolor="#80b9f3", color="#1a5fa8"];
  parse    [label="Parser", URL="../autoapi/xivasm/parser/index.html", target="_top"];
  symbol   [label="Symbol Table Generator", URL="../autoapi/xivasm/backends/svm/index.html#xivasm.backends.svm.SVMSymbolTableBuilder", target="_top"];
  codegen  [label="Code Generator", URL="../autoapi/xivasm/backends/svm/index.html#xivasm.backends.svm.SVMCodeGenerator", target="_top"];
  out      [label="a.cfg", fillcolor="#80b9f3", color="#1a5fa8"];

  src -> pre -> parse -> symbol -> codegen -> out;
  pre -> expanded [style=dashed, label="-E"];
}
```

| Stage | Code | Result |
|---|---|---|
| Preprocess | `Preprocessor` | m4 expands macros and includes, leaving `#line` markers that point back to your files |
| Parse | `Parser` | Lark (LALR) builds a tree from `grammar/svm.lark` |
| Symbols | `SVMSymbolTableBuilder` | Records each label with its namespace and instruction address |
| Generate | `SVMCodeGenerator` | Emits one `alias vm.rom.N` per instruction |

The `-g` option writes a comment before each label in this form.

```text
// name[address]@file:line:column
```

The example pages use these comments to match the assembled program to its
source.

## Source layout

| Path in `src/xivasm` | Contents |
|---|---|
| `cli/svm.py` | Command line and stage order |
| `common.py` | `Config` shared by all stages |
| `preprocessor.py` | m4 wrapper and source position mapping |
| `parser.py` | Lark wrapper and syntax errors |
| `backends/base.py` | `Symbol`, errors and visitor base classes |
| `backends/svm.py` | stackvm symbol table and code generator |
| `data/directives.m4` | Built-in macros |
| `grammar/svm.lark` | Grammar |
| `logger.py` | Logging |

## Documentation build

| Path in `docs/source/_ext` | Role |
|---|---|
| `examplegen.py` | Generates pages from source folders and assembles the examples |
| `listing.py` | Renders source beside the assembled program |
| `depgraph.py` | Draws the diagrams below |
| `svm_lexer.py` | Highlighting for svm, m4 and Lark |
| `xonotic.py` | Code colour styles |

## Module dependencies

```{graphviz} /_generated/module-deps.dot
```

## Classes

```{graphviz} /_generated/class-hierarchy.dot
```
