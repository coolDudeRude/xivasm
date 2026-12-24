"""SVM backend implementation for symbol table construction and code generation.

Provides passes to resolve symbols and generate target virtual machine script
instructions from the parsed assembly AST.
"""

import operator
from dataclasses import dataclass
from typing import Any, NoReturn

from lark import Token, Tree
from lark.exceptions import VisitError
from lark.visitors import Interpreter

from xivasm.backends.base import (
    BackendError,
    BaseTransformer,
    BaseVisitor,
    Symbol,
    get_origin,
)
from xivasm.common import Config

INST_MAP_TABLE: dict[str, str] = {
    "store": "store_l",
    "gstore": "store_g",
    "load": "load_l",
    "gload": "load_g",
    "goto": "jmp",
    "eq": "iseq",
    "ne": "isne",
    "lt": "islt",
    "le": "isle",
    "gt": "isgt",
    "ge": "isge",
}

MATH_SYM_TABLE: dict[str, str] = {
    "add": "+",
    "sub": "-",
    "div": "/",
    "mul": "*",
    "pow": "**",
    "mod": "%",
    "eq": "==",
    "ne": "!=",
    "lt": "<",
    "gt": ">",
    "le": "<=",
    "ge": ">=",
}

BINOP_TABLE: dict[str, str] = {
    # arithmetic
    "+": "+",
    "-": "-",
    "*": "*",
    "/": "/",
    "%": "%",
    "**": "**",
    # comparison
    "==": "==",
    "!=": "!=",
    "<": "<",
    "<=": "<=",
    ">": ">",
    ">=": ">=",
    "&&": "&&",
    "||": "||",
    "^^": "^^",
    "&": "&",
    "|": "|",
    "^": "^",
}

BINOP_FUNCS = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "/": operator.truediv,
    "%": operator.mod,
    "**": operator.pow,
    "==": operator.eq,
    "!=": operator.ne,
    "<": operator.lt,
    "<=": operator.le,
    ">": operator.gt,
    ">=": operator.ge,
    "&": operator.and_,
    "|": operator.or_,
    "^": operator.xor,
    "&&": lambda a, b: int(bool(a) and bool(b)),
    "||": lambda a, b: int(bool(a) or bool(b)),
    "^^": lambda a, b: int(bool(a) != bool(b)),
}

COMPARISON_OPS = {"==", "!=", "<", "<=", ">", ">="}


UNSAFE_STRING_CHARS: set[str] = {"\\", ";"}


def parse_num(s: str) -> int | float:
    """Parses a string into an integer or floating-point number.

    Args:
        s: Raw string representation of the number.

    Returns:
        An integer if parsing succeeds as int, otherwise float.

    Raises:
        ValueError: If the string is not a number.
    """
    try:
        return int(s)
    except ValueError:
        return float(s)


@dataclass(frozen=True)
class Variable:
    """Represents a variable operand in SVM assembly.

    Attributes:
        type: Variable scoping type (`local`, `global`, `cvar`)
        name: Identifier name of the variable.
        token: Associated Lark token for location tracking.
        const: known constant at compile time, if applicable.
    """

    type: str
    name: str
    token: Token
    const: int | float | str | None = None

    @property
    def path(self) -> str:
        """Fully-qualified path to the variable."""
        if self.type == "local":
            return f"/${{vm.frame !}}.{self.name}"
        return f"/{self.name}"

    @property
    def get_op(self) -> str:
        """Operation for reading the variable."""
        return "load" if self.type == "cvar" else "get"

    @property
    def put_op(self) -> str:
        """Operation for writing to the variable."""
        return "=" if self.type == "cvar" else "put"

    @property
    def code(self) -> str:
        """Formatted RPN string to read the variable."""
        return f"{self.path} {self.get_op}"

    def __repr__(self) -> str:
        return f"Variable({self.type!r}, {self.name!r}, {self.token!r})"


@dataclass(frozen=True)
class String:
    """Represents a literal string operand.

    Attributes:
        value: Unescaped string literal constant.
        token: Associated Lark token for origin tracking.
        const: Constant value at compile time, if applicable.
    """

    value: str
    token: Token
    const: str | None = None

    @property
    def code(self):
        """Formatted string literal expression for RPN."""
        return f'\\"/{self.value}\\"'

    def __repr__(self) -> str:
        return f"String({repr(self.value)!r})"


@dataclass(frozen=True)
class Number:
    """Represents a literal numeric operand.

    Attributes:
        value: Numeric float or integer value.
        token: Associated Lark token for origin tracking.
        const: Known constant numeric value at compile time, if applicable.
    """

    value: int | float
    token: Token
    const: int | float | None = None

    @property
    def code(self):
        """Formatted numeric scalar valur for VM code output."""
        value = self.value
        # emit 5 instead of 5.0
        if isinstance(value, float) and value.is_integer():
            value = int(value)
        return value

    def __repr__(self) -> str:
        return f"Number({self.value!r})"


@dataclass(frozen=True)
class Expr:
    """Represents an evaluated expression or AST node payload.

    Attributes:
        code: Formatted target code string for the expression.
        token: Associated Lark token for origin tracking.
        const: Evaluated constant scalar value, if resolved at compile time.
    """

    code: str
    token: Token
    const: int | float | None = None


class SymbolTableError(BackendError):
    """Raised during resolving symbols."""


class CodeGenerationError(BackendError):
    """Raised during code generation."""


class Scope:
    """Hierarchical symbol table for a specific namespace."""
    def __init__(self, name: str, parent: 'Scope | None' = None):
        self.name = name
        self.parent = parent
        self.symbols: dict[str, Symbol] = {}
        self.children: dict[str, Scope] = {}
        self.usings: list[Scope] = []

    def find_scope(self, path: list[str]) -> 'Scope | None':
        """Locates a descendant scope by traversing down the path."""
        if not path:
            return self
        child = self.children.get(path[0])
        return child.find_scope(path[1:]) if child else None

    def resolve(self, path: list[str]) -> Symbol | None:
        """Resolves a symbol using lexical scoping and .using directives."""
        if len(path) > 1:
            root = self
            while root.parent:
                root = root.parent
            target_scope = root.find_scope(path[:-1])
            return target_scope.symbols.get(path[-1]) if target_scope else None

        name = path[0]
        if name in self.symbols:
            return self.symbols[name]
        for using_scope in self.usings:
            if name in using_scope.symbols:
                return using_scope.symbols[name]
        if self.parent:
            return self.parent.resolve(path)
        return None


# Creates the Symbol Table from the Parse Tree
class SVMSymbolTableBuilder(Interpreter, BaseVisitor):
    """AST visitor that builds a symbol table mapping labels to instruction addresses."""

    def __init__(self, config: Config) -> None:
        super().__init__()
        BaseVisitor.__init__(self)
        self.config = config
        self.address = 0
        self.symbols: dict[str, Symbol] = {}
        self.root_scope = Scope("")
        self.current_scope = self.root_scope
        self.token_scopes: dict[int, Scope] = {}

    def __default__(self, tree: Tree) -> None:
        self.visit_children(tree)

    def _fail(self, msg: str, token: Token) -> NoReturn:
        """Raises a SymbolTableError attached to the token's source origin.

        Args:
            msg: Descriptive error message.
            token: Lark token associated with the error site.

        Raises:
            SymbolTableError: Always raised.
        """
        raise SymbolTableError(msg, token, get_origin(self.current_marker, token))

    def get_symbol(self, label: str) -> Symbol:
        """Retrieves a symbol from the symbol table by label name.

        Args:
            label: Label identifier string.

        Returns:
            The resolved symbol if defined, otherwise an empty default Symbol.
        """
        path = label.split("::")
        symbol = self.current_scope.resolve(path)
        return symbol if symbol else Symbol()

    def instruction(self, tree: Tree) -> None:
        """Increments the instruction address counter for each instruction node.

        Args:
            tree: AST parse node representing an instruction.
        """
        self.address += 1
        self.visit_children(tree)

    def label(self, tree: Tree) -> None:
        """Registers a label in the symbol table or raises on duplicate definition.

        Args:
            tree: AST parse node representing a label definition.

        Raises:
            SymbolTableError: If the label is already defined in the symbol table.
        """
        tokens = tree.children
        label_tok = tokens[0]
        label = label_tok.value

        if label in self.current_scope.symbols:
            # get the location of the previous label in the symbol table
            prev_symbol = self.get_symbol(label)
            self._fail(
                f"Redefining symbol '{label}' previously defined at '{prev_symbol.origin}'",
                label_tok,
            )

        parts = []
        curr = self.current_scope
        while curr and curr.name:
            parts.append(curr.name)
            curr = curr.parent
        parts.reverse()
        parts.append(label)
        fqn = "::".join(parts)
        # add the new symbol to the symbol table
        sym = Symbol(
            address=self.address,
            name=fqn,
            origin=get_origin(self.current_marker, label_tok),
        )
        self.current_scope.symbols[label] = sym
        self.symbols[fqn] = sym
        self.token_scopes[id(label_tok)] = self.current_scope

    def namespace_block(self, tree: Tree) -> None:
        ns_name = tree.children[0].value
        if ns_name not in self.current_scope.children:
            self.current_scope.children[ns_name] = Scope(ns_name, parent=self.current_scope)
        prev_scope = self.current_scope
        self.current_scope = self.current_scope.children[ns_name]
        for child in tree.children[1:]:
            if isinstance(child, Tree):
                self.visit(child)
        self.current_scope = prev_scope

    def using_directive(self, tree: Tree) -> None:
        target_tok = tree.children[0]
        path = target_tok.value.split("::")
        target_scope = self.root_scope.find_scope(path)
        if not target_scope:
            self._fail(f"Namespace '{target_tok.value}' not found", target_tok)
        self.current_scope.usings.append(target_scope)

    def _trap_ref(self, tree: Tree, index: int) -> None:
        if len(tree.children) > index and isinstance(tree.children[index], Token):
            self.token_scopes[id(tree.children[index])] = self.current_scope
        self.visit_children(tree)

    def branch_op(self, tree: Tree) -> None:
        self._trap_ref(tree, 1)

    def func_op(self, tree: Tree) -> None:
        op = tree.children[0]
        if op.value.lower() == "call" and len(tree.children) > 1:
            self._trap_ref(tree, 1)
        else:
            self.visit_children(tree)

    def label_addr(self, tree: Tree) -> None:
        self._trap_ref(tree, 0)


class SVMCodeGenerator(BaseTransformer):
    """AST transformer that generates target VM script instruction.

    Attributes:
        address: Current instruction address offset during transformation.
        symbols: Map of resolved label symbols.
    """

    def __init__(self, config: Config, symbols: dict[str, Symbol], root_scope: Scope, token_scopes: dict[int, Scope]):
        super().__init__()
        self._config = config
        self.address = 0
        self.symbols = symbols
        self.root_scope = root_scope
        self.token_scopes = token_scopes
        self._execns = "vm.rom."  # IDK execution namespacing?

    def transform(self, tree: Tree) -> Any:
        """Transforms an AST parse tree, unwrapping backend errors from Lark VisitErrors.

        Args:
            tree: Input parse tree to transform.

        Returns:
            The transformed target code string or node structure.

        Raises:
            BackendError: Re-raises underlying backend execution errors directly.
        """
        try:
            return super().transform(tree)
        except VisitError as e:
            if isinstance(e.orig_exc, BackendError):
                raise e.orig_exc from None
            raise

    def _fail(self, msg: str, token: Token) -> NoReturn:
        """Raises a CodeGenerationError attached to the token's source origin.

        Args:
            msg: Descriptive error message.
            token: Lark token associated with the error site.

        Raises:
            CodeGenerationError: Always raised.
        """
        raise CodeGenerationError(msg, token, get_origin(self.current_marker, token))

    @staticmethod
    def _opname(token: Token) -> str:
        """Normalizes an operation token value to lowercase."""
        return token.value.lower()

    def _number(self, token: Token) -> Number:
        """Parses a numeric token into a Number instance or raises on error.

        Args:
            token: Token containing numeric literal text.

        Returns:
            A parsed Number instance
        """
        try:
            return Number(parse_num(token.value), token)
        except ValueError:
            self._fail(f"invalid numeric literal '{token.value}'", token)

    def _string(self, token: Token) -> String:
        """Validates and parses a string token into a String instance.

        Args:
            token: Token containing string literal text.

        Returns:
            A parsed String instance.
        """
        text = token.value[1:-1]
        for ch in UNSAFE_STRING_CHARS:
            if ch in text:
                self._fail(f"character {ch!r} is not allowed in string literals", token)
        return String(text, token)

    def _operand(self, item: Any) -> Any:
        """Converts raw STRING tokens to String instance, passing through other items."""
        if isinstance(item, Token) and item.type == "STRING":
            return self._string(item)
        return item

    def get_symbol(self, token: Token) -> Symbol:
        """Retrieve a symbol from the table by token label name.

        Args:
            token: Lark token containing the label identifier.

        Returns:
            The resolved Symbol instance.

        Raises:
            CodeGenerationError: If the symbol reference is undefined.
        """
        path = token.value.split("::")
        scope = self.token_scopes.get(id(token), self.root_scope)
        symbol = scope.resolve(path)
        if not symbol:
            self._fail(f"Reference to undefined label '{token.value}'", token)
        return symbol

    def resolve_address(self, token: Token) -> int:
        """Resolves a label token to its integer memory target address.

        Args:
            token: Lark token containing the label identifier.

        Returns:
            The target instruction address offset.

        Raises:
            CodeGenerationError: If symbol address resolution fails.
        """
        symbol = self.get_symbol(token)
        if symbol.address is None:
            self._fail(f"label '{token.value}' has no resolved address", token)
        return symbol.address

    def create_alias(self, string: str) -> str:
        """Formats an instruction payload string into a Xonotic alias.

        Args:
            string: Target instruction payload.

        Returns:
            Formatted alias instruction line string.
        """
        return f'alias {self._execns}{self.address} "{string}"\n'

    def start(self, children: list[Any]) -> str:
        """Concatenates generated code fragments into the final target program string."""
        code = []
        for x in children:
            if isinstance(x, list):
                code.extend([item for item in x if item is not None])
            elif x is not None:
                code.append(x)
        return "".join(code)

    def label(self, children: list[Any]) -> str | None:
        """Emits debug comment header lines when debug generation is enabled."""
        # If generating debug program, add symbol info too.
        if self._config.generate_debug_info:
            label = children[0]
            symbol = self.get_symbol(label)
            return f"// {symbol}\n"
        return None

    def instruction(self, children: list[Any]) -> list[Any]:
        """Increments internal address counter for each transformed instruction node."""
        self.address += 1
        return children

    def namespace_block(self, children: list[Any]) -> list[Any]:
        """Flattens transformed statements from inside a namespace block."""
        statements = []
        for item in children[1:]:
            if isinstance(item, list):
                statements.extend(item)
            elif item is not None:
                statements.append(item)
        return statements

    def using_directive(self, children: list[Any]) -> None:
        return None

    def state_op(self, children: list[Any]) -> str:
        """Generates VM code for state control operations (hlt, sleep)."""
        op = children[0]
        name = self._opname(op)
        if name == "hlt":
            return self.create_alias("hlt")
        elif name == "sleep":
            time = self._number(children[1])
            return self.create_alias(f"vm.sleep {time.code}")
        self._fail(f"unhandled state operation '{op.value}'", op)

    def stack_op(self, children: list[Any]) -> str:
        """Generates VM code for stack operations (push, pop, dup, dot)."""
        op = children[0]
        name = self._opname(op)
        if name == "push":
            items = children[1]
            push_items = [f"{item.code} dbpush " for item in items]
            items = "".join(push_items).strip()
            return self.create_alias("rpn " + items)
        elif name in ("pop", "dup", "dot"):
            return self.create_alias(name)
        self._fail(f"unhandled stack operation '{op.value}'", op)

    def math_op(self, children: list[Any]) -> str:
        """Generates VM code for arithmetic and mathematical operations."""
        op = children[0]
        name = self._opname(op)

        if len(children) == 1:
            return self.create_alias(name)

        number = self._number(children[1])
        if name in ("div", "mod") and number.value == 0:
            self._fail("division by zero", children[1])

        symbol = MATH_SYM_TABLE.get(name, name)
        return self.create_alias(f"rpn dbpop /{number.code} {symbol} dbpush")

    def boolean_op(self, children: list[Any]) -> str:
        """Generates VM code for boolean logic operations."""
        op = children[0]
        name = self._opname(op)
        if len(children) == 1:
            return self.create_alias(name)
        number = self._number(children[1])
        return self.create_alias(f"rpn dbpop /{number.code} {name} dbpush")

    def cmp_op(self, children: list[Any]) -> str:
        """Generates VM code for comparison operations."""
        op = children[0]
        name = self._opname(op)
        if len(children) == 1:
            inst = INST_MAP_TABLE.get(name, name)
            return self.create_alias(f"{inst}")
        number = self._number(children[1])
        symbol = MATH_SYM_TABLE.get(name, name)
        return self.create_alias(f"rpn dbpop /{number.code} {symbol} dbpush")

    def branch_op(self, children: list[Any]) -> str:
        """Generates VM code for branching and jump operations."""
        op = children[0]
        name = self._opname(op)
        if len(children) == 1:
            return self.create_alias(name)
        address = self.resolve_address(children[1])
        return self.create_alias(f"{name} {address}")

    def store_expr(self, args: list[Any]) -> str:
        """Generates variable store instruction from expression."""
        target = args[0]
        expr_val = args[1]

        return self.create_alias(f"rpn {target.path} {expr_val.code} {target.put_op}")

    def store_stack(self, args: list[Any]) -> str:
        """Generates variable store instructions popped from the stack."""
        var_list = args[0].children

        cmd = ["rpn"]
        for var in reversed(var_list):
            cmd.append(f"{var.path} dbpop {var.put_op}")
        return self.create_alias(" ".join(cmd))

    def load_stack(self, args: list[Any]) -> str:
        """Generates instructions loading variables and pushing them onto the stack."""
        var_list = args[0].children

        cmd = ["rpn"]
        for var in var_list:
            cmd.append(f"{var.path} {var.get_op} dbpush")
        return self.create_alias(" ".join(cmd))

    def rom_load(self, args: list[Any]) -> str:
        """Generates ROM dynamic load instruction."""
        expr = args[0]
        return self.create_alias(
            f'rpn /__vm.rload_aname {expr.code} \\"/${{vm.execns !}}%s\\" sprintf1s =; __rload'
        )

    def sprintf_op(self, args: list[Any]) -> str:
        """Generates formatted string expression assignment instructions."""
        dest = args[0]

        format_string = self._operand(args[1])
        value = self._operand(args[2])

        return self.create_alias(
            f"rpn {dest.path} {value.code} {format_string.code} sprintf1s {dest.put_op}"
        )

    def memory_read(self, args: list[Any]) -> str:
        """Generates indirect memory load instructions."""
        addr_expr = args[0]

        return self.create_alias(
            f"rpn {addr_expr.code} /memory.%s sprintf1s get dbpush"
        )

    def memory_write(self, args: list[Any]) -> str:
        """Generates indirect memory write instructions."""
        addr_expr = args[0]
        value_expr = args[1]

        return self.create_alias(
            f"rpn {addr_expr.code} /memory.%s sprintf1s {value_expr.code} put"
        )

    def func_op(self, children: list[Any]) -> str:
        """Generates function call and return instructions."""
        op = children[0]
        name = self._opname(op)
        if name == "scall":
            return self.create_alias("call_vfs")
        elif name == "ret":
            if len(children) == 2:
                expr = children[1]
                return self.create_alias(f"rpn {expr.code} dbpush; ret")
            return self.create_alias("ret")
        elif name == "call":
            address = self.resolve_address(children[1])
            return self.create_alias(f"call {address}")
        self._fail(f"unhandled function operation '{op.value}'", op)

    def builtin_op(self, children: list[Any]) -> str:
        """Generates built-in overrides or evaluation instructions."""
        op = children[0]
        name = self._opname(op)
        if name == "asis":
            inst = children[1]
            return self.create_alias(inst.value[1:-1])
        elif name == "eval":
            expr = children[1]
            return self.create_alias(f"rpn {expr.code} dbpush")
        self._fail(f"unhandled builtin operation '{op.value}'", op)

    # Expression
    ## Arithmetic

    def _apply_inc_dec(self, args: list[Any], op: str, post: bool = False) -> Expr:
        """Helper to generate pre/post increment or decrement operations."""
        target = args[0]
        if not isinstance(target, Variable):
            self._fail("Target of '++' or '--' must be a variable", target.token)
        fetch = f"{target.path} {target.get_op}"
        update = f"{target.path} dup {target.get_op} 1 {op} {target.put_op}"

        code = f"{fetch} {update}" if post else f"{update} {fetch}"
        return Expr(code, target.token)

    def pre_inc(self, args: list[Any]) -> Expr:
        """Generates pre-increment expression instruction payload."""
        return self._apply_inc_dec(args, "+")

    def post_inc(self, args: list[Any]) -> Expr:
        """Generates post-increment expression instruction payload."""
        return self._apply_inc_dec(args, "+", post=True)

    def pre_dec(self, args: list[Any]) -> Expr:
        """Generates pre-decrement expression instruction payload."""
        return self._apply_inc_dec(args, "-")

    def post_dec(self, args: list[Any]) -> Expr:
        """Generates post-decrement expression instruction payload."""
        return self._apply_inc_dec(args, "-", post=True)

    def deref(self, args: list[Any]) -> Expr:
        """Generates stack dereference expression payload."""
        operand = args[0]
        return Expr(f'{operand.code} \\"/stack.%s\\" sprintf1s get', operand.token)

    def mem_deref(self, args: list[Any]) -> Expr:
        """Generates memory dereference expression payload."""
        operand = args[0]
        return Expr(f'{operand.code} \\"/memory.%s\\" sprintf1s get', operand.token)

    def bin_op(self, args: list[Any]) -> Expr | Number:
        """Generates binary arithmetic or logical comparison expression payload."""
        left, op, right = args

        rpn_op = BINOP_TABLE.get(op.value)
        if rpn_op is None:
            self._fail(f"operator '{op.value}' not supported by this backend", op)
        if rpn_op in ("/", "%") and getattr(right, "value", None) == 0:
            self._fail("division by zero", right.token)

        if isinstance(left, Number) and isinstance(right, Number):
            func = BINOP_FUNCS[rpn_op]
            result = func(left.value, right.value)
            if rpn_op in COMPARISON_OPS:
                result = int(result)
            return Number(result, op)

        return Expr(f"{left.code} {right.code} {rpn_op}", op)

    def neg(self, args: list[Any]) -> Number | Expr:
        """Generates unary negation expression payload."""
        operand = args[0]
        if isinstance(operand, Number):
            return Number(-operand.value, operand.token)
        # FIXME: rpn has instruction to change sign/neg.
        return Expr(f"0 {operand.code} -", operand.token)

    def bit_not(self, args: list[Any]) -> Expr | Number:
        """Generates bitwise not expression payload."""
        operand = args[0]
        if isinstance(operand, Number) and isinstance(operand.value, int):
            return Number(~operand.value, operand.token)
        return Expr(f"{operand.code} bitnot", operand.token)

    def log_not(self, args: list[Any]) -> Expr | Number:
        """Generates logical NOT expression payload."""
        operand = args[0]
        if isinstance(operand, Number):
            return Number(int(not operand.value), operand.token)
        return Expr(f"{operand.code} ${{__rpn_not}}", operand.token)

    def num(self, args: list[Any]) -> Number:
        """Extracts numeric valur from literal token."""
        return self._number(args[0])

    def hexadecimal(self, args: list[Any]) -> Number:
        """Parses hexadecimal token into a NUmber operand instance."""
        return Number(int(args[0].value, base=16), args[0])

    def label_addr(self, args: list[Any]) -> Number:
        """Resolves label target address into a Number operand instance."""
        return Number(self.resolve_address(args[0]), args[0])

    def local_var(self, args: list[Any]) -> Variable:
        """Creates a local Variable operand instance."""
        return Variable("local", str(args[0]), args[0])

    def global_var(self, args: list[Any]) -> Variable:
        """Creates a global Variable operand instance."""
        return Variable("global", str(args[0]), args[0])

    def console_var(self, args: list[Any]) -> Variable:
        """Creates a cvar Variable operand instance."""
        return Variable("cvar", str(args[0]), args[0])

    def reg_sp(self, args: list[Any]) -> Variable:
        """Generates a stack pointer Variable operand instance."""
        return Variable("global", "stack.pointer", args[0])

    def read_var(self, args: list[Any]) -> Variable:
        """Passes through read Variable operand instance."""
        return args[0]

    def expr(self, args: list[Any]) -> Any:
        """Passes through expression operand payload."""
        return args[0]

    def push_list(self, children: list[Any]) -> list[Any]:
        """Transforms child push operand, validating tokens."""
        items = []
        for child in children:
            item = self._operand(child)
            if isinstance(item, Token):
                self._fail(f"unexpected token '{item.value}' in push list", item)
            items.append(item)
        return items
