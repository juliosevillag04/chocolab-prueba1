"""Integración directa, separación, exactitud, factores y sustituciones."""
from __future__ import annotations

import sympy as sp

from edo_nucleo import (C, D, DX, DY, X, Y, Curve, clean, eq, linear_parts,
                        primitive, derivative, reduce_residual, residual_for, slope_parts)

V = sp.Symbol('v', real=True)
Z = sp.Symbol('z', real=True)
MU = sp.Symbol('μ', real=True)


def direct(e, report):
    parts = linear_parts(e)
    if not parts or any(parts[0][:-1]):
        return None
    a, f = parts
    g = clean(f/a[-1])
    report.step('Despejar la derivada', 'Aísla la derivada de mayor orden.', eq(D[e.order], g))
    for n in range(e.order, 0, -1):
        expression = sp.Integral(g, X)
        g = primitive(g) + C[e.order-n]
        report.step(f'Integrar respecto de {e.xname}',
                    'Integra una vez y añade una constante de integración.',
                    eq(D[n-1], expression + C[e.order-n]), eq(D[n-1], g))
    return [Curve(g, guards=(1/a[-1],))]


def equilibria(expr, variable, make_curve):
    roots = sp.solveset(expr, variable, domain=sp.S.Reals)
    if isinstance(roots, sp.FiniteSet):
        return [Curve(make_curve(root), label='Solución recuperada al revisar la división') for root in roots]
    return []


def resolve_implicit(e, expression, guards, label='Solución general implícita'):
    """Mostrar fórmulas explícitas cuando el despeje real se puede comprobar."""
    implicit = Curve(expression, True, label, guards)
    if expression.has(sp.Integral):
        return [implicit]
    try:
        if expression.count_ops() > 60:
            return [implicit]
        if not expression.is_polynomial(Y) and not expression.is_rational_function(Y):
            return [implicit]
        roots = sp.solve(expression, Y, check=True)
    except (ValueError, NotImplementedError, sp.PolynomialError):
        return [implicit]
    if not roots or len(roots) > 4:
        return [implicit]
    curves = []
    for i, branch in enumerate(roots, start=1):
        if branch.has(Y, sp.I):
            return [implicit]
        derived = Curve(branch, label='Solución general' if len(roots) == 1 else f'Rama {i}',
                        guards=guards)
        check, _ = residual_for(e, derived)
        if check != 0:
            return [implicit]
        curves.append(derived)
    return curves or [implicit]


def separable(e, report, parts):
    _, a, slope = parts
    factored = sp.separatevars(slope, symbols=(X, Y), dict=True)
    if not factored:
        return None
    gx, gy = clean(factored['coeff']*factored[X]), clean(factored[Y])
    if gy == 0 or reduce_residual(slope-gx*gy) != 0:
        return None
    report.step('Separar las variables',
                'Factoriza la pendiente y divide entre el factor dependiente de la solución. Revisa sus ceros por separado.',
                eq(D[1], gx*gy), eq(DY/gy, gx*DX))
    left, right = primitive(1/gy, Y), primitive(gx)
    report.step('Integrar los dos lados', 'Una sola constante de integración absorbe la diferencia entre las constantes de ambas integrales.',
                eq(sp.Integral(1/gy, Y), sp.Integral(gx, X)+C[0]), eq(left, right+C[0]))
    independent = clean(left-sp.log(sp.Abs(Y))*clean(Y/gy))
    exponent_scale = clean(Y/gy)
    if not exponent_scale.has(X, Y) and not independent.has(Y):
        val = sp.exp(clean((right-independent)/exponent_scale))
        branches = [Curve(C[0]*val, label='Solución general', guards=(1/a,))]
    else:
        branches = resolve_implicit(e, left-right-C[0], (1/a, 1/gy))
    special = equilibria(gy, Y, lambda v: v)
    if special and not (len(branches) == 1 and not branches[0].implicit
                        and branches[0].expr.subs(C[0], 0) in [curve.expr for curve in special]):
        report.step('Revisar soluciones constantes', 'Los ceros del factor que se dividió se prueban en la EDO original.',
                    *(eq(Y, c.expr) for c in special))
        branches.extend(special)
    return branches


def linear_integrating(report, p, q, variable):
    report.step('Llevar a la forma lineal', 'Divide entre el coeficiente de la derivada y reconoce P y Q.',
                eq(D[1] + p*Y, q) if variable == Y else
                eq(sp.Derivative(sp.Function('z')(X), X) + p*variable, q))
    antiderivative = primitive(p)
    factor = clean(sp.exp(antiderivative))
    report.step('Calcular el factor integrante', 'Integra P y eleva e a esa antiderivada.',
                eq(MU, sp.exp(sp.Integral(p, X))), eq(MU, factor))
    product = sp.Derivative(sp.Mul(factor, sp.Function(str(variable))(X), evaluate=False), X)
    integral = primitive(clean(factor*q))
    report.step('Integrar la derivada del producto', 'Multiplica la ecuación por el factor integrante y usa la regla del producto.',
                eq(product, factor*q), eq(factor*variable, sp.Integral(factor*q, X)+C[0]),
                eq(factor*variable, integral+C[0]))
    return clean((integral+C[0])/factor), factor


def factor_lineal(e, report):
    parts = linear_parts(e)
    if not parts:
        return None
    (b, a), f = parts
    expression, factor = linear_integrating(report, clean(b/a), clean(f/a), Y)
    return [Curve(expression, guards=(1/a, 1/factor))]


def _independent_of_sign(expr, variable):
    expr = clean(expr)
    if expr.has(variable) and expr.has(sp.Abs, sp.sign, sp.Piecewise):
        pos = sp.Symbol('positivo', positive=True)
        positive = clean(expr.subs(variable, pos))
        negative = clean(expr.subs(variable, -pos))
        if not positive.has(pos) and positive == negative:
            return positive
    return expr


def exact(e, report, parts, integrating=False):
    m, n, _ = parts
    my, nx = sp.diff(m, Y), sp.diff(n, X)
    mismatch = reduce_residual(my-nx)
    if (mismatch == 0) == integrating:
        return None
    factor = None
    variable = None
    if integrating:
        if n != 0:
            ratio = clean(mismatch/n)
            if not ratio.has(Y):
                factor, variable = ratio, X
        if factor is None and m != 0:
            ratio = clean(-mismatch/m)
            if not ratio.has(X):
                factor, variable = ratio, Y
        if factor is None:
            return None
    report.step('Comprobar la exactitud',
                'La forma diferencial es exacta cuando la derivada de M respecto de la variable dependiente coincide con la derivada de N respecto de la independiente.',
                eq(m*DX+n*DY, 0), eq(sp.Symbol('M_' + e.yname), my), eq(sp.Symbol('N_' + e.xname), nx))
    guards = []
    if factor is not None:
        factor_expr = clean(sp.exp(primitive(factor, variable)))
        real_factor = factor_expr.replace(
            lambda term: term.func == sp.Abs and term.args[0].is_real is True,
            lambda term: term.args[0])
        if reduce_residual(derivative(real_factor, variable)-factor*real_factor) == 0:
            factor_expr = real_factor
        detail = 'Usa (Mᵧ − Nₓ)/N, que depende solo de la variable independiente.' if variable == X else (
            'Usa (Nₓ − Mᵧ)/M, que depende solo de la variable dependiente.')
        report.step('Obtener un factor integrante especial', detail,
                    eq(MU, sp.exp(sp.Integral(factor, variable))), eq(MU, factor_expr))
        m, n = clean(m*factor_expr), clean(n*factor_expr)
        guards.append(1/factor_expr)
        report.step('Multiplicar la ecuación por el factor', 'Con el factor integrante se obtiene una forma exacta en los intervalos donde dicho factor es real y no nulo.',
                    eq(m*DX+n*DY, 0))
    f0 = primitive(m)
    gy = _independent_of_sign(n-derivative(f0, Y), X)
    if gy.has(X):
        # Algunos factores con valor absoluto cambian de expresión por signo.
        # En cada región se puede usar la misma primitiva multiplicada por un signo.
        var = variable if variable is not None else X
        positive = sp.Symbol('positivo', positive=True)
        if factor is None or var != X or not factor_expr.has(sp.Abs):
            return []
        pieces = []
        for sign in (1, -1):
            ps = clean((m.subs(X, sign*positive)).subs(positive, sign*X))
            qs = clean((n.subs(X, sign*positive)).subs(positive, sign*X))
            partially = primitive(ps)
            remaining = clean(qs-sp.diff(partially, Y))
            if remaining.has(X):
                continue
            potential = partially+primitive(remaining, Y)
            domain = X > 0 if sign == 1 else X < 0
            report.step('Integrar en un intervalo de signo fijo',
                        'Integra M y completa la función potencial con la derivada pendiente respecto de la variable dependiente.',
                        domain, eq(potential, C[0]))
            pieces.append(Curve(potential-C[0], True, 'Solución implícita', (*guards, domain)))
        return pieces
    potential = f0 + primitive(gy, Y)
    report.step('Construir el potencial', 'Integra M respecto de la variable independiente. La derivada de la función faltante se obtiene restando esa contribución de N.',
                f0, eq(sp.Symbol("g′"), gy), eq(potential, C[0]))
    return resolve_implicit(e, potential-C[0], tuple(guards))


def bernoulli(e, report, parts):
    _, a, slope = parts
    chunks = {}
    for term in sp.Add.make_args(sp.expand(slope)):
        base, exponent = term.as_independent(Y, as_Add=False)[1].as_base_exp()
        if base != Y:
            return None
        chunks[exponent] = chunks.get(exponent, 0) + clean(term/Y**exponent)
    others = [k for k in chunks if k != 1]
    if len(others) != 1 or others[0] == 0:
        return None
    power = others[0]
    if not power.is_number or power.is_real is not True:
        return None
    p, q = -chunks.get(sp.S.One, 0), chunks[power]
    exponent = 1-power
    report.step('Sustituir en la ecuación de Bernoulli',
                'Multiplica por la potencia necesaria de la variable dependiente. El cambio produce una ecuación lineal.',
                eq(D[1]+p*Y, q*Y**power), eq(Z, Y**exponent),
                eq(sp.Derivative(sp.Function('z')(X), X), exponent*Y**(-power)*D[1]))
    z, factor = linear_integrating(report, exponent*p, exponent*q, Z)
    report.step('Regresar a la variable original', 'Reemplaza z por la potencia de la variable dependiente.',
                eq(Y**exponent, z))
    curves = resolve_implicit(e, Y**exponent-z, (1/a, 1/factor, 1/Y))
    trial = Curve(sp.S.Zero, label='Solución de equilibrio')
    if residual_for(e, trial)[0] == 0 and all(
            not check.subs(Y, 0).has(sp.zoo, sp.nan, sp.oo, -sp.oo, sp.I)
            for check in (*e.restrictions, 1/a)):
        report.step('Revisar la solución de equilibrio', 'Sustituye el cero en la ecuación escrita antes de dividir.', eq(Y, 0))
        curves.append(trial)
    return curves


def homogeneous(e, report, parts, shift=None):
    _, a, slope = parts
    h, k = shift if shift is not None else (sp.S.Zero, sp.S.Zero)
    t = X-h
    transformed = clean(slope.subs({X: X+h, Y: X*V+k}, simultaneous=True))
    if transformed.has(X):
        return None
    rate = clean(transformed-V)
    v = (Y-k)/t
    if shift:
        report.step('Trasladar el origen', 'Los dos polinomios afines se anulan en el punto indicado. Con el traslado, su cociente depende de la razón entre las variables desplazadas.',
                    eq(sp.Symbol(e.xname+'₀'), h), eq(sp.Symbol(e.yname+'₀'), k))
    report.step('Usar una razón como variable',
                'Escribe la variable dependiente como producto y deriva. La ecuación transformada es separable.',
                eq(V, v), eq(D[1], V+t*sp.Derivative(sp.Function('v')(X), X)),
                eq(t*sp.Derivative(sp.Function('v')(X), X), rate))
    if rate == 0:
        return [Curve(k+C[0]*t, guards=(1/a, 1/t))]
    integ = primitive(1/rate, V)
    log = sp.log(sp.Abs(t))
    report.step('Integrar y volver a la variable original',
                'Integra en intervalos donde la variable independiente desplazada y el factor dividido son distintos de cero.',
                eq(sp.Integral(1/rate, V), log+C[0]), eq(integ.subs(V, v), log+C[0]))
    curves = resolve_implicit(e, integ.subs(V, v)-log-C[0], (1/a, 1/t, 1/rate.subs(V, v)))
    lines = equilibria(rate, V, lambda q: k+t*q)
    if lines:
        report.step('Recuperar rectas solución', 'Revisa los valores constantes de la razón que fueron excluidos por la división.',
                    *(eq(Y, item.expr) for item in lines))
    return curves+lines


def affine(e, report, parts):
    _, a, slope = parts
    p, q = sp.fraction(sp.together(slope))
    try:
        if not all(term.is_polynomial(X, Y) and sp.Poly(term, X, Y).total_degree() <= 1 for term in (p, q)):
            return None
    except sp.PolynomialError:
        return None
    px, py, qx, qy = [sp.diff(term, var) for term in (p, q) for var in (X, Y)]
    determinant = clean(px*qy-py*qx)
    if determinant:
        origin = sp.solve([p, q], (X, Y))
        if not origin:
            return None
        return homogeneous(e, report, parts, (origin[X], origin[Y]))
    if qx == qy == 0 or qy == 0:
        return None
    alpha = clean(py/qy)
    beta = clean(p-alpha*q)
    if beta.has(X, Y):
        return None
    transformed = clean(qx+qy*(alpha+beta/Z))
    report.step('Sustituir el denominador afín', 'Los coeficientes de las variables en el numerador y denominador son proporcionales. Tomar el denominador como nueva variable da una ecuación separable.',
                eq(Z, q), eq(sp.Derivative(sp.Function('z')(X), X), transformed))
    if transformed == 0:
        return [Curve(clean((C[0]-(q-qy*Y))/qy), guards=(1/a, 1/q))]
    integ = primitive(1/transformed, Z)
    potential = integ.subs(Z, q)-X-C[0]
    report.step('Integrar la ecuación transformada', 'Separa, integra y reemplaza el denominador original.',
                eq(sp.Integral(1/transformed, Z), X+C[0]), eq(potential, 0))
    return (resolve_implicit(e, potential, (1/a, 1/q, 1/transformed.subs(Z, q)))
            + equilibria(transformed, Z, lambda root: clean((root-(q-qy*Y))/qy)))


def first_order(e, report, method):
    slope = slope_parts(e)
    if slope is None:
        return None
    methods = {
        'directa': lambda: direct(e, report),
        'separable': lambda: separable(e, report, slope),
        'lineal': lambda: factor_lineal(e, report),
        'exacta': lambda: exact(e, report, slope),
        'factor_especial': lambda: exact(e, report, slope, integrating=True),
        'homogenea': lambda: homogeneous(e, report, slope),
        'bernoulli': lambda: bernoulli(e, report, slope),
        'afin': lambda: affine(e, report, slope),
    }
    order = methods if method == 'auto' else (method,)
    for key in order:
        base = len(report.steps)
        branches = methods[key]()
        if branches is not None:
            return key, branches
        del report.steps[base:]
    return None
