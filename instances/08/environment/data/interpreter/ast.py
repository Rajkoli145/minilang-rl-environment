class ASTNode:
    pass

class Program(ASTNode):
    def __init__(self, stmts):
        self.stmts = stmts

class ExprStmt(ASTNode):
    def __init__(self, expr):
        self.expr = expr

class BlockStmt(ASTNode):
    def __init__(self, stmts):
        self.stmts = stmts

class VarDecl(ASTNode):
    def __init__(self, name, init):
        self.name = name
        self.init = init

class LetDecl(ASTNode):
    def __init__(self, name, init):
        self.name = name
        self.init = init

class Assign(ASTNode):
    def __init__(self, name, value):
        self.name = name
        self.value = value

class FuncDecl(ASTNode):
    def __init__(self, name, params, body):
        self.name = name
        self.params = params
        self.body = body

class IfStmt(ASTNode):
    def __init__(self, cond, then_branch, else_branch):
        self.cond = cond
        self.then_branch = then_branch
        self.else_branch = else_branch

class ForStmt(ASTNode):
    def __init__(self, loop_var, loop_kind, start_expr, cond, update, body):
        self.loop_var = loop_var
        self.loop_kind = loop_kind
        self.start_expr = start_expr
        self.cond = cond
        self.update = update
        self.body = body

class WhileStmt(ASTNode):
    def __init__(self, cond, body):
        self.cond = cond
        self.body = body

class ReturnStmt(ASTNode):
    def __init__(self, value):
        self.value = value

class BinaryOp(ASTNode):
    def __init__(self, op, left, right):
        self.op = op
        self.left = left
        self.right = right

class UnaryOp(ASTNode):
    def __init__(self, op, right):
        self.op = op
        self.right = right

class Call(ASTNode):
    def __init__(self, callee, args):
        self.callee = callee
        self.args = args

class Var(ASTNode):
    def __init__(self, name):
        self.name = name

class Number(ASTNode):
    def __init__(self, value):
        self.value = value

class StringLiteral(ASTNode):
    def __init__(self, value):
        self.value = value

class Boolean(ASTNode):
    def __init__(self, value):
        self.value = value

class NilLiteral(ASTNode):
    pass

class PrintExpr(ASTNode):
    def __init__(self, expr):
        self.expr = expr
