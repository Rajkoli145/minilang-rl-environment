from .tokens import Token, TokenType

KEYWORDS = {
    "let": TokenType.LET,
    "var": TokenType.VAR,
    "fn": TokenType.FN,
    "if": TokenType.IF,
    "else": TokenType.ELSE,
    "for": TokenType.FOR,
    "in": TokenType.IN,
    "while": TokenType.WHILE,
    "return": TokenType.RETURN,
    "and": TokenType.AND,
    "or": TokenType.OR,
    "not": TokenType.NOT,
    "true": TokenType.TRUE,
    "false": TokenType.FALSE,
    "nil": TokenType.NIL,
    "print": TokenType.PRINT,
}

SINGLE_CHAR_TOKENS = {
    "(": TokenType.LPAREN,
    ")": TokenType.RPAREN,
    "{": TokenType.LBRACE,
    "}": TokenType.RBRACE,
    ";": TokenType.SEMICOLON,
    ",": TokenType.COMMA,
    "+": TokenType.PLUS,
    "-": TokenType.MINUS,
    "*": TokenType.STAR,
    "/": TokenType.SLASH,
    "%": TokenType.PERCENT,
}

class Lexer:
    def __init__(self, source):
        self.source = source
        self.pos = 0
        self.line = 1

    def _peek(self):
        if self.pos < len(self.source):
            return self.source[self.pos]
        return "\0"

    def _advance(self):
        ch = self.source[self.pos]
        self.pos += 1
        return ch

    def _match(self, expected):
        if self.pos >= len(self.source):
            return False
        if self.source[self.pos] != expected:
            return False
        self.pos += 1
        return True

    def _skip_whitespace(self):
        while self.pos < len(self.source) and self.source[self.pos] in " \t\r\n":
            if self.source[self.pos] == "\n":
                self.line += 1
            self.pos += 1

    def _skip_line_comment(self):
        while self.pos < len(self.source) and self.source[self.pos] != "\n":
            self.pos += 1

    def _read_number(self):
        start = self.pos - 1
        while self.pos < len(self.source) and self.source[self.pos].isdigit():
            self.pos += 1
        return self.source[start:self.pos]

    def _read_string(self, quote):
        start = self.pos
        while self.pos < len(self.source):
            if self.source[self.pos] == quote:
                val = self.source[start:self.pos]
                self.pos += 1
                return val
            if self.source[self.pos] == "\n":
                self.line += 1
            self.pos += 1
        val = self.source[start:self.pos]
        return val

    def _read_ident(self):
        start = self.pos - 1
        while self.pos < len(self.source) and (self.source[self.pos].isalnum() or self.source[self.pos] == "_"):
            self.pos += 1
        return self.source[start:self.pos]

    def next_token(self):
        while self.pos < len(self.source):
            ch = self._advance()

            if ch in " \t\r":
                self._skip_whitespace()
                continue
            if ch == "\n":
                self.line += 1
                continue
            if ch == "#":
                self._skip_line_comment()
                continue

            if ch in "\"'":
                val = self._read_string(ch)
                return Token(TokenType.STRING, val, self.line)

            if ch == "." and self._match("."):
                return Token(TokenType.DOTDOT, "..", self.line)

            if ch == "=" and self._match("="):
                return Token(TokenType.EQEQ, "==", self.line)
            if ch == "=":
                return Token(TokenType.EQ, "=", self.line)
            if ch == "!" and self._match("="):
                return Token(TokenType.NEQ, "!=", self.line)
            if ch == "<" and self._match("="):
                return Token(TokenType.LTE, "<=", self.line)
            if ch == "<":
                return Token(TokenType.LT, "<", self.line)
            if ch == ">" and self._match("="):
                return Token(TokenType.GTE, ">=", self.line)
            if ch == ">":
                return Token(TokenType.GT, ">", self.line)
            if ch == "*" and self._match("*"):
                return Token(TokenType.STARSTAR, "**", self.line)

            if ch in SINGLE_CHAR_TOKENS:
                return Token(SINGLE_CHAR_TOKENS[ch], ch, self.line)

            if ch.isdigit():
                num = self._read_number()
                return Token(TokenType.NUMBER, int(num), self.line)

            if ch.isalpha() or ch == "_":
                ident = self._read_ident()
                ttype = KEYWORDS.get(ident, TokenType.IDENT)
                return Token(ttype, ident, self.line)

            raise SyntaxError(f"Unexpected character '{ch}' at line {self.line}")

        return Token(TokenType.EOF, None, self.line)
