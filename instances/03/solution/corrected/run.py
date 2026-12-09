import sys
sys.setrecursionlimit(10000)

from .lexer import Lexer
from .parser import Parser
from .evaluator import Evaluator

def run_program(source_code):
    lexer = Lexer(source_code)
    parser = Parser(lexer)
    program = parser.parse()
    evaluator = Evaluator()
    evaluator.evaluate(program)
    return "\n".join(evaluator.output)
