from pygments.lexer import RegexLexer, bygroups, default, include
from pygments.token import (
    Comment,
    Keyword,
    Name,
    Number,
    Operator,
    Punctuation,
    String,
    Text,
    Whitespace,
)

IDENT = r"[A-Za-z_][A-Za-z0-9_]*"
COMMENT = r"(?:;|//).*?$"


def _words(*names, ci=False):
    body = "|".join(sorted(names, key=len, reverse=True))
    return rf"(?{'i' if ci else ''}:\b(?:{body})\b)"


def _m4(names, tail=""):
    body = "|".join(sorted(names, key=len, reverse=True))
    return rf"\b(?:m4_)?(?:{body})\b{tail}"


M4_BLIND = (
    "builtin", "changeword", "decr", "define", "defn", "errprint", "esyscmd",
    "eval", "format", "ifdef", "ifelse", "include", "incr", "index", "indir",
    "len", "m4wrap", "maketemp", "mkstemp", "patsubst", "popdef", "pushdef",
    "regexp", "shift", "sinclude", "substr", "syscmd", "translit", "undefine",
)
M4_BARE = (
    "changecom", "changequote", "debugfile", "debugmode", "divert", "divnum",
    "dumpdef", "m4exit", "sysval", "traceoff", "traceon", "undivert",
    "__file__", "__line__", "__program__", "__gnu__", "__unix__",
    "__windows__", "__os2__",
)

_DEFINERS = _m4(("define", "pushdef", "undefine", "popdef", "defn", "ifdef"))
_INCLUDERS = _m4(("include", "sinclude"))

M4_RULES = [
    (r"\b(?:m4_)?dnl\b.*?$", Comment.Single),
    (r"#.*?$", Comment.Single),
    (
        rf"({_DEFINERS})(\()(\s*)(`?)({IDENT})('?)",
        bygroups(
            Name.Builtin,
            Punctuation,
            Whitespace,
            Punctuation,
            Name.Function,
            Punctuation,
        ),
    ),
    (
        rf"({_INCLUDERS})(\()(\s*)(`)([^`']*)(')",
        bygroups(
            Name.Builtin,
            Punctuation,
            Whitespace,
            Punctuation,
            String.Other,
            Punctuation,
        ),
    ),
    (_m4(M4_BLIND, r"(?=\()"), Name.Builtin),
    (_m4(M4_BARE), Name.Builtin),
    (rf"{IDENT}(?=\()", Name.Function),
    (r"\$(?:\d+|[#*@])", Name.Variable.Magic),
    (r"`", Punctuation, "m4quote"),
]


class SVMLexer(RegexLexer):

    name = "svm"
    aliases = ["xivasm", "svm"]
    filenames = ["*.svm", "*.xasm"]

    tokens = {
        "root": [include("body")],
        "body": [
            (r"\s+", Whitespace),
            (COMMENT, Comment.Single),
            (r"#line\b", Comment.Preproc, "syncline"),
            include("m4"),
            (r'"', String.Double, "string"),
            (
                rf"(\.(?:section|namespace)\b)(\s+)({IDENT})",
                bygroups(Keyword.Namespace, Whitespace, Name.Namespace),
            ),
            (r"\.end(?:section|namespace)\b", Keyword.Namespace),
            (rf"{IDENT}(?=:(?!:))", Name.Label),
            (r":", Punctuation),
            (
                rf"({IDENT})(::)({IDENT})",
                bygroups(Name.Namespace, Punctuation, Name.Label),
            ),
            (_words("jmp", "call", ci=True), Keyword, "labelref"),
            (_words("jif"), Keyword, "labelref"),
            (_words("hlt"), Keyword),
            (_words("sleep", "jmps", "jifs", "ret", "scall", ci=True), Keyword),
            (
                _words(
                    "push",
                    "pop",
                    "dup",
                    "dot",
                    "store",
                    "load",
                    "rload",
                    "sprintf",
                    "asis",
                    "eval",
                    ci=True,
                ),
                Keyword.Reserved,
            ),
            (_words("mread", "mwrite"), Keyword.Reserved),
            (
                _words(
                    "add",
                    "sub",
                    "mul",
                    "div",
                    "pow",
                    "min",
                    "max",
                    "mod",
                    "and",
                    "or",
                    "not",
                    "eq",
                    "ne",
                    "lt",
                    "le",
                    "gt",
                    "ge",
                    ci=True,
                ),
                Operator.Word,
            ),
            include("operand"),
            (r"\[", Punctuation, "expr"),
            (IDENT, Name.Variable),
            (r".", Text),
        ],
        "expr": [
            (r"\]", Punctuation, "#pop"),
            (r"\s+", Whitespace),
            (COMMENT, Comment.Single),
            include("m4"),
            include("operand"),
            (r"\[", Punctuation),
            (IDENT, Name.Variable),
            (r".", Text),
        ],
        "operand": [
            (r"0x[0-9a-fA-F]+", Number.Hex),
            (
                r"(?:\d+\.\d*|\.\d+)(?:[eE][+-]?\d+)?|\d+[eE][+-]?\d+",
                Number.Float,
            ),
            (r"\d+", Number.Integer),
            (
                rf"(@)({IDENT})(::)({IDENT})",
                bygroups(Operator, Name.Namespace, Punctuation, Name.Label),
            ),
            (rf"(@)({IDENT})", bygroups(Operator, Name.Label)),
            (r"\bsp\b", Name.Builtin),
            (rf"\${IDENT}", Name.Variable.Global),
            (r"(?<![\w)\]}])%" + IDENT, Name.Variable.Magic),
            (r"\*\*|\+\+|--|\|\||\^\^|&&|==|!=|<=|>=|[-+*/%<>&|^~!]", Operator),
            (r"[(){},\]]", Punctuation),
        ],
        "labelref": [
            (r"\s+", Whitespace),
            (COMMENT, Comment.Single),
            (r"\$(?:\d+|[#*@])", Name.Variable.Magic, "#pop"),
            (rf"{IDENT}(?=\()", Name.Function, "#pop"),
            (
                rf"({IDENT})(::)({IDENT})",
                bygroups(Name.Namespace, Punctuation, Name.Label),
                "#pop",
            ),
            (IDENT, Name.Label, "#pop"),
            (r"`", Punctuation, ("#pop", "m4quote")),
            default("#pop"),
        ],
        "syncline": [
            (r"[ \t]+", Whitespace),
            (r"\d+", Number.Integer),
            (r'"(?:\\.|[^"\\\n])*"', String.Double),
            default("#pop"),
        ],
        "string": [
            (r'"', String.Double, "#pop"),
            (r"\\.", String.Escape),
            (r"\$(?:\d+|[#*@])", Name.Variable.Magic),
            (r'[^"\\\n$]+', String.Double),
            (r"[\\$]", String.Double),
            (r"\n", Whitespace, "#pop"),
        ],
        "m4": M4_RULES,
        "m4quote": [
            (r"'", Punctuation, "#pop"),
            include("body"),
        ],
    }


class M4Lexer(RegexLexer):

    name = "GNU m4"
    aliases = ["m4", "gnu-m4"]
    filenames = ["*.m4"]
    mimetypes = ["text/x-m4"]

    tokens = {
        "root": [
            include("m4"),
            (r"[(),]", Punctuation),
            (r"\s+", Whitespace),
            (r"\w+", Text),
            (r"[^\w\s`'#$(),]+", Text),
            (r".", Text),
        ],
        "m4": M4_RULES,
        "m4quote": [
            (r"`", Punctuation, "#push"),
            (r"'", Punctuation, "#pop"),
            (r"\$(?:\d+|[#*@])", Name.Variable.Magic),
            (r"[^`'$]+", String.Other),
            (r"\$", String.Other),
        ],
    }


class LarkLexer(RegexLexer):

    name = "Lark"
    aliases = ["lark"]
    filenames = ["*.lark"]
    mimetypes = ["text/x-lark"]

    tokens = {
        "root": [
            (r"\s+", Whitespace),
            (r"//.*?$", Comment.Single),
            (r"%(?:import|ignore|declare|override|extend)\b", Keyword.Namespace),
            (
                r"([?!]*)(_?[a-z][a-z0-9_]*)(\.\d+)?(?=[ \t]*:)",
                bygroups(Operator, Name.Function, Number.Integer),
            ),
            (
                r"(_?[A-Z][A-Z0-9_]*)(\.\d+)?(?=[ \t]*:)",
                bygroups(Name.Constant, Number.Integer),
            ),
            (
                r"(\.?(?:[a-z_]\w*\.)+)(_?[A-Z][A-Z0-9_]*)",
                bygroups(Name.Namespace, Name.Constant),
            ),
            (
                r"(\.?(?:[a-z_]\w*\.)+)(_?[a-z]\w*)",
                bygroups(Name.Namespace, Name.Variable),
            ),
            (r"(->)(\s*)(_?[a-z]\w*)", bygroups(Operator, Whitespace, Name.Decorator)),
            (r"->", Operator),
            (r'("(?:\\.|[^"\\\n])*")(i?)', bygroups(String.Double, String.Affix)),
            (r"(/(?:\\.|[^/\\\n])+/)([imslux]*)", bygroups(String.Regex, String.Affix)),
            (r"_?[A-Z][A-Z0-9_]*", Name.Constant),
            (r"_?[a-z][a-z0-9_]*", Name.Variable),
            (r"\d+", Number.Integer),
            (r"\.\.|[|*+?~]", Operator),
            (r"[()\[\]{},:]", Punctuation),
            (r".", Text),
        ],
    }


def setup(app):
    for lexer in (SVMLexer, M4Lexer, LarkLexer):
        for alias in lexer.aliases:
            app.add_lexer(alias, lexer)
    return {"version": "1.2", "parallel_read_safe": True, "parallel_write_safe": True}
