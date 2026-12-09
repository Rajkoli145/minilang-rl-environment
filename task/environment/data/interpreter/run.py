#!/usr/bin/env python3
from interpreter.lexer import Lexer
from interpreter.parser import Parser
from interpreter.evaluator import Evaluator

def run_program(source_code):
    lexer = Lexer(source_code)
    parser = Parser(lexer)
    program = parser.parse()
    evaluator = Evaluator()
    evaluator.evaluate(program)
    return "\n".join(evaluator.output)
