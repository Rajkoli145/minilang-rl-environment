# MiniLang Language Reference

## 1. Overview

MiniLang is a small dynamically-typed scripting language with first-class functions,
lexical scoping, and C-style control flow.

## 2. Types and Values

| Type     | Literals            |
|----------|---------------------|
| integer  | `0`, `42`, `-7`     |
| boolean  | `true`, `false`     |
| string   | `"hello"`           |
| nil      | `nil`               |

Booleans and integers are distinct types. `true == 1` evaluates to `false`.

## 3. Truthiness

In boolean context (`if`, `while`, `for`, `and`, `or`, `not`), values are coerced:

- **Falsy**: `false`, `nil`, `0` (the integer zero). Nothing else.
- **Truthy**: all other values, including `true`, all non-zero integers, and all
  strings (including the empty string `""`).

## 4. String Representations

The `print` function writes values using these string forms:

| Type      | Representation     |
|-----------|--------------------|
| integer   | decimal digits     |
| boolean   | `true` or `false`  |
| string    | the string content |
| nil       | `nil`              |

## 5. Variables

```
let x = <expr>;
var y = <expr>;
```

`let` creates an immutable binding that cannot be reassigned. Attempting to
reassign a `let` binding raises a runtime error.

`var` creates a mutable binding. Reassignment is allowed: `y = <expr>;`.

Both forms create a binding in the current scope.

## 6. Scoping and Assignment

Blocks `{}` create a new scope nested inside the enclosing scope. Name lookup
for reading proceeds outward from the innermost to the outermost scope.

Assignment (`x = <expr>`) resolves to the nearest enclosing scope that contains a
binding for `x`. If no enclosing scope has `x`, a runtime error occurs.

## 7. Functions

```
fn name(p1, p2, ...) { <body> }
```

Functions are first-class values that capture their lexical environment (closure).
Parameters are mutable bindings. A function reaching the end without `return`
returns `nil`.

Calling a function with the wrong number of arguments raises a runtime error.

Maximum recursion depth is 200. A function call that would be the 201st nested call raises a `RecursionError`. A chain of exactly 200 nested calls (e.g. `recurse(199)` calling down to `recurse(0)`) completes successfully; `recurse(200)`, which makes 201 calls, raises the error.

## 8. Control Flow

```
if (<cond>) { <body> } else { <body> }
while (<cond>) { <body> }
for (let <var> = <init>; <cond>; <update>) { <body> }
for (var <var> = <init>; <cond>; <update>) { <body> }
```

`if` evaluates the condition using truthiness rules (§3). `else` is optional.

`while` evaluates the condition before each iteration.

`for` evaluates `<init>` once at loop start. The condition is checked before each
iteration. `<update>` is evaluated after each iteration body.

In a `for (let ...)` loop, each iteration creates a fresh immutable binding for
the loop variable. Closures created inside the body capture the value from their
own iteration. The update expression (e.g. `i = i + 1`) may assign to the loop
variable to compute the next iteration's value — this is not a reassignment of
the current binding but rather feeds the initial value for the *next* iteration's
fresh binding. Reassigning the loop variable inside the loop *body* (e.g.
`i = 99;`) raises a runtime error per §5.

Example:
```
for (let i = 0; i < 3; i = i + 1) { print(i); }   // outputs 0, 1, 2
```

In a `for (var ...)` loop, all iterations share a single mutable binding. Closures
created inside all see the same shared variable, reflecting its value at call time.

## 9. Operators by Precedence

| Precedence | Operators                | Associativity |
|------------|--------------------------|---------------|
| 1 (lowest) | `or`                     | left          |
| 2          | `and`                    | left          |
| 3          | `==` `!=` `<` `>` `<=` `>=` | left       |
| 4          | `+` `-`                  | left          |
| 5          | `*` `/` `%`              | left          |
| 6          | `**`                     | **right**     |
| 7 (highest)| `-` (unary) `not`        | right         |
| 8          | `f(args)`                | left          |

## 10. Short-Circuit Evaluation

`and`: evaluates the left operand. If the left operand is falsy, the result is
`false` and the right operand is **not evaluated**. If the left operand is
truthy, the right operand is evaluated and its truthiness determines the result.

`or`: evaluates the left operand. If the left operand is truthy, the result is
`true` and the right operand is **not evaluated**. If the left operand is falsy,
the right operand is evaluated and its truthiness determines the result.

Both `and` and `or` always return a boolean (`true` or `false`).

## 11. Arithmetic

All arithmetic operators require integer operands. Using non-integer operands
raises a runtime error.

| Operator | Behavior                                      |
|----------|-----------------------------------------------|
| `+`      | addition                                      |
| `-`      | subtraction                                   |
| `*`      | multiplication                                |
| `/`      | integer division, truncates toward zero       |
| `%`      | modulo, result has the **sign of the dividend**. `-7 % 3` is `-1` |
| `**`     | exponentiation. Negative exponent raises a runtime error |

Division or modulo by zero raises a runtime error.

## 12. Equality and Comparison

`==` and `!=`: values of different types are never equal. Two values of the same
type are compared by value.

`<`, `>`, `<=`, `>=`: numeric comparison. Both operands must be integers.

## 13. Built-in Functions

`print(<expr>)` — evaluates the expression and outputs its string representation
(§4). When multiple `print` statements execute, their outputs are separated by a
newline `\n` (without a trailing newline on the program's final output string).
Returns `nil`.

## 14. Error Conditions

The following raise runtime errors (typically `RuntimeError` except where noted):

- Reassigning a `let`-declared variable
- Assigning to an undefined variable
- Calling a non-function value
- Calling a function with the wrong number of arguments
- Type mismatch in arithmetic operators
- Division or modulo by zero
- Negative exponent in `**`
- Exceeding the recursion depth limit (raises `RecursionError`)
- Reading an undefined variable

## 15. Grammar

```
program    = stmt*
stmt       = expr_stmt | var_decl | let_decl | func_decl
           | if_stmt | for_stmt | while_stmt | return_stmt | block
expr_stmt  = expr ";"
var_decl   = "var" IDENT "=" expr ";"
let_decl   = "let" IDENT "=" expr ";"
func_decl  = "fn" IDENT "(" params ")" block
params     = ε | IDENT ("," IDENT)*
block      = "{" stmt* "}"
if_stmt    = "if" "(" expr ")" block ("else" block)?
for_stmt   = "for" "(" ("let" | "var") IDENT "=" expr ";" expr ";" expr ")" block
while_stmt = "while" "(" expr ")" block
return_stmt = "return" expr ";"
expr       = IDENT "=" expr | or_expr
or_expr    = and_expr ("or" and_expr)*
and_expr   = eq_expr ("and" eq_expr)*
eq_expr    = rel_expr (("==" | "!=") rel_expr)*
rel_expr   = add_expr (("<" | ">" | "<=" | ">=") add_expr)*
add_expr   = mul_expr (("+" | "-") mul_expr)*
mul_expr   = pow_expr (("*" | "/" | "%") pow_expr)*
pow_expr   = unary_expr ("**" pow_expr)*
unary_expr = ("-" | "not") call_expr
call_expr  = primary ("(" args ")")*
primary    = NUMBER | STRING | "true" | "false" | "nil"
           | IDENT | "(" expr ")" | "print" "(" expr ")"
args       = ε | expr ("," expr)*
```
