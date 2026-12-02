"""场景语言词法分析器。

保留每个 token 的字符偏移与行列坐标；注释以 ``#`` 起始到行尾。
"""

from __future__ import annotations

from dataclasses import dataclass

from .ast_nodes import Span


KEYWORDS = {
    "scene", "assign", "to", "share", "token", "if", "then", "else",
    "move", "wait", "at", "check", "within", "probe", "switch", "play",
    "true", "false", "and", "or", "not",
}

PUNCT = {"{", "}", ";", ",", ".", "(", ")", "==", "!=", "<=", ">=", "<", ">", "="}


class LexError(ValueError):
    def __init__(self, message: str, span: Span):
        super().__init__(message)
        self.message = message
        self.span = span


@dataclass
class Token:
    kind: str  # 'ident' | 'number' | 'bool' | 'punct' | 'keyword'
    text: str
    span: Span

    @property
    def is_keyword(self) -> bool:
        return self.kind == "keyword"


def _line_col(text: str, offset: int) -> tuple[int, int]:
    line = text.count("\n", 0, offset) + 1
    last_nl = text.rfind("\n", 0, offset)
    col = offset - last_nl  # 最后一个换行之后的字符数 + 1（last_nl=-1 时 offset+1）
    return line, col


def make_span(text: str, start: int, end: int) -> Span:
    line, col = _line_col(text, start)
    if end > start:  # 结束列按最后一个字符（含）计
        end_line, end_col = _line_col(text, end - 1)
    else:
        end_line, end_col = _line_col(text, end)
    return Span(start=start, end=end, line=line, col=col,
                end_line=end_line, end_col=end_col)


def tokenize(text: str) -> list[Token]:
    tokens: list[Token] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch in " \t\r\n":
            i += 1
            continue
        if ch == "#":  # 行注释
            while i < n and text[i] != "\n":
                i += 1
            continue
        start = i
        if ch.isdigit() or (ch == "-" and i + 1 < n and text[i + 1].isdigit()):
            j = i + 1
            while j < n and (text[j].isdigit() or text[j] == "."):
                j += 1
            raw = text[start:j]
            tokens.append(Token("number", raw, make_span(text, start, j)))
            i = j
            continue
        if ch.isalpha() or ch == "_" or "一" <= ch <= "鿿":
            j = i + 1
            while j < n and (text[j].isalnum() or text[j] == "_"
                             or "一" <= text[j] <= "鿿"):
                j += 1
            raw = text[start:j]
            kind = "keyword" if raw in KEYWORDS else "ident"
            tokens.append(Token(kind, raw, make_span(text, start, j)))
            i = j
            continue
        two = text[i:i + 2]
        if two in ("==", "!=", "<=", ">="):
            tokens.append(Token("punct", two, make_span(text, start, i + 2)))
            i += 2
            continue
        if ch in PUNCT:
            tokens.append(Token("punct", ch, make_span(text, start, i + 1)))
            i += 1
            continue
        raise LexError(f"无法识别的字符 {ch!r}", make_span(text, start, start + 1))
    tokens.append(Token("eof", "", make_span(text, n, n)))
    return tokens
