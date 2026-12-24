from pygments.style import Style
from pygments.token import (
    Comment,
    Error,
    Keyword,
    Name,
    Number,
    Operator,
    Punctuation,
    String,
    Token,
)


class XonoticLight(Style):
    background_color = "#ebe7e4"
    highlight_color = "#dde0e7"
    styles = {
        Token: "#1f2430",
        Comment: "italic #666e7f",
        Keyword: "#b24a00",
        Name.Builtin: "#b24a00",
        Name.Function: "#1a5fa8",
        Name.Class: "#1a5fa8",
        Name.Label: "#1a5fa8",
        Name.Namespace: "#1a5fa8",
        Name.Variable: "#9a5a4c",
        String: "#3d7a2a",
        Number: "#8a6100",
        Operator: "#4d5566",
        Punctuation: "#4d5566",
        Error: "#b3261e",
    }


class XonoticDark(Style):
    background_color = "#111724"
    highlight_color = "#1b2638"
    styles = {
        Token: "#d8e2f0",
        Comment: "italic #8793a8",
        Keyword: "#f08a2c",
        Name.Builtin: "#f08a2c",
        Name.Function: "#80b9f3",
        Name.Class: "#80b9f3",
        Name.Label: "#80b9f3",
        Name.Namespace: "#80b9f3",
        Name.Variable: "#e8c4b8",
        String: "#9fd07a",
        Number: "#f2c46d",
        Operator: "#a3aec2",
        Punctuation: "#a3aec2",
        Error: "#f0655a",
    }
