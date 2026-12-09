from .tokens import TokenType
from .ast import (
    Program, ExprStmt, BlockStmt, VarDecl, LetDecl, Assign,
    FuncDecl, IfStmt, ForStmt, WhileStmt, ReturnStmt,
    BinaryOp, UnaryOp, Call, Var, Number, StringLiteral, Boolean,
    NilLiteral, PrintExpr,
)

class ParseError(Exception):
    def __init__(self, msg, line):
        self.msg = msg
        self.line = line
        super().__init__(f"Parse error at line {line}: {msg}")

class Parser:
    def __init__(self, tokenizer):
        self.tokenizer = tokenizer
        self.current = None
        self._advance()

    def _advance(self):
        self.current = self.tokenizer.next_token()

    def _expect(self, ttype, msg):
        if self.current.type != ttype:
            raise ParseError(msg, self.current.line)
        self._advance()

    def _match(self, *ttypes):
        if self.current.type in ttypes:
            tok = self.current
            self._advance()
            return True
        return False

    def parse(self):
        stmts = []
        while self.current.type != TokenType.EOF:
            stmts.append(self._parse_stmt())
        return Program(stmts)

    def _parse_stmt(self):
        if self.current.type == TokenType.LET:
            return self._parse_let_decl()
        if self.current.type == TokenType.VAR:
            return self._parse_var_decl()
        if self.current.type == TokenType.FN:
            return self._parse_func_decl()
        if self.current.type == TokenType.IF:
            return self._parse_if()
        if self.current.type == TokenType.FOR:
            return self._parse_for()
        if self.current.type == TokenType.WHILE:
            return self._parse_while()
        if self.current.type == TokenType.RETURN:
            return self._parse_return()
        if self.current.type == TokenType.LBRACE:
            return self._parse_block()

        return self._parse_expr_stmt()

    def _parse_expr_stmt(self):
        expr = self._parse_expr()
        self._expect(TokenType.SEMICOLON, "Expected ';' after expression")
        return ExprStmt(expr)

    def _parse_let_decl(self):
        self._advance()
        name = self.current.value
        self._expect(TokenType.IDENT, "Expected variable name after 'let'")
        self._expect(TokenType.EQ, "Expected '=' after variable name")
        init = self._parse_expr()
        self._expect(TokenType.SEMICOLON, "Expected ';' after declaration")
        return LetDecl(name, init)

    def _parse_var_decl(self):
        self._advance()
        name = self.current.value
        self._expect(TokenType.IDENT, "Expected variable name after 'var'")
        self._expect(TokenType.EQ, "Expected '=' after variable name")
        init = self._parse_expr()
        self._expect(TokenType.SEMICOLON, "Expected ';' after declaration")
        return VarDecl(name, init)

    def _parse_func_decl(self):
        self._advance()
        name = self.current.value
        self._expect(TokenType.IDENT, "Expected function name after 'fn'")
        self._expect(TokenType.LPAREN, "Expected '(' after function name")
        params = []
        if self.current.type != TokenType.RPAREN:
            params.append(self.current.value)
            self._expect(TokenType.IDENT, "Expected parameter name")
            while self.current.type == TokenType.COMMA:
                self._advance()
                params.append(self.current.value)
                self._expect(TokenType.IDENT, "Expected parameter name")
        self._expect(TokenType.RPAREN, "Expected ')' after parameters")
        body = self._parse_block()
        return FuncDecl(name, params, body)

    def _parse_block(self):
        self._expect(TokenType.LBRACE, "Expected '{'")
        stmts = []
        while self.current.type != TokenType.RBRACE:
            stmts.append(self._parse_stmt())
        self._expect(TokenType.RBRACE, "Expected '}'")
        return BlockStmt(stmts)

    def _parse_if(self):
        self._advance()
        self._expect(TokenType.LPAREN, "Expected '(' after 'if'")
        cond = self._parse_expr()
        self._expect(TokenType.RPAREN, "Expected ')' after condition")
        then_branch = self._parse_block()
        else_branch = None
        if self.current.type == TokenType.ELSE:
            self._advance()
            else_branch = self._parse_block()
        return IfStmt(cond, then_branch, else_branch)

    def _parse_for(self):
        self._advance()
        self._expect(TokenType.LPAREN, "Expected '(' after 'for'")
        loop_kind = "let"
        if self.current.type == TokenType.LET:
            self._advance()
        elif self.current.type == TokenType.VAR:
            loop_kind = "var"
            self._advance()
        else:
            raise ParseError("Expected 'let' or 'var' in for loop", self.current.line)
        loop_var = self.current.value
        self._expect(TokenType.IDENT, "Expected loop variable name")
        self._expect(TokenType.EQ, "Expected '=' after loop variable")
        start_expr = self._parse_expr()
        self._expect(TokenType.SEMICOLON, "Expected ';' after start expression")
        cond = self._parse_expr()
        self._expect(TokenType.SEMICOLON, "Expected ';' after condition")
        update = self._parse_expr()
        self._expect(TokenType.RPAREN, "Expected ')' after update")
        body = self._parse_block()
        return ForStmt(loop_var, loop_kind, start_expr, cond, update, body)

    def _parse_while(self):
        self._advance()
        self._expect(TokenType.LPAREN, "Expected '(' after 'while'")
        cond = self._parse_expr()
        self._expect(TokenType.RPAREN, "Expected ')' after condition")
        body = self._parse_block()
        return WhileStmt(cond, body)

    def _parse_return(self):
        self._advance()
        value = self._parse_expr()
        self._expect(TokenType.SEMICOLON, "Expected ';' after return")
        return ReturnStmt(value)

    def _parse_expr(self):
        return self._parse_or()

    def _parse_or(self):
        left = self._parse_and()
        while self.current.type == TokenType.OR:
            op = self.current.value
            self._advance()
            right = self._parse_and()
            left = BinaryOp(op, left, right)
        return left

    def _parse_and(self):
        left = self._parse_comparison()
        while self.current.type == TokenType.AND:
            op = self.current.value
            self._advance()
            right = self._parse_comparison()
            left = BinaryOp(op, left, right)
        return left

    def _parse_comparison(self):
        left = self._parse_additive()
        while self.current.type in (TokenType.EQEQ, TokenType.NEQ, TokenType.LT,
                                      TokenType.GT, TokenType.LTE, TokenType.GTE):
            op = self.current.value
            self._advance()
            right = self._parse_additive()
            left = BinaryOp(op, left, right)
        return left

    def _parse_additive(self):
        left = self._parse_multiplicative()
        while self.current.type in (TokenType.PLUS, TokenType.MINUS):
            op = self.current.value
            self._advance()
            right = self._parse_multiplicative()
            left = BinaryOp(op, left, right)
        return left

    def _parse_multiplicative(self):
        left = self._parse_pow()
        while self.current.type in (TokenType.STAR, TokenType.SLASH, TokenType.PERCENT):
            op = self.current.value
            self._advance()
            right = self._parse_pow()
            left = BinaryOp(op, left, right)
        return left

    def _parse_pow(self):
        left = self._parse_unary()
        while self.current.type == TokenType.STARSTAR:
            op = self.current.value
            self._advance()
            right = self._parse_unary()
            left = BinaryOp(op, left, right)
        return left

    def _parse_unary(self):
        if self.current.type == TokenType.MINUS:
            op = self.current.value
            self._advance()
            right = self._parse_unary()
            return UnaryOp(op, right)
        if self.current.type == TokenType.NOT:
            op = self.current.value
            self._advance()
            right = self._parse_unary()
            return UnaryOp(op, right)
        return self._parse_call()

    def _parse_call(self):
        expr = self._parse_primary()
        while self.current.type == TokenType.LPAREN:
            self._advance()
            args = []
            if self.current.type != TokenType.RPAREN:
                args.append(self._parse_expr())
                while self.current.type == TokenType.COMMA:
                    self._advance()
                    args.append(self._parse_expr())
            self._expect(TokenType.RPAREN, "Expected ')' after arguments")
            expr = Call(expr, args)
        return expr

    def _parse_primary(self):
        if self.current.type == TokenType.NUMBER:
            val = self.current.value
            self._advance()
            return Number(val)
        if self.current.type == TokenType.STRING:
            val = self.current.value
            self._advance()
            return StringLiteral(val)
        if self.current.type == TokenType.TRUE:
            self._advance()
            return Boolean(True)
        if self.current.type == TokenType.FALSE:
            self._advance()
            return Boolean(False)
        if self.current.type == TokenType.NIL:
            self._advance()
            return NilLiteral()
        if self.current.type == TokenType.PRINT:
            self._advance()
            self._expect(TokenType.LPAREN, "Expected '(' after 'print'")
            expr = self._parse_expr()
            self._expect(TokenType.RPAREN, "Expected ')' after print argument")
            return PrintExpr(expr)
        if self.current.type == TokenType.IDENT:
            name = self.current.value
            self._advance()
            if self.current.type == TokenType.EQ:
                self._advance()
                value = self._parse_expr()
                return Assign(name, value)
            return Var(name)
        if self.current.type == TokenType.LPAREN:
            self._advance()
            expr = self._parse_expr()
            self._expect(TokenType.RPAREN, "Expected ')'")
            return expr

        raise ParseError(f"Unexpected token '{self.current.value}'", self.current.line)
