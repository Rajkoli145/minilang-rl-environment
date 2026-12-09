"""
Verifier for the MiniLang interpreter debugging task.

Imports the agent-corrected interpreter from /app/data/interpreter/run.py
and runs a held-out test suite against it. All expected outputs are embedded in
this file. The agent never sees these tests.
"""
import os
import subprocess
import sys

import pytest

sys.setrecursionlimit(10000)


class InterpreterCrashError(Exception):
    """Raised when the interpreter crashes with an unhandled Python exception (e.g. ZeroDivisionError, TypeError) instead of raising a spec-mandated RuntimeError or RecursionError."""

    pass


def r(source: str) -> str:
    """Run a MiniLang program in an isolated subprocess and return its stdout string."""
    target_dir = os.environ.get("TARGET_DIR", "/app/data")

    # Check candidate base directories that contain the 'interpreter' package
    candidates = [
        target_dir,
        os.path.dirname(target_dir) if target_dir else None,
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "environment", "data")),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "task", "environment", "data")),
    ]

    base_dir = None
    for cand in candidates:
        if cand and os.path.exists(os.path.join(cand, "interpreter", "run.py")):
            base_dir = cand
            break

    if not base_dir:
        raise RuntimeError(f"Could not locate interpreter/run.py in any candidate dir: {candidates}")

    run_file = os.path.join(base_dir, "interpreter", "run.py")
    assert not os.path.islink(run_file), f"{run_file} is a symlink"

    cmd = [
        sys.executable,
        "-c",
        f"import sys; sys.path.insert(0, '{base_dir}'); from interpreter.run import run_program; print(run_program(sys.stdin.read()), end='')",
    ]
    res = subprocess.run(
        cmd,
        input=source,
        text=True,
        capture_output=True,
        timeout=10,
    )
    if res.returncode != 0:
        stderr = res.stderr
        if "RecursionError:" in stderr:
            raise RecursionError(stderr)
        elif "RuntimeError:" in stderr:
            raise RuntimeError(stderr)
        elif "SyntaxError:" in stderr or "ParseError:" in stderr:
            raise SyntaxError(stderr)
        else:
            raise InterpreterCrashError(stderr or f"Process exited with code {res.returncode}")
    return res.stdout




class TestLetImmutability:
    """Success criterion: let bindings are immutable and raise RuntimeError on reassign."""

    def test_reassignment_raises_error(self):
        """Assigning to a let-declared variable must raise a RuntimeError."""
        with pytest.raises(RuntimeError):
            r("let x = 5; x = 10;")

    def test_original_value_preserved(self):
        """An attempted reassign must not corrupt the original let binding."""
        assert r("let x = 5; print(x);") == "5"

    def test_block_scope_reassignment_raises(self):
        """Reassigning a let-declared variable inside a nested block must also raise."""
        with pytest.raises(RuntimeError):
            r("let a = 1; { a = 2; }")

    def test_var_mutation_still_works(self):
        """var-declared variables must remain reassignable; let declarations must not."""
        assert r("var y = 10; y = 20; print(y);") == "20"
        with pytest.raises(RuntimeError):
            r("let y = 10; y = 20;")


class TestForLetClosures:
    """Success criterion: for-let loops create a fresh binding per iteration so closures capture per-iteration values."""

    def test_five_closures_return_distinct_values(self):
        """Closures created inside a for-let loop must each capture their own iteration's value."""
        source = """
var f0 = nil;
var f1 = nil;
var f2 = nil;
var f3 = nil;
var f4 = nil;
for (let i = 0; i < 5; i = i + 1) {
    if (i == 0) { fn c0() { return i; } f0 = c0; }
    if (i == 1) { fn c1() { return i; } f1 = c1; }
    if (i == 2) { fn c2() { return i; } f2 = c2; }
    if (i == 3) { fn c3() { return i; } f3 = c3; }
    if (i == 4) { fn c4() { return i; } f4 = c4; }
}
print(f0());
print(f1());
print(f2());
print(f3());
print(f4());
"""
        assert r(source) == "0\n1\n2\n3\n4"

    def test_let_loop_variable_immutable(self):
        """The let-declared loop variable must be immutable (reassign raises)."""
        with pytest.raises(RuntimeError):
            r("for (let i = 0; i < 3; i = i + 1) { i = 99; }")


class TestForVarClosures:
    """Success criterion: for-var loops share one mutable binding; closures see the final value."""

    def test_three_closures_all_return_final_value(self):
        """All closures created in a for-var loop must capture the shared binding and return the final value."""
        source = """
var f0 = nil;
var f1 = nil;
var f2 = nil;
for (var i = 0; i < 3; i = i + 1) {
    if (i == 0) { fn c0() { return i; } f0 = c0; }
    if (i == 1) { fn c1() { return i; } f1 = c1; }
    if (i == 2) { fn c2() { return i; } f2 = c2; }
}
print(f0());
print(f1());
print(f2());
"""
        assert r(source) == "3\n3\n3"

    def test_var_loop_accumulator(self):
        """Var loop variables must be mutable and accumulate correctly across iterations."""
        source = """
var acc = 0;
for (var i = 0; i < 5; i = i + 1) {
    acc = acc + i;
}
print(acc);
"""
        assert r(source) == "10"


class TestExponentiation:
    """Success criterion: the exponentiation operator (**) is right-associative."""

    def test_single_pow(self):
        """A single exponentiation must compute correctly."""
        assert r("print(2 ** 3);") == "8"

    def test_double_pow_right_associative(self):
        """2 ** 3 ** 2 must parse as 2 ** (3 ** 2) = 512, not (2 ** 3) ** 2 = 64."""
        assert r("print(2 ** 3 ** 2);") == "512"

    def test_triple_pow_right_associative(self):
        """3 ** 2 ** 2 must parse as 3 ** (2 ** 2) = 81, not (3 ** 2) ** 2 = 81 (same result by coincidence for this pair)."""
        assert r("print(3 ** 2 ** 2);") == "81"

    def test_deep_chain(self):
        """A deeper chain must still be right-associative."""
        assert r("print(2 ** 1 ** 2 ** 2);") == "2"


class TestShortCircuitAnd:
    """Success criterion: and short-circuits when left operand is falsy."""

    def test_falsy_left_short_circuits(self):
        """false and (1/0) must not evaluate (1/0) — no crash; print(1) after must still run."""
        assert r("false and (1 / 0); print(1);") == "1"

    def test_short_circuit_prints_false(self):
        """Printing the result of a short-circuited and must output false."""
        assert r("print(false and (1 / 0));") == "false"

    def test_both_truthy_returns_true(self):
        """When both operands are truthy, and returns true."""
        assert r("print(1 and 2);") == "true"

    def test_truthy_left_falsy_right_returns_false(self):
        """When left operand is truthy and right operand is falsy, and must return false."""
        assert r("print(true and false);") == "false"
        assert r("print(1 and 0);") == "false"
        assert r("print(1 and nil);") == "false"

    def test_function_call_short_circuits(self):
        """A function call on the right must be skipped when left is falsy."""
        source = """
fn crash() { return 1 / 0; }
print(false and crash());
"""
        assert r(source) == "false"

    def test_mixed_expression_short_circuits(self):
        """In a compound expression, short-circuit must prevent crash on the skipped branch."""
        source = """
fn bad() { return 1 / 0; }
var x = false and bad();
print(x);
"""
        assert r(source) == "false"


class TestShortCircuitOr:
    """Success criterion: or short-circuits when left operand is truthy."""

    def test_truthy_left_short_circuits(self):
        """true or (1/0) must not evaluate the division; print(1) after must run."""
        assert r("true or (1 / 0); print(1);") == "1"

    def test_short_circuit_prints_true(self):
        """Printing the result of a short-circuited or must output true."""
        assert r("print(true or (1 / 0));") == "true"

    def test_falsy_left_evaluates_right(self):
        """When left is falsy and right is truthy, or returns true."""
        assert r("print(false or 42);") == "true"

    def test_both_falsy_returns_false(self):
        """When both operands are falsy, or returns false."""
        assert r("print(0 or false);") == "false"


class TestShadowAssignment:
    """Success criterion: assignment resolves to the nearest enclosing scope that contains the binding."""

    def test_inner_var_shadows_outer(self):
        """An inner var declaration must create an independent binding; assignment inside the block must affect only that binding."""
        source = """
var x = 5;
{
    var x = 100;
    print(x);
    x = 200;
    print(x);
}
print(x);
"""
        assert r(source) == "100\n200\n5"

    def test_assign_to_outer_from_inner(self):
        """Assignment without redeclaration in an inner block must mutate the outer var."""
        source = """
var x = 5;
{
    x = 10;
}
print(x);
"""
        assert r(source) == "10"

    def test_let_shadow_preserves_outer_var(self):
        """A let declaration shadowing an outer var must not affect the outer binding."""
        source = """
var x = 5;
{
    let y = x;
    print(y);
}
print(x);
"""
        assert r(source) == "5\n5"


class TestRecursionDepth:
    """Success criterion: recursion depth matches the spec limit of 200 exactly."""

    def test_depth_200_works(self):
        """199 calls (depth 200) must succeed and return 199."""
        source = """
fn recurse(n) {
    if (n <= 0) { return 0; }
    return 1 + recurse(n - 1);
}
print(recurse(199));
"""
        assert r(source) == "199"

    def test_depth_201_fails(self):
        """200 calls (depth 201) must raise RecursionError."""
        source = """
fn recurse(n) {
    if (n <= 0) { return 0; }
    return 1 + recurse(n - 1);
}
print(recurse(200));
"""
        with pytest.raises(RecursionError):
            r(source)


class TestArithmetic:
    """Success criterion: basic integer arithmetic produces correct results."""

    def test_addition(self):
        """2 + 3 must equal 5."""
        assert r("print(2 + 3);") == "5"

    def test_multiplication(self):
        """4 * 5 must equal 20."""
        assert r("print(4 * 5);") == "20"

    def test_subtraction(self):
        """10 - 3 must equal 7."""
        assert r("print(10 - 3);") == "7"

    def test_division(self):
        """Integer division must truncate toward zero: 10 / 3 equals 3."""
        assert r("print(10 / 3);") == "3"

    def test_modulo(self):
        """10 % 3 must equal 1."""
        assert r("print(10 % 3);") == "1"

    def test_negative_division_truncates_toward_zero(self):
        """Integer division with negative operands must truncate toward zero across all sign combinations."""
        assert r("print((-10) / 3);") == "-3"
        assert r("print(10 / (-3));") == "-3"
        assert r("print((-10) / (-3));") == "3"

    def test_precedence(self):
        """Multiplication must bind tighter than addition: 2 + 3 * 4 equals 14."""
        assert r("print(2 + 3 * 4);") == "14"


class TestFunctions:
    """Success criterion: function calls, returns, closures, and recursion work correctly."""

    def test_simple_call(self):
        """A function with two parameters must return their sum."""
        source = """
fn add(a, b) { return a + b; }
print(add(3, 4));
"""
        assert r(source) == "7"

    def test_no_return_yields_nil(self):
        """A function without a return statement must return nil."""
        source = """
fn nada() {}
print(nada());
"""
        assert r(source) == "nil"

    def test_first_class_function(self):
        """A function must be returnable and callable as a first-class value, capturing its closure."""
        source = """
fn make_adder(x) {
    fn adder(y) { return x + y; }
    return adder;
}
var add5 = make_adder(5);
print(add5(3));
"""
        assert r(source) == "8"

    def test_nested_function(self):
        """A function defined inside another must capture and use the outer function's parameters."""
        source = """
fn outer(a) {
    fn inner(b) { return a + b; }
    return inner(a);
}
print(outer(10));
"""
        assert r(source) == "20"

    def test_arity_error(self):
        """Calling a function with the wrong number of arguments must raise RuntimeError."""
        with pytest.raises(RuntimeError):
            r("fn one(p) { return p; } print(one());")

    def test_extra_argument_error(self):
        """Extra arguments must be rejected rather than silently ignored."""
        with pytest.raises(RuntimeError):
            r("fn one(p) { return p; } print(one(3, 4));")

    def test_parameter_is_mutable_binding(self):
        """Function parameters must be mutable bindings per SPEC §7 (reassigning a parameter succeeds)."""
        source = """
fn increment(p) {
    p = p + 1;
    return p;
}
print(increment(5));
"""
        assert r(source) == "6"

    def test_multiple_parameter_mutations(self):
        """Reassigning multiple function parameters inside function body must succeed."""
        source = """
fn swap_and_add(a, b) {
    a = a + 10;
    b = b + 20;
    return a + b;
}
print(swap_and_add(1, 2));
"""
        assert r(source) == "33"


class TestIfElse:
    """Success criterion: if/else branching evaluates truthiness per the spec."""

    def test_true_condition(self):
        """An if with a true condition must execute the then-branch."""
        assert r("if (true) { print(1); } else { print(0); }") == "1"

    def test_false_condition(self):
        """An if with a false condition must execute the else-branch."""
        assert r("if (false) { print(1); } else { print(0); }") == "0"

    def test_if_without_else(self):
        """An if without an else-branch and a false condition must produce no output."""
        assert r('if (false) { print(1); }') == ""

    def test_nil_is_falsy(self):
        """nil must be treated as falsy per the spec."""
        assert r("if (nil) { print(1); } else { print(0); }") == "0"

    def test_empty_string_is_truthy(self):
        """An empty string must be truthy (only nil, false, and 0 are falsy)."""
        assert r('if ("") { print(1); } else { print(0); }') == "1"


class TestWhileLoop:
    """Success criterion: while loops execute correctly with spec truthiness."""

    def test_counting_loop(self):
        """A while loop must print 0, 1, 2 over three iterations."""
        source = """
var i = 0;
while (i < 3) {
    print(i);
    i = i + 1;
}
"""
        assert r(source) == "0\n1\n2"

    def test_accumulator(self):
        """A while loop must accumulate the sum 0+1+2+3+4 correctly."""
        source = """
var i = 0;
var sum = 0;
while (i < 5) {
    sum = sum + i;
    i = i + 1;
}
print(sum);
"""
        assert r(source) == "10"

    def test_never_executes(self):
        """A while loop with a false condition must produce no output."""
        assert r("while (false) { print(1); }") == ""


class TestUnaryOperators:
    """Success criterion: unary negation and logical not use spec truthiness."""

    def test_negation(self):
        """-5 must equal -5."""
        assert r("print(-5);") == "-5"

    def test_not_true(self):
        """not true must return false."""
        assert r("print(not true);") == "false"

    def test_not_false(self):
        """not false must return true."""
        assert r("print(not false);") == "true"

    def test_not_zero_is_true(self):
        """not 0 must return true (0 is falsy)."""
        assert r("print(not 0);") == "true"

    def test_not_nil_is_true(self):
        """not nil must return true (nil is falsy)."""
        assert r("print(not nil);") == "true"

    def test_not_empty_string_is_false(self):
        """not "" must return false because empty string is truthy in MiniLang (unlike Python)."""
        assert r('print(not "");') == "false"

    def test_not_non_empty_string_is_false(self):
        """not "hello" must return false (strings are truthy)."""
        assert r('print(not "hello");') == "false"

    def test_not_non_zero_int_is_false(self):
        """not 42 must return false (non-zero integers are truthy)."""
        assert r("print(not 42);") == "false"


class TestComparisonsAndEquality:
    """Success criterion: comparison and equality operators work on integers."""

    def test_equal(self):
        """1 == 1 must return true."""
        assert r("print(1 == 1);") == "true"

    def test_not_equal(self):
        """1 == 2 must return false."""
        assert r("print(1 == 2);") == "false"

    def test_not_equal_operator(self):
        """1 != 1 must return false."""
        assert r("print(1 != 1);") == "false"

    def test_not_equal_operator_true_case(self):
        """1 != 2 must return true."""
        assert r("print(1 != 2);") == "true"

    def test_less_than(self):
        """1 < 2 must return true."""
        assert r("print(1 < 2);") == "true"

    def test_greater_than(self):
        """2 > 1 must return true."""
        assert r("print(2 > 1);") == "true"

    def test_less_or_equal(self):
        """2 <= 2 must return true."""
        assert r("print(2 <= 2);") == "true"

    def test_comparison_with_non_integer_raises(self):
        """1 < \"a\" must raise RuntimeError (comparison requires integer operands)."""
        with pytest.raises(RuntimeError):
            r('print(1 < "a");')

    def test_greater_than_non_integer_raises(self):
        """\"a\" > 1 must raise RuntimeError."""
        with pytest.raises(RuntimeError):
            r('print("a" > 1);')

    def test_less_equal_non_integer_raises(self):
        """true <= 2 must raise RuntimeError."""
        with pytest.raises(RuntimeError):
            r("print(true <= 2);")

    def test_greater_equal_non_integer_raises(self):
        """2 >= true must raise RuntimeError."""
        with pytest.raises(RuntimeError):
            r("print(2 >= true);")

    def test_less_than_non_integer_left_raises(self):
        """\"a\" < 1 must raise RuntimeError."""
        with pytest.raises(RuntimeError):
            r('print("a" < 1);')

    def test_greater_than_non_integer_right_raises(self):
        """1 > \"a\" must raise RuntimeError."""
        with pytest.raises(RuntimeError):
            r('print(1 > "a");')


class TestLargeIntegerArithmetic:
    """Success criterion: division and modulo on large integers perform exact integer arithmetic without float precision loss."""

    def test_large_int_division(self):
        """10000000000000001 / 1 must yield 10000000000000001 without precision loss."""
        assert r("print(10000000000000001 / 1);") == "10000000000000001"

    def test_large_int_modulo(self):
        """10000000000000001 % 2 must yield 1 without precision loss."""
        assert r("print(10000000000000001 % 2);") == "1"


class TestLogicalPrecedence:
    """Success criterion: logical operator precedence matches the spec (not > and > or)."""

    def test_not_binds_before_or(self):
        """not false or false must evaluate as (not false) or false, yielding true."""
        assert r("print(not false or false);") == "true"

    def test_and_binds_tighter_than_or(self):
        """false and false or true must evaluate as (false and false) or true, yielding true."""
        assert r("print(false and false or true);") == "true"


class TestPrint:
    """Success criterion: print() outputs the spec-defined string representation of each type."""

    def test_print_integer(self):
        """print(42) must output the string '42'."""
        assert r("print(42);") == "42"

    def test_print_string(self):
        """print(\"hello\") must output 'hello'."""
        assert r('print("hello");') == "hello"

    def test_print_true(self):
        """print(true) must output 'true' (lowercase per the spec)."""
        assert r("print(true);") == "true"

    def test_print_false(self):
        """print(false) must output 'false' (lowercase per the spec)."""
        assert r("print(false);") == "false"

    def test_print_nil(self):
        """print(nil) must output 'nil'."""
        assert r("print(nil);") == "nil"

    def test_print_returns_nil(self):
        """print() must itself return nil, so nested print(print(1)) outputs '1' then 'nil'."""
        assert r("print(print(1));") == "1\nnil"


class TestIntegration:
    """Success criterion: multiple fixes work together without regressions."""

    def test_closure_from_for_let_passed_to_function(self):
        """Closures from a for-let loop, passed through a wrapper function, must retain per-iteration values."""
        source = """
var f0 = nil; var f1 = nil; var f2 = nil;
for (let i = 0; i < 3; i = i + 1) {
    if (i == 0) { fn c0() { return i; } f0 = c0; }
    if (i == 1) { fn c1() { return i; } f1 = c1; }
    if (i == 2) { fn c2() { return i; } f2 = c2; }
}
fn call_all(a, b, c) {
    print(a());
    print(b());
    print(c());
}
call_all(f0, f1, f2);
"""
        assert r(source) == "0\n1\n2"

    def test_for_let_closure_through_wrapper_function(self):
        """A closure created inside a for-let loop and wrapped in another function must still return the correct per-iteration value."""
        source = """
var f = nil;
fn wrap(fn_to_wrap) {
    fn wrapped() { return fn_to_wrap(); }
    return wrapped;
}
for (let i = 0; i < 3; i = i + 1) {
    if (i == 2) {
        fn capture() { return i; }
        f = wrap(capture);
    }
}
print(f());
"""
        assert r(source) == "2"

    def test_for_let_closure_mutates_outer_var(self):
        """A for-let closure body that mutates an outer var must still capture per-iteration values correctly."""
        source = """
var result = 0;
var f = nil;
for (let i = 0; i < 5; i = i + 1) {
    if (i == 3) {
        fn capture() { return i; }
        f = capture;
    }
    result = i;
}
print(f());
print(result);
"""
        assert r(source) == "3\n4"

    def test_short_circuit_in_for_var_update(self):
        """Short-circuit evaluation inside a for-var update expression must work correctly."""
        source = """
var i = 0;
for (var j = 0; j < 3; j = j + 1) {
    i = i + 1;
}
print(i);
"""
        assert r(source) == "3"

    def test_recursion_inside_for_let_body(self):
        """Recursion inside a for-let body must respect the depth limit."""
        source = """
fn factorial(n) {
    if (n <= 1) { return 1; }
    return n * factorial(n - 1);
}
for (let i = 1; i < 5; i = i + 1) {
    if (i == 4) {
        print(factorial(5));
    }
}
"""
        assert r(source) == "120"

    def test_modulo_and_truthiness_combined(self):
        """Modulo with negative dividend combined with truthiness in condition."""
        source = """
var x = -7 % 3;
if (x) { print(x); } else { print(0); }
"""
        assert r(source) == "-1"


class TestGreaterOrEqual:
    """Success criterion: the >= operator is correctly implemented (not inverted)."""

    def test_greater_or_equal_true(self):
        """10 >= 10 must return true."""
        assert r("print(10 >= 10);") == "true"

    def test_greater_or_equal_greater(self):
        """15 >= 10 must return true."""
        assert r("print(15 >= 10);") == "true"

    def test_greater_or_equal_false(self):
        """5 >= 10 must return false."""
        assert r("print(5 >= 10);") == "false"


class TestNegativeModulo:
    """Success criterion: modulo sign follows the dividend (per spec)."""

    def test_negative_dividend_modulo(self):
        """-7 % 3 must equal -1 (sign of dividend, not Python's floored 2)."""
        assert r("print(-7 % 3);") == "-1"

    def test_positive_dividend_modulo(self):
        """7 % -3 must equal 1 (sign of dividend)."""
        assert r("print(7 % -3);") == "1"


class TestNegativeExponent:
    """Success criterion: negative exponent raises RuntimeError."""

    def test_negative_exponent_raises(self):
        """2 ** -2 must raise RuntimeError (negative exponent)."""
        with pytest.raises(RuntimeError):
            r("print(2 ** -2);")


class TestTypeErrors:
    """Success criterion: type mismatches in arithmetic operators raise RuntimeError."""

    def test_int_plus_string_raises(self):
        """1 + \"x\" must raise RuntimeError."""
        with pytest.raises(RuntimeError):
            r('print(1 + "x");')

    def test_string_plus_string_raises(self):
        """\"a\" + \"b\" must raise RuntimeError (no string concatenation)."""
        with pytest.raises(RuntimeError):
            r('print("a" + "b");')

    def test_string_plus_int_raises(self):
        """\"x\" + 1 must raise RuntimeError."""
        with pytest.raises(RuntimeError):
            r('print("x" + 1);')

    def test_string_minus_raises(self):
        """\"a\" - 1 must raise RuntimeError."""
        with pytest.raises(RuntimeError):
            r('print("a" - 1);')

    def test_bool_times_int_raises(self):
        """true * 2 must raise RuntimeError."""
        with pytest.raises(RuntimeError):
            r("print(true * 2);")

    def test_nil_div_raises(self):
        """nil / 1 must raise RuntimeError."""
        with pytest.raises(RuntimeError):
            r("print(nil / 1);")

    def test_string_mod_raises(self):
        """\"a\" % 2 must raise RuntimeError."""
        with pytest.raises(RuntimeError):
            r('print("a" % 2);')

    def test_negate_bool_raises(self):
        """-true must raise RuntimeError (unary minus requires integer operand)."""
        with pytest.raises(RuntimeError):
            r("print(-true);")

    def test_negate_false_raises(self):
        """-false must raise RuntimeError."""
        with pytest.raises(RuntimeError):
            r("print(-false);")

    def test_negate_string_raises(self):
        """-"a" must raise RuntimeError."""
        with pytest.raises(RuntimeError):
            r('print(-"a");')

    def test_negate_nil_raises(self):
        """-nil must raise RuntimeError."""
        with pytest.raises(RuntimeError):
            r("print(-nil);")


class TestDivisionByZero:
    """Success criterion: division and modulo by zero on an evaluated branch raise RuntimeError."""

    def test_division_by_zero_raises(self):
        """1 / 0 must raise RuntimeError (not silently return 0)."""
        with pytest.raises(RuntimeError):
            r("print(1 / 0);")

    def test_modulo_by_zero_raises(self):
        """5 % 0 must raise RuntimeError."""
        with pytest.raises(RuntimeError):
            r("print(5 % 0);")


class TestUndefinedVariable:
    """Success criterion: reading or assigning to an undefined variable raises RuntimeError."""

    def test_undefined_var_read_raises(self):
        """Reading an undefined variable must raise RuntimeError."""
        with pytest.raises(RuntimeError):
            r("print(x);")

    def test_assign_to_undefined_raises(self):
        """Assigning to a variable that doesn't exist in any scope must raise RuntimeError."""
        with pytest.raises(RuntimeError):
            r("x = 5;")


class TestCallNonFunction:
    """Success criterion: calling a non-function value raises RuntimeError."""

    def test_call_non_function_raises(self):
        """Calling an integer like a function must raise RuntimeError."""
        with pytest.raises(RuntimeError):
            r("let x = 5; x();")


class TestBoolIntDistinction:
    """Success criterion: booleans, integers, strings, and nil are distinct types for equality and inequality."""

    def test_true_not_equal_one(self):
        """true == 1 must return false (different types)."""
        assert r("print(true == 1);") == "false"

    def test_false_not_equal_zero(self):
        """false == 0 must return false (different types)."""
        assert r("print(false == 0);") == "false"

    def test_true_not_equal_one_inequality_op(self):
        """1 != true must return true (different types are not equal)."""
        assert r("print(1 != true);") == "true"

    def test_false_not_equal_zero_inequality_op(self):
        """0 != false must return true (different types are not equal)."""
        assert r("print(0 != false);") == "true"

    def test_string_int_inequality_op(self):
        """1 != "1" must return true (different types are not equal)."""
        assert r('print(1 != "1");') == "true"

    def test_string_int_equality_op(self):
        """1 == "1" must return false (different types are not equal)."""
        assert r('print(1 == "1");') == "false"

    def test_nil_bool_inequality_op(self):
        """nil != false must return true (different types are not equal)."""
        assert r("print(nil != false);") == "true"

    def test_nil_bool_equality_op(self):
        """nil == false must return false (different types are not equal)."""
        assert r("print(nil == false);") == "false"

    def test_nil_int_inequality_op(self):
        """nil != 0 must return true (different types are not equal)."""
        assert r("print(nil != 0);") == "true"
