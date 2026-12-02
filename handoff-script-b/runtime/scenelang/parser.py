"""场景语言递归下降解析器。

解析 ``examples/source.txt`` 所用的小型场景语言，并支持为第二个脚本
扩展的设备动作语句。解析结果 :class:`Scene` 保留完整源码文本与每个节点
的坐标，缩减编译按节点区间逐字截取。
"""

from __future__ import annotations

from .ast_nodes import (
    AssignStmt, BinaryExpr, CheckStmt, IfStmt, LiteralExpr, MoveStmt,
    PlayStmt, ProbeDecl, RefExpr, Scene, ShareTokenStmt, Span, SwitchStmt,
    UnaryExpr, WaitStmt, Node,
)
from .lexer import Token, tokenize, make_span


class ParseError(ValueError):
    def __init__(self, message: str, span: Span | None = None):
        super().__init__(message)
        self.message = message
        self.span = span


class Parser:
    def __init__(self, text: str, source_name: str = "source.txt"):
        self.text = text
        self.source_name = source_name
        self.tokens = tokenize(text)
        self.pos = 0
        self._seq = 0

    # ---- 基础工具 ----------------------------------------------------

    def _new_id(self, prefix: str = "n") -> str:
        self._seq += 1
        return f"{prefix}{self._seq}"

    def _peek(self) -> Token:
        return self.tokens[self.pos]

    def _at_end(self) -> bool:
        return self._peek().kind == "eof"

    def _advance(self) -> Token:
        tok = self.tokens[self.pos]
        if tok.kind != "eof":
            self.pos += 1
        return tok

    def _expect_keyword(self, word: str) -> Token:
        tok = self._peek()
        if tok.kind == "keyword" and tok.text == word:
            return self._advance()
        raise ParseError(f"期望关键字 {word!r}，实际为 {tok.text!r}", tok.span)

    def _expect_punct(self, punct: str) -> Token:
        tok = self._peek()
        if tok.kind == "punct" and tok.text == punct:
            return self._advance()
        raise ParseError(f"期望符号 {punct!r}，实际为 {tok.text!r}", tok.span)

    def _expect_ident(self, what: str = "名称") -> Token:
        tok = self._peek()
        if tok.kind == "ident":
            return self._advance()
        raise ParseError(f"期望{what}，实际为 {tok.text!r}", tok.span)

    def _span_from(self, first: Token, last: Token) -> Span:
        return make_span(self.text, first.span.start, last.span.end)

    def _attach(self, node: Node) -> Node:
        node._verbatim = self.text[node.span.start:node.span.end]
        return node

    def _literal_value(self, tok: Token):
        if tok.kind == "number":
            if "." in tok.text:
                return float(tok.text)
            return int(tok.text)
        if tok.kind == "keyword" and tok.text in ("true", "false"):
            return tok.text == "true"
        return tok.text  # 地点/对象名按字符串字面量处理

    # ---- 入口 --------------------------------------------------------

    def parse(self) -> Scene:
        scene_tok = self._expect_keyword("scene")
        name_tok = self._expect_ident("场景名")
        self._expect_punct("{")
        body: list[Node] = []
        probes: list[ProbeDecl] = []
        while not (self._peek().kind == "punct" and self._peek().text == "}"):
            if self._at_end():
                raise ParseError("场景块缺少结束符 '}'", self._peek().span)
            stmt = self._parse_statement()
            body.append(stmt)
            # 语句之间允许分号；也允许直接相邻（换行分隔）
            if self._peek().kind == "punct" and self._peek().text == ";":
                self._advance()
        close = self._expect_punct("}")
        scene_span = self._span_from(scene_tok, close)
        scene = Scene(
            id=self._new_id("scene"), span=scene_span, name=name_tok.text,
            body=body, probes=probes, source_text=self.text,
            source_name=self.source_name,
        )
        # 顶层 probe 声明
        while not self._at_end():
            if self._peek().kind == "punct" and self._peek().text == ";":
                self._advance()
                continue
            if self._peek().kind == "keyword" and self._peek().text == "probe":
                probes.append(self._parse_probe())
            else:
                tok = self._peek()
                raise ParseError(f"场景块之后只允许 probe 声明，遇到 {tok.text!r}", tok.span)
        scene.probes = probes
        for p in probes:
            p._scene = scene
        return self._attach(scene)  # type: ignore[return-value]

    # ---- 语句 --------------------------------------------------------

    def _parse_statement(self) -> Node:
        tok = self._peek()
        if tok.kind == "keyword":
            if tok.text == "assign":
                return self._parse_assign()
            if tok.text == "share":
                return self._parse_share()
            if tok.text == "if":
                return self._parse_if()
            if tok.text == "move":
                return self._parse_move()
            if tok.text == "wait":
                return self._parse_wait()
            if tok.text == "check":
                return self._parse_check()
            if tok.text == "switch":
                return self._parse_switch()
            if tok.text == "play":
                return self._parse_play()
        raise ParseError(f"无法识别的语句起始 {tok.text!r}", tok.span)

    def _parse_assign(self) -> AssignStmt:
        first = self._advance()  # assign
        targets: list[str] = []
        targets.append(self._expect_ident("演员名").text)
        while self._peek().kind == "punct" and self._peek().text == ",":
            self._advance()
            targets.append(self._expect_ident("演员名").text)
        self._expect_keyword("to")
        value_tok = self._parse_value_token()
        span = self._span_from(first, value_tok)
        node = AssignStmt(id=self._new_id(), span=span, targets=targets,
                          value=self._literal_value(value_tok), value_raw=value_tok.text)
        return self._attach(node)  # type: ignore[return-value]

    def _parse_share(self) -> ShareTokenStmt:
        first = self._advance()  # share
        self._expect_keyword("token")
        name_tok = self._expect_ident("共享对象名")
        initial = None
        initial_raw = None
        last = name_tok
        if self._peek().kind == "punct" and self._peek().text == "=":
            self._advance()
            init_tok = self._parse_value_token()
            initial = self._literal_value(init_tok)
            initial_raw = init_tok.text
            last = init_tok
        span = self._span_from(first, last)
        node = ShareTokenStmt(id=self._new_id(), span=span, name=name_tok.text,
                              initial=initial, initial_raw=initial_raw)
        return self._attach(node)  # type: ignore[return-value]

    def _parse_if(self) -> IfStmt:
        first = self._advance()  # if
        condition = self._parse_expr()
        self._expect_keyword("then")
        then_stmt = self._parse_action_statement()
        else_stmt = None
        if self._peek().kind == "keyword" and self._peek().text == "else":
            self._advance()
            else_stmt = self._parse_action_statement()
            last = Token("punct", "", else_stmt.span)
        span = make_span(self.text, first.span.start,
                         (else_stmt or then_stmt).span.end)
        node = IfStmt(id=self._new_id(), span=span, condition=condition,
                      then_stmt=then_stmt, else_stmt=else_stmt)
        return self._attach(node)  # type: ignore[return-value]

    def _parse_action_statement(self) -> Node:
        tok = self._peek()
        if tok.kind == "keyword" and tok.text in ("move", "switch", "play"):
            return self._parse_statement()
        raise ParseError("then 之后只能是 move/switch/play 动作语句", tok.span)

    def _parse_move(self) -> MoveStmt:
        first = self._advance()
        token_tok = self._expect_ident("共享对象名")
        value_tok = self._parse_value_token()
        span = self._span_from(first, value_tok)
        node = MoveStmt(id=self._new_id(), span=span, token=token_tok.text,
                        value=self._literal_value(value_tok), value_raw=value_tok.text)
        return self._attach(node)  # type: ignore[return-value]

    def _parse_wait(self) -> WaitStmt:
        first = self._advance()
        actor_tok = self._expect_ident("演员名")
        self._expect_keyword("at")
        token_tok = self._expect_ident("地点/对象名")
        span = self._span_from(first, token_tok)
        node = WaitStmt(id=self._new_id(), span=span, actor=actor_tok.text,
                        token=token_tok.text)
        return self._attach(node)  # type: ignore[return-value]

    def _parse_check(self) -> CheckStmt:
        first = self._advance()
        metric_tok = self._expect_ident("计时指标名")
        self._expect_keyword("within")
        bound_tok = self._peek()
        if bound_tok.kind != "number":
            raise ParseError("within 后需要数字上界", bound_tok.span)
        self._advance()
        span = self._span_from(first, bound_tok)
        node = CheckStmt(id=self._new_id(), span=span, metric=metric_tok.text,
                         bound=float(bound_tok.text))
        return self._attach(node)  # type: ignore[return-value]

    def _parse_switch(self) -> SwitchStmt:
        first = self._advance()
        obj_tok = self._expect_ident("设备名")
        value_tok = self._parse_value_token()
        span = self._span_from(first, value_tok)
        node = SwitchStmt(id=self._new_id(), span=span, object_name=obj_tok.text,
                          value=self._literal_value(value_tok), value_raw=value_tok.text)
        return self._attach(node)  # type: ignore[return-value]

    def _parse_play(self) -> PlayStmt:
        first = self._advance()
        obj_tok = self._expect_ident("媒体对象名")
        value_tok = self._parse_value_token()
        span = self._span_from(first, value_tok)
        node = PlayStmt(id=self._new_id(), span=span, object_name=obj_tok.text,
                        value=self._literal_value(value_tok), value_raw=value_tok.text)
        return self._attach(node)  # type: ignore[return-value]

    def _parse_probe(self) -> ProbeDecl:
        first = self._advance()  # probe
        names = [self._expect_ident("观测名").text]
        while self._peek().kind == "punct" and self._peek().text == ",":
            self._advance()
            names.append(self._expect_ident("观测名").text)
        last_tok = self.tokens[self.pos - 1]
        span = self._span_from(first, last_tok)
        node = ProbeDecl(id=self._new_id(), span=span, names=names)
        return self._attach(node)  # type: ignore[return-value]

    def _parse_value_token(self) -> Token:
        tok = self._peek()
        if tok.kind in ("ident", "number") or (tok.kind == "keyword"
                                               and tok.text in ("true", "false")):
            self._advance()
            return tok
        raise ParseError(f"需要字面量值（地点/数字/布尔），实际为 {tok.text!r}", tok.span)

    # ---- 表达式（简单优先级）------------------------------------------

    def _parse_expr(self) -> Node:
        return self._parse_or()

    def _parse_or(self) -> Node:
        left = self._parse_and()
        while self._peek().kind == "keyword" and self._peek().text == "or":
            op_tok = self._advance()
            right = self._parse_and()
            left = BinaryExpr(id=self._new_id(),
                             span=make_span(self.text, left.span.start, right.span.end),
                             op="or", left=left, right=right)
            self._attach(left)
        return left

    def _parse_and(self) -> Node:
        left = self._parse_not()
        while self._peek().kind == "keyword" and self._peek().text == "and":
            self._advance()
            right = self._parse_not()
            left = BinaryExpr(id=self._new_id(),
                             span=make_span(self.text, left.span.start, right.span.end),
                             op="and", left=left, right=right)
            self._attach(left)
        return left

    def _parse_not(self) -> Node:
        if self._peek().kind == "keyword" and self._peek().text == "not":
            first = self._advance()
            operand = self._parse_not()
            node = UnaryExpr(id=self._new_id(),
                             span=make_span(self.text, first.span.start, operand.span.end),
                             op="not", operand=operand)
            return self._attach(node)  # type: ignore[return-value]
        return self._parse_comparison()

    def _parse_comparison(self) -> Node:
        left = self._parse_primary()
        tok = self._peek()
        if tok.kind == "punct" and tok.text in ("==", "!=", "<", "<=", ">", ">="):
            self._advance()
            right = self._parse_primary()
            op = {"==": "eq", "!=": "ne", "<": "lt", "<=": "le",
                  ">": "gt", ">=": "ge"}[tok.text]
            node = BinaryExpr(id=self._new_id(),
                              span=make_span(self.text, left.span.start, right.span.end),
                              op=op, left=left, right=right)
            return self._attach(node)  # type: ignore[return-value]
        return left

    def _parse_primary(self) -> Node:
        tok = self._peek()
        if tok.kind == "punct" and tok.text == "(":
            self._advance()
            expr = self._parse_expr()
            self._expect_punct(")")
            return expr
        if tok.kind == "number":
            self._advance()
            value = float(tok.text) if "." in tok.text else int(tok.text)
            node = LiteralExpr(id=self._new_id(), span=tok.span, value=value, raw=tok.text)
            return self._attach(node)  # type: ignore[return-value]
        if tok.kind == "keyword" and tok.text in ("true", "false"):
            self._advance()
            node = LiteralExpr(id=self._new_id(), span=tok.span,
                               value=tok.text == "true", raw=tok.text)
            return self._attach(node)  # type: ignore[return-value]
        if tok.kind == "ident":
            self._advance()
            parts = [tok.text]
            last = tok
            while self._peek().kind == "punct" and self._peek().text == ".":
                dot = self._advance()
                name_tok = self._expect_ident("字段名")
                parts.append(name_tok.text)
                last = name_tok
            span = self._span_from(tok, last)
            node = RefExpr(id=self._new_id(), span=span, parts=tuple(parts))
            return self._attach(node)  # type: ignore[return-value]
        raise ParseError(f"表达式中遇到无法处理的 token {tok.text!r}", tok.span)


def parse_scene(text: str | bytes, source_name: str = "source.txt") -> Scene:
    if isinstance(text, bytes):
        text = text.decode("utf-8")
    return Parser(text, source_name).parse()
