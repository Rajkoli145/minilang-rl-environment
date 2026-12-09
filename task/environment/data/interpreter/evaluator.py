from .ast import (
    Program, ExprStmt, BlockStmt, VarDecl, LetDecl, Assign,
    FuncDecl, IfStmt, ForStmt, WhileStmt, ReturnStmt,
    BinaryOp, UnaryOp, Call, Var, Number, StringLiteral, Boolean,
    NilLiteral, PrintExpr,
)
from .environment import Environment

MAX_RECURSION_DEPTH = 200

class Return(Exception):
    def __init__(self, value):
        self.value = value

class Function:
    def __init__(self, closure, params, body):
        self.closure = closure
        self.params = params
        self.body = body

class Evaluator:
    def __init__(self):
        self.output = []
        self.recursion_depth = 0

    def evaluate(self, program):
        env = Environment()
        for stmt in program.stmts:
            self._execute(stmt, env)

    def _execute(self, stmt, env):
        if isinstance(stmt, ExprStmt):
            self._evaluate(stmt.expr, env)
        elif isinstance(stmt, BlockStmt):
            self._execute_block(stmt, env)
        elif isinstance(stmt, VarDecl):
            self._execute_var_decl(stmt, env)
        elif isinstance(stmt, LetDecl):
            self._execute_let_decl(stmt, env)
        elif isinstance(stmt, Assign):
            self._execute_assign(stmt, env)
        elif isinstance(stmt, FuncDecl):
            self._execute_func_decl(stmt, env)
        elif isinstance(stmt, IfStmt):
            self._execute_if(stmt, env)
        elif isinstance(stmt, ForStmt):
            self._execute_for(stmt, env)
        elif isinstance(stmt, WhileStmt):
            self._execute_while(stmt, env)
        elif isinstance(stmt, ReturnStmt):
            self._execute_return(stmt, env)
        else:
            raise RuntimeError(f"Unknown statement type: {type(stmt)}")

    def _execute_block(self, stmt, env):
        block_env = Environment(env)
        for s in stmt.stmts:
            self._execute(s, block_env)

    def _execute_var_decl(self, stmt, env):
        value = self._evaluate(stmt.init, env)
        env.define(stmt.name, value, mutable=True)

    def _execute_let_decl(self, stmt, env):
        value = self._evaluate(stmt.init, env)
        env.define(stmt.name, value, mutable=True)

    def _execute_assign(self, stmt, env):
        value = self._evaluate(stmt.value, env)
        env.assign(stmt.name, value)

    def _execute_func_decl(self, stmt, env):
        fn = Function(env, stmt.params, stmt.body)
        env.define(stmt.name, fn, mutable=True)

    def _execute_if(self, stmt, env):
        cond = self._evaluate(stmt.cond, env)
        if cond:
            self._execute(stmt.then_branch, env)
        elif stmt.else_branch:
            self._execute(stmt.else_branch, env)

    def _execute_for(self, stmt, env):
        start = self._evaluate(stmt.start_expr, env)
        loop_env = Environment(env)
        loop_env.define(stmt.loop_var, start, mutable=True)
        while self._evaluate(stmt.cond, loop_env):
            self._execute(stmt.body, loop_env)
            update_val = self._evaluate(stmt.update, loop_env)
            loop_env.assign(stmt.loop_var, update_val)

    def _execute_while(self, stmt, env):
        while self._evaluate(stmt.cond, env):
            self._execute(stmt.body, env)

    def _execute_return(self, stmt, env):
        value = self._evaluate(stmt.value, env)
        raise Return(value)

    def _evaluate(self, expr, env):
        if isinstance(expr, Number):
            return expr.value
        if isinstance(expr, StringLiteral):
            return expr.value
        if isinstance(expr, Boolean):
            return expr.value
        if isinstance(expr, NilLiteral):
            return None
        if isinstance(expr, Var):
            return env.get(expr.name)
        if isinstance(expr, PrintExpr):
            value = self._evaluate(expr.expr, env)
            self.output.append(str(value))
            return None
        if isinstance(expr, BinaryOp):
            return self._evaluate_binary(expr, env)
        if isinstance(expr, UnaryOp):
            return self._evaluate_unary(expr, env)
        if isinstance(expr, Assign):
            value = self._evaluate(expr.value, env)
            env.assign(expr.name, value)
            return value
        if isinstance(expr, Call):
            return self._evaluate_call(expr, env)
        raise RuntimeError(f"Unknown expression type: {type(expr)}")

    def _evaluate_binary(self, expr, env):
        if expr.op == "and":
            left = self._evaluate(expr.left, env)
            right = self._evaluate(expr.right, env)
            return bool(left) and bool(right)
        if expr.op == "or":
            left = self._evaluate(expr.left, env)
            right = self._evaluate(expr.right, env)
            return bool(left) or bool(right)

        left = self._evaluate(expr.left, env)
        right = self._evaluate(expr.right, env)

        if expr.op == "+":
            self._check_number_operands(expr.op, left, right)
            return left + right
        if expr.op == "-":
            self._check_number_operands(expr.op, left, right)
            return left - right
        if expr.op == "*":
            self._check_number_operands(expr.op, left, right)
            return left * right
        if expr.op == "/":
            self._check_number_operands(expr.op, left, right)
            return int(left / right)
        if expr.op == "%":
            self._check_number_operands(expr.op, left, right)
            return left % right
        if expr.op == "**":
            self._check_number_operands(expr.op, left, right)
            return left ** right
        if expr.op == "==":
            return left == right
        if expr.op == "!=":
            return left != right
        if expr.op == "<":
            return left < right
        if expr.op == ">":
            return left > right
        if expr.op == "<=":
            return left <= right
        if expr.op == ">=":
            return left >= right

        raise RuntimeError(f"Unknown operator: {expr.op}")

    def _evaluate_unary(self, expr, env):
        right = self._evaluate(expr.right, env)
        if expr.op == "-":
            return -right
        if expr.op == "not":
            return not right
        raise RuntimeError(f"Unknown unary operator: {expr.op}")

    def _evaluate_call(self, expr, env):
        callee = self._evaluate(expr.callee, env)
        args = [self._evaluate(a, env) for a in expr.args]

        if not isinstance(callee, Function):
            raise RuntimeError("Can only call functions")

        self.recursion_depth += 1
        if self.recursion_depth >= MAX_RECURSION_DEPTH:
            self.recursion_depth -= 1
            raise RecursionError("Maximum recursion depth exceeded")
        try:
            call_env = Environment(callee.closure)
            for param, arg in zip(callee.params, args):
                call_env.define(param, arg, mutable=True)
            try:
                self._execute(callee.body, call_env)
                return None
            except Return as r:
                return r.value
        finally:
            self.recursion_depth -= 1

    def _check_number_operands(self, op, left, right):
        if not (isinstance(left, int) and isinstance(right, int)):
            raise RuntimeError(f"Operator '{op}' requires number operands")
