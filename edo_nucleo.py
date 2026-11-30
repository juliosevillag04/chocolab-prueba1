"""Representación de ejercicios, dominios y comprobaciones simbólicas."""
from __future__ import annotations

from dataclasses import dataclass, field

import sympy as sp

from edo_entrada import C, D, X, Y, EntradaInvalida, leer_funcion

R = sp.Symbol('r', real=True)
DX, DY = sp.symbols('dx dy')
UNDEFINED = (sp.zoo, sp.nan, sp.oo, -sp.oo, sp.I)


def eq(left, right):
    return sp.Eq(left, right, evaluate=False)


def clean(expr):
    return sp.factor(sp.trigsimp(sp.simplify(expr)))


def primitive(expr, variable=X):
    result = sp.integrate(expr, variable)
    # Ei(-x) es la primitiva real correspondiente en los intervalos reales.
    result = result.replace(
        lambda z: z.func == sp.Ei and z.args[0].has(sp.exp_polar(sp.I*sp.pi)),
        lambda z: sp.Ei(z.args[0].subs(sp.exp_polar(sp.I*sp.pi), -1)))
    # Las primitivas logarítmicas de argumentos reales valen en sus intervalos
    # de signo fijo. Mantener una sola expresión real, con valor absoluto.
    result = result.replace(
        lambda z: z.func == sp.log and z.args[0].is_real is True,
        lambda z: sp.log(sp.Abs(z.args[0])))
    return result


class _LogAbs(sp.Function):
    """Representación temporal para derivar ln|g| en los puntos con g distinto de cero."""

    def fdiff(self, argindex=1):
        return 1/self.args[0]


def derivative(expr, var=X, order=1):
    temporary = expr.replace(
        lambda item: item.func == sp.log and item.args[0].func == sp.Abs,
        lambda item: _LogAbs(item.args[0].args[0]))
    result = sp.diff(temporary, var, order)
    return result.replace(_LogAbs, lambda arg: sp.log(sp.Abs(arg)))


def finite_real(expr):
    return not expr.has(*UNDEFINED) and expr.is_real is True and expr.is_finite is True


def invalid(expr):
    return (expr == sp.S.false or expr.has(*UNDEFINED) or
            expr.is_real is False or expr.is_finite is False)


def reduce_residual(expr):
    expr = clean(expr)
    if expr == 0 or not expr.has(sp.Abs, sp.sign, sp.Piecewise):
        return expr
    # Simplificar identidades con |x| por separado en sus intervalos.
    candidates = expr.free_symbols & {X, Y}
    if len(candidates) != 1:
        return expr
    variable = candidates.pop()
    pos = sp.Symbol('positivo', positive=True)
    if all(clean(expr.subs(variable, sign*pos).doit()) == 0 for sign in (1, -1)):
        return sp.S.Zero
    return expr


def regular_point(expressions, point):
    """Evaluar el valor y restricciones para afirmar continuidad local."""
    for expr in expressions:
        expr = sp.sympify(expr)
        if not finite_real(expr.subs(point)):
            return False
        if expr.has(sp.Piecewise, sp.Derivative, sp.Integral, sp.floor, sp.ceiling,
                    sp.Heaviside, sp.DiracDelta):
            return False
        for atom in expr.atoms(sp.Pow, sp.sign, sp.log, sp.asin, sp.acos):
            value = atom.args[0].subs(point)
            if atom.func == sp.sign and value.is_zero is not False:
                return False
            if atom.func in (sp.asin, sp.acos) and (1 - sp.Abs(value)).is_positive is not True:
                return False
            if atom.func == sp.log and value.is_positive is not True:
                return False
            if atom.is_Pow and atom.exp.is_integer is not True and value.is_positive is not True:
                if atom.exp.is_positive is not True or atom.base.is_nonnegative is not True:
                    return False
            if atom.is_Pow and atom.exp.is_negative and value.is_zero is not False:
                return False
    return True


def defined_at(expressions, point):
    return all(not invalid(sp.sympify(expr).subs(point, simultaneous=True))
               for expr in expressions)


@dataclass
class Step:
    title: str
    detail: str
    math: tuple = ()


@dataclass
class Curve:
    expr: sp.Expr
    implicit: bool = False
    label: str = 'Solución'
    guards: tuple = ()


@dataclass
class ParametricCurve:
    x: sp.Expr
    y: sp.Expr
    parameter: sp.Symbol
    label: str
    guards: tuple = ()
    initial: object = None


@dataclass
class Report:
    equation: object
    title: str
    source: str
    steps: list = field(default_factory=list)
    checks: list = field(default_factory=list)
    curves: list = field(default_factory=list)
    parametric: list = field(default_factory=list)
    facts: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    interval: tuple = (None, None)
    span: tuple | None = None
    axes: tuple | None = None
    supported: bool = True

    def step(self, title, detail, *math):
        self.steps.append(Step(title, detail, math))

    def check(self, title, detail, *math):
        self.checks.append(Step(title, detail, math))


def linear_parts(e):
    try:
        p = e.residual.as_poly(*D[:e.order+1])
    except sp.PolynomialError:
        return None
    if p is None or p.total_degree() != 1:
        return None
    coefficients = [clean(p.coeff_monomial(term)) for term in D[:e.order+1]]
    if any(restriction.has(*D[:e.order+1]) for restriction in e.restrictions
           if restriction.has(*D[1:]) or restriction.func == sp.Pow
           and restriction.exp.is_negative and restriction.base.has(Y)):
        return None
    if not coefficients[-1]:
        return None
    return coefficients, clean(-p.coeff_monomial(1))


def slope_parts(e):
    a = clean(e.residual.coeff(D[1]))
    b = clean(e.residual.subs(D[1], 0))
    if e.order != 1 or a == 0 or reduce_residual(e.residual - a*D[1] - b) != 0:
        return None
    return b, a, clean(-b/a)


def classify(e, report, include_existence=True):
    order = e.order
    # El grado es definido solo para una forma algebraica en las derivadas.
    fraction = sp.together(e.residual)
    numerator, _ = fraction.as_numer_denom()
    try:
        p = numerator.as_poly(*D[1:order+1])
        degree = p.degree(D[order]) if p is not None and p.has(D[order]) else None
    except sp.PolynomialError:
        degree = None
    if any(r.has(*D[1:]) and not r.is_Pow for r in e.restrictions):
        degree = None
    linear = linear_parts(e)
    report.facts.extend([('Tipo', 'Ordinaria'), ('Orden', str(order)),
                         ('Grado', str(degree) if degree else 'No definido'),
                         ('Linealidad', 'Lineal' if linear else 'No lineal')])
    report.step('Identificar la derivada de mayor orden',
                'El grado se determina cuando la ecuación se puede escribir como un polinomio en las derivadas. '
                'La linealidad exige que la función y sus derivadas aparezcan a la primera potencia, sin productos entre ellas.',
                eq(e.left, e.right), D[order])
    if linear:
        a, f = linear
        report.step('Separar el operador y el término independiente',
                    'La ecuación lineal es homogénea.' if f == 0 else
                    'El término del lado derecho distinto de cero hace que esta ecuación lineal sea no homogénea.',
                    eq(sum(ai*di for ai, di in zip(a, D)), f))
    if include_existence:
        existence(e, report)


def existence(e, report):
    if not e.conditions:
        return
    points = {point for _, point in e.conditions}
    if len(points) != 1 or set(n for n, _ in e.conditions) != set(range(e.order)):
        report.notes.append('El teorema de valor inicial requiere todos los datos de la solución en un mismo punto.')
        return
    x0 = points.pop()
    linear = linear_parts(e)
    slope = slope_parts(e)
    if linear:
        coeff, force = linear
        normalized = [clean(term/coeff[-1]) for term in (*coeff[:-1], force)]
        point = {X: x0}
        valid = (regular_point([*normalized, coeff[-1], *e.restrictions], point)
                 and coeff[-1].subs(point).is_zero is False)
        report.step('Existencia y unicidad local',
                    'Los coeficientes normalizados son continuos alrededor del punto inicial y el coeficiente principal es distinto de cero.'
                    ' El problema de valor inicial tiene una solución única en un intervalo local.' if valid else
                    'Con estos datos no se pueden certificar cerca del punto inicial las hipótesis de continuidad y coeficiente principal no nulo.',
                    coeff[-1])
    elif slope:
        y0 = e.conditions[0, x0]
        _, a, f = slope
        fy = sp.diff(f, Y)
        point = {X: x0, Y: y0}
        continuous = regular_point([f, a, *e.restrictions], point) and a.subs(point).is_zero is False
        unique = continuous and regular_point([fy], point)
        if unique:
            detail = 'F y su derivada respecto a la variable dependiente son continuas en un entorno del punto inicial. Se garantiza existencia y unicidad local.'
        elif continuous:
            detail = 'La continuidad local de F garantiza existencia. Con este criterio no se puede asegurar unicidad.'
        else:
            detail = 'Las hipótesis de continuidad local de F no se pudieron certificar. El teorema no permite concluir.'
        report.step('Existencia y unicidad local', detail, eq(D[1], f), fy)
    else:
        report.notes.append('El criterio de continuidad requiere una forma explícita para la derivada o una ecuación lineal normalizada.')


def _constants(expressions):
    return [c for c in C if any(expr.has(c) for expr in expressions)]


def implicit_derivatives(curve, order):
    base = curve.expr
    fy = derivative(base, Y)
    if fy == 0:
        return None, fy
    deriv = {D[1]: clean(-derivative(base, X)/fy)}
    for i in range(2, order+1):
        previous = deriv[D[i-1]]
        deriv[D[i]] = clean(derivative(previous, X) + derivative(previous, Y)*deriv[D[1]])
    return deriv, fy


def residual_for(e, curve):
    if curve.implicit:
        deriv, fy = implicit_derivatives(curve, e.order)
        if deriv is None:
            return None, None
        residual = reduce_residual(e.residual.subs(deriv, simultaneous=True))
        if residual != 0:
            # Si la identidad vale sobre la curva algebraica, el numerador
            # del residuo tiene resto cero módulo la relación F(x,y)=0.
            try:
                num = sp.together(residual).as_numer_denom()[0]
                fnum = sp.together(curve.expr).as_numer_denom()[0]
                remainder = sp.rem(num, fnum, Y)
                if clean(remainder) == 0:
                    residual = sp.S.Zero
            except (sp.PolynomialError, ZeroDivisionError):
                pass
        return residual, fy
    substitutions = {Y: curve.expr}
    substitutions.update({D[i]: derivative(curve.expr, X, i) for i in range(1, e.order+1)})
    return reduce_residual(e.residual.subs(substitutions, simultaneous=True)), substitutions


def apply_conditions(report, curve):
    e = report.equation
    if not e.conditions:
        return [curve]
    deriv, fy = implicit_derivatives(curve, e.order) if curve.implicit else (None, None)
    if curve.implicit and deriv is None:
        return []
    equations = []
    for (n, x0), y0 in sorted(e.conditions.items(), key=lambda row: (float(row[0][1]), row[0][0])):
        if curve.implicit:
            if n != 0:
                point = e.conditions.get((0, x0))
                if point is None:
                    return []
                equations.append(deriv[D[n]].subs({X: x0, Y: point}, simultaneous=True)-y0)
                continue
            if not defined_at(curve.guards + (1/fy,), {X: x0, Y: y0}):
                return []
            equations.append(curve.expr.subs({X: x0, Y: y0}, simultaneous=True))
        else:
            value = derivative(curve.expr, X, n).subs(X, x0)
            if invalid(value):
                return []
            equations.append(value-y0)
    if any(invalid(value) for value in equations):
        return []
    constants = _constants(equations)
    possibilities = sp.solve(equations, constants, dict=True) if constants else [{}]
    results = []
    for values in possibilities[:8]:
        if any(invalid(value) for value in values.values()):
            continue
        if any(reduce_residual(value.subs(values)) != 0 for value in equations):
            continue
        expr = curve.expr.subs(values, simultaneous=True)
        guards = tuple(term.subs(values, simultaneous=True) for term in curve.guards)
        if not _conditions_in_domain(e, expr, guards, deriv, fy, values):
            continue
        if any(old.expr == expr for old in results):
            continue
        if values:
            report.step('Aplicar las condiciones iniciales',
                        'Sustituye los datos en esta rama y determina las constantes.',
                        *(eq(v, 0) for v in equations), *(eq(k, v) for k, v in values.items()))
        label = 'Familia con condiciones' if _constants([expr]) else 'Solución particular'
        results.append(Curve(expr, curve.implicit, label, guards))
    return results


def _conditions_in_domain(e, expr, guards, implicit_deriv, fy, values):
    if implicit_deriv:
        dy = {di: val.subs(values, simultaneous=True) for di, val in implicit_deriv.items()}
        expressions = [term.subs(dy, simultaneous=True).subs(values, simultaneous=True)
                       for term in (*guards, 1/fy, *e.restrictions)]
        return all(defined_at(expressions, {X: x0, Y: y0})
                   for (n, x0), y0 in e.conditions.items() if n == 0)
    dy = {di: derivative(expr, X, i) for i, di in enumerate(D[:e.order+1])}
    expressions = [term.subs(dy, simultaneous=True) for term in (*e.restrictions, *guards)]
    return all(defined_at(expressions, {X: x0}) for _, x0 in e.conditions)


def record_solutions(report, curves):
    conditioned = [item for curve in curves for item in apply_conditions(report, curve)]
    for checked in conditioned:
        residual, info = residual_for(report.equation, checked)
        if residual is not None and residual != 0 and report.interval[1] is not None:
            before_end = sp.Symbol('tiempo_restante', positive=True)
            if reduce_residual(residual.subs(X, report.interval[1]-before_end)) == 0:
                residual = sp.S.Zero
        if residual != 0:
            report.notes.append('Una rama simbólica no pudo confirmarse al sustituirla en la ecuación.')
            continue
        report.curves.append(checked)
        if checked.implicit:
            report.check('Diferenciar la relación implícita',
                         'La sustitución en la ecuación original da cero en cada rama regular donde las expresiones son reales y la derivada parcial respecto a la variable dependiente no se anula.',
                         eq(checked.expr, 0), eq(D[1], -derivative(checked.expr, X)/info),
                         eq(sp.Symbol('Residuo'), residual))
        else:
            report.check('Sustituir la función y sus derivadas',
                         'Evaluar lado izquierdo menos lado derecho en la ecuación original da cero en los intervalos donde la solución y la entrada están definidas.',
                         eq(Y, checked.expr), *(eq(di, value) for di, value in info.items() if di != Y),
                         eq(report.equation.left.subs(info, simultaneous=True),
                            report.equation.right.subs(info, simultaneous=True)),
                         eq(sp.Symbol('Residuo'), residual))
    if report.curves and report.equation.conditions:
        checks = []
        for curve in report.curves:
            for (n, x0), y0 in report.equation.conditions.items():
                if curve.implicit:
                    y_at_point = report.equation.conditions[0, x0]
                    if n == 0:
                        actual = curve.expr.subs({X: x0, Y: y_at_point}, simultaneous=True)
                        checks.append(eq(sp.Symbol(f'F({x0}, {y0})'), actual))
                        continue
                    actual = implicit_derivatives(curve, n)[0][D[n]].subs(
                        {X: x0, Y: y_at_point}, simultaneous=True)
                else:
                    actual = derivative(curve.expr, X, n).subs(X, x0)
                checks.append(eq(sp.Symbol(report.equation.yname + '′'*n + f'({x0})'), clean(actual)))
        report.check('Comprobar los datos iniciales',
                     'Evalúa cada solución en los puntos dados. La relación implícita debe dar cero al sustituir las dos coordenadas.',
                     *checks)
    if not report.curves and not report.parametric:
        report.notes.append('Con los datos introducidos no se confirmó una solución dentro del dominio y el método elegidos.')


def verify(e, report, candidate):
    expr, implicit, guards = leer_funcion(candidate, e)
    if expr == 0 and implicit:
        raise EntradaInvalida('La relación debe definir una curva y no una identidad.')
    curve = Curve(expr, implicit, 'Función propuesta', guards)
    residual, info = residual_for(e, curve)
    if info is None:
        raise EntradaInvalida('No se pudo diferenciar la relación respecto de la variable dependiente.')
    if implicit:
        report.step('Derivar implícitamente', 'Diferencia la relación manteniendo la variable dependiente como función.',
                    eq(expr, 0), eq(D[1], -derivative(expr, X)/info))
    else:
        report.step('Calcular las derivadas', 'Deriva la función propuesta hasta el orden de la ecuación.',
                    *(eq(di, val) for di, val in info.items()))
    if residual == 0:
        record_solutions(report, [curve])
        if not report.curves:
            report.check('Comprobar la ecuación y las condiciones',
                         'El residuo de la ecuación es cero, pero la función propuesta no cumple los datos iniciales en su dominio.',
                         eq(residual, 0))
    else:
        disproved = not implicit and residual.equals(0) is False
        report.check('Evaluar el residuo',
                     'El residuo no es idénticamente cero. La función propuesta no satisface la EDO.' if disproved
                     else 'La sustitución no permitió confirmar que el residuo se anule en toda la curva.',
                     residual)
