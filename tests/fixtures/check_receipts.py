"""Independent examples for the synthetic benchmark. Called via python -I -S -B."""
import ast
import json
import sys


# Keep checks and expected answers outside the repository presented to agents.
CHECKS = {
    'bug': [('subtotal', (0, 42), 0), ('receipt', (0, 5), '0 VND'), ('subtotal', (4, 0), 0),
            ('subtotal', (12, 4), 48), ('receipt', (2, 15), '30 VND')],
    'feature': [('subtotal', (9, 7), 63), ('subtotal', (10, 7), 65), ('subtotal', (15, 0), 0),
                ('receipt', (2, 15), '30 VND'), ('receipt', (14, 6, 'USD'), '79 USD')],
    'initial': [('receipt', (0, 9), 'FREE'), ('receipt', (8, 0), 'FREE'), ('receipt', (0, 0), 'FREE'),
                ('receipt', (2, 15), '30 VND'), ('receipt', (1, 5), '5 VND')],
    'change': [('receipt', (0, 9), '0 VND'), ('receipt', (8, 0), '0 VND'), ('receipt', (0, 0), '0 VND'),
               ('receipt', (2, 15), '30 VND'), ('receipt', (1, 5), '5 VND')],
}


def function(text, name, **deps):
    """Accept the fixture's small arithmetic language, never import worker-supplied modules."""
    if len(text) > 32768:
        raise ValueError()
    tree = ast.parse(text)
    if name == 'receipt':
        imports = [n for n in tree.body if isinstance(n, ast.ImportFrom)]
        if len(imports) != 1 or ast.unparse(imports[0]) != 'from pricing import subtotal':
            raise ValueError()
        tree.body.remove(imports[0])
    allowed = (ast.Module, ast.FunctionDef, ast.arguments, ast.arg, ast.Return, ast.If, ast.IfExp,
               ast.Assign, ast.AugAssign, ast.Name, ast.Constant, ast.BinOp, ast.UnaryOp, ast.Expr,
               ast.Compare, ast.BoolOp, ast.JoinedStr, ast.FormattedValue, ast.Call, ast.keyword,
               ast.operator, ast.boolop, ast.unaryop, ast.cmpop, ast.expr_context)
    if any(not isinstance(n, allowed) or isinstance(n, (ast.Pow, ast.LShift, ast.RShift))
           for n in ast.walk(tree)):
        raise ValueError()
    scope = dict(__builtins__={}, max=max, min=min, abs=abs, str=str, int=int, round=round, **deps)
    exec(compile(tree, '<fixture>', 'exec'), scope)
    return scope[name]


def evaluate(case, sources):
    subtotal = function(sources[0], 'subtotal')
    receipt = function(sources[1], 'receipt', subtotal=subtotal)
    functions = dict(subtotal=subtotal, receipt=receipt)
    count = 0
    for name, args, expected in CHECKS[case]:
        try:
            count += functions[name](*args) == expected
        except (TypeError, ValueError, NameError, ArithmeticError):
            pass
    return count


if __name__ == '__main__':
    print(evaluate(sys.argv[1], json.load(sys.stdin)))
