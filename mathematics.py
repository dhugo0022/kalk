from sympy import *

x = symbols('x')
expr = Add(x, 1)

rat = Rational(5, 3)

test = Add(expr, rat, evaluate=False)

print(expr.subs(x, 1))
init_printing(pretty_print=True, use_unicode=True)
print(test)