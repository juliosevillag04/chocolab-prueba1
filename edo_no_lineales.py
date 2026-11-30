"""Ecuaciones de Clairaut y Lagrange en la variable pendiente."""
from __future__ import annotations

import sympy as sp

from edo_nucleo import (C, D, X, Y, Curve, ParametricCurve, clean, eq, primitive,
                        derivative, reduce_residual, defined_at)

P = sp.Symbol('p', real=True)


def _slope_form(e):
    residual = e.residual
    coefficient = clean(residual.coeff(Y))
    if coefficient == 0 or coefficient.has(Y, D[1]):
        return None
    rhs = clean(-residual.subs(Y, 0)/coefficient)
    if reduce_residual(residual-coefficient*(Y-rhs)) != 0:
        return None
    f = clean(derivative(rhs, X).subs(D[1], P))
    g = clean(rhs.subs(D[1], P)-X*f)
    if f.has(X) or g.has(X):
        return None
    return f, g, coefficient


def _conditions(curve, e, f, g):
    if not e.conditions:
        return [curve]
    (_, x0), y0 = next(iter(e.conditions.items()))
    candidates = sp.solveset(x0*f+g-y0, P, domain=sp.S.Reals)
    if not isinstance(candidates, sp.FiniteSet):
        return []
    result = []
    for point in candidates:
        params = {P: point}
        constraints = (curve.x.subs(params)-x0, curve.y.subs(params)-y0)
        constants = [c for c in C if any(v.has(c) for v in constraints)]
        assignments = sp.solve(constraints, constants, dict=True) if constants else [{}]
        for assignment in assignments:
            if any(reduce_residual(a.subs(assignment)) != 0 for a in constraints):
                continue
            guards = tuple(g.subs(assignment) for g in curve.guards)
            if not defined_at(guards, params):
                continue
            result.append(ParametricCurve(curve.x.subs(assignment), curve.y.subs(assignment),
                                          P, curve.label, guards, point))
    return result


def _record_parametric(e, report, xp, yp, label, coefficient, f, g, extra=()):
    dxp, dyp = derivative(xp, P), derivative(yp, P)
    if dxp == 0:
        return False
    slope = clean(dyp/dxp)
    substitutions = {X: xp, Y: yp, D[1]: slope}
    resid = reduce_residual(e.residual.subs(substitutions, simultaneous=True))
    if reduce_residual(slope-P) != 0 or resid != 0:
        return False
    original_guards = tuple(item.subs(substitutions, simultaneous=True)
                            for item in (1/coefficient, *e.restrictions))
    guards = (1/dxp, *extra, *original_guards)
    curve = ParametricCurve(xp, yp, P, label, tuple(guards))
    for branch in _conditions(curve, e, f, g):
        # La parametrización representa y frente a x donde dx/dp no se anula.
        report.parametric.append(branch)
        report.check('Verificar la curva paramétrica',
                     'En los intervalos con dx/dp distinto de cero, el cociente (dy/dp)/(dx/dp) es p. Con esa pendiente, la sustitución en la ecuación original da cero.',
                     eq(X, branch.x), eq(Y, branch.y), eq(D[1], P), eq(sp.Symbol('Residuo'), resid))
        if branch.initial is not None:
            report.check('Localizar la condición en la curva',
                         'Al sustituir este valor de p, se recuperan las dos coordenadas del dato inicial.',
                         eq(P, branch.initial), eq(X, branch.x.subs(P, branch.initial)),
                         eq(Y, branch.y.subs(P, branch.initial)))
    return True


def solve_slope_form(e, report, method):
    found = _slope_form(e)
    if found is None:
        return None
    f, g, coefficient = found
    if (f == P) != (method == 'clairaut'):
        return None
    fp, gp = derivative(f, P), derivative(g, P)
    dpdx = sp.Derivative(sp.Function('p')(X), X)
    report.step('Usar la pendiente como parámetro',
                'Escribe p = y′ y deriva la relación con respecto a la variable independiente.',
                eq(Y, X*f+g), eq(P, f+(X*fp+gp)*dpdx))
    if f == P:
        lines = [Curve(X*C[0]+g.subs(P, C[0]), label='Familia de rectas')]
        report.step('Tomar pendiente constante', 'El caso p′ = 0 produce una familia de rectas parametrizada por su pendiente.',
                    eq(P, C[0]), eq(Y, lines[0].expr))
        xp = -gp
        if derivative(xp, P) != 0:
            yp = xp*P+g
            report.step('Buscar una envolvente', 'El otro factor se anula cuando x = −g′(p). Al sustituir, se obtiene la envolvente en forma paramétrica.',
                        eq(X, xp), eq(Y, yp))
            _record_parametric(e, report, xp, yp, 'Envolvente singular', coefficient, f, g)
        return lines
    denominator = P-f
    a, b = clean(-fp/denominator), clean(gp/denominator)
    p_eq = sp.Derivative(sp.Function(e.xname)(P), P)
    mu = clean(sp.exp(primitive(a, P)))
    xp = clean((primitive(clean(mu*b), P)+C[0])/mu)
    yp = clean(xp*f+g)
    report.step('Resolver la ecuación lineal para x(p)',
                'Donde p − f(p) no se anula, considera a x como función de p y usa el factor integrante.',
                eq(p_eq+a*X, b), eq(sp.Symbol('μ'), mu))
    report.step('Reconstruir el par paramétrico', 'Sustituye la expresión de x(p) en la relación inicial para hallar y(p).',
                eq(X, xp), eq(Y, yp))
    _record_parametric(e, report, xp, yp, 'Solución general paramétrica', coefficient, f, g, (1/denominator,))
    roots = sp.solveset(denominator, P, domain=sp.S.Reals)
    lines = [Curve(q*X+g.subs(P, q), label='Recta de pendiente constante')
             for q in roots if defined_at((g,), {P: q})] if isinstance(roots, sp.FiniteSet) else []
    if lines:
        report.step('Revisar pendientes constantes', 'Comprueba los ceros de p − f(p), que se excluyeron al dividir.',
                    *(eq(Y, line.expr) for line in lines))
    return lines
