"""Muestreo de curvas exactas y niveles implícitos para Plotly."""
from __future__ import annotations

import numpy as np
import sympy as sp
from sympy.calculus.util import continuous_domain

from edo_nucleo import C, D, X, Y, derivative, invalid, implicit_derivatives, slope_parts

SAMPLES = 321


def numeric(expression, variables, *values):
    shape = np.broadcast(*values).shape
    expression = expression.xreplace({sp.zoo: sp.nan})
    try:
        with np.errstate(all='ignore'):
            modules = [{'DiracDelta': lambda value, *args: np.where(value == 0, np.nan, 0)}, 'numpy']
            result = sp.lambdify(variables, expression, modules)(*values)
            values = np.broadcast_to(np.array(result, dtype=complex), shape)
            valid = np.isfinite(values) & (np.abs(values.imag) < 1e-8) & (np.abs(values.real) <= 1e12)
            return np.where(valid, values.real, np.nan)
    except (ValueError, TypeError, OverflowError, NotImplementedError, ZeroDivisionError,
            NameError, AttributeError, KeyError):
        if len(variables) == 1 and expression.has(sp.Ei, sp.erf, sp.erfi, sp.Si, sp.Ci):
            evaluate = sp.lambdify(variables, expression, 'mpmath')
            results = []
            for value in values[0]:
                try:
                    z = complex(evaluate(float(value)))
                    results.append(z.real if abs(z.imag) < 1e-8 and abs(z.real) <= 1e12 else np.nan)
                except (ValueError, TypeError, OverflowError, ZeroDivisionError):
                    results.append(np.nan)
            return np.array(results)
        return np.full(shape, np.nan)


def allowed(guards, variables, *values):
    mask = np.ones(np.broadcast(*values).shape, dtype=bool)
    for guard in guards:
        val = numeric(guard, variables, *values)
        mask &= np.isfinite(val)
        if guard in (sp.S.true, sp.S.false) or guard.is_Relational:
            mask &= val != 0
    return mask


def json_points(values):
    return [float(v) if np.isfinite(v) else None for v in values]


def window(report):
    bounds = report.span or (-4, 4)
    given = report.equation.conditions
    if report.span is None and given:
        xs = [float(x) for _, x in given]
        span = max(3, min(10, abs(xs[0]) / 2))
        bounds = min(xs)-span, max(xs)+span
    return bounds


def parameter_cases(curve):
    parameters = [c for c in C if curve.expr.has(c)]
    if not parameters:
        return [(curve.label, {}, False)]
    first, *others = parameters
    zero = dict.fromkeys(others, 0)
    return [(f'{first.name.replace("_", "")} = {k}' + (' · demás = 0' if others else ''),
             {first: k, **zero}, True) for k in (-1, 0, 1)]


def domains(guards, xs):
    domain = sp.Interval(float(xs[0]), float(xs[-1]))
    whole = domain
    for expr in guards:
        if expr.free_symbols - {X}:
            continue
        if expr.is_Relational:
            try:
                domain = domain.intersect(expr.as_set())
            except NotImplementedError:
                continue
        elif expr == sp.S.false:
            return sp.S.EmptySet
        elif expr not in (sp.S.true, sp.S.false) and X in expr.free_symbols:
            try:
                domain = domain.intersect(continuous_domain(expr, X, whole))
            except (NotImplementedError, ValueError, TypeError):
                pass
    return domain


def explicit_traces(e, expression, guards, xs, label, partial):
    derivatives = {di: derivative(expression, X, i) for i, di in enumerate(D[:e.order+1])}
    admissibility = [guard.subs(derivatives, simultaneous=True) for guard in guards]
    safeguards = [*admissibility, expression, derivatives[D[e.order]]]
    ys = numeric(expression, (X,), xs)
    ys[~allowed(safeguards, (X,), xs)] = np.nan
    points = {point for _, point in e.conditions}
    outer = (min(float(xs[0]), *(float(p) for p in points)),
             max(float(xs[-1]), *(float(p) for p in points))) if points else xs
    domain = domains(safeguards, outer)
    intervals = list(domain.args) if isinstance(domain, sp.Union) else [domain]
    segments = []
    for interval in intervals:
        if not isinstance(interval, sp.Interval):
            continue
        # Si se solicita otra ventana, la rama conectada se determina en
        # el intervalo que también contiene los datos iniciales.
        if points and not all(interval.contains(p) == sp.S.true for p in points):
            continue
        ab = float(interval.start), float(interval.end)
        lower = xs > ab[0] if interval.left_open else xs >= ab[0]
        upper = xs < ab[1] if interval.right_open else xs <= ab[1]
        index = lower & upper
        if np.count_nonzero(np.isfinite(ys[index])) < 2:
            continue
        segments.append({'kind': 'line', 'name': label, 'x': xs[index].tolist(),
                         'y': json_points(ys[index]), 'sample': partial,
                         'legend': not segments})
    return segments


def contour_trace(curve, e, expression, guards, xs, label, partial, known_y):
    dy, fy = implicit_derivatives(type(curve)(expression, True), e.order)
    if dy is None:
        return None
    full = [guard.subs(dy, simultaneous=True) for guard in guards] + [1/fy]
    half = max(2.5, min(12, abs(known_y)/2)) if known_y is not None else 5
    center = known_y if known_y is not None else 0
    yy = np.linspace(center-half, center+half, 131)
    a, b = np.meshgrid(xs[::2], yy)
    zz = numeric(expression, (X, Y), a, b)
    zz[~allowed(full, (X, Y), a, b)] = np.nan
    # Las discontinuidades que invierten signo entre muestras no son ceros.
    signs = numeric(fy, (X, Y), a, b)
    jumps = np.isfinite(signs[1:]) & np.isfinite(signs[:-1]) & (np.signbit(signs[1:]) != np.signbit(signs[:-1]))
    zz[:-1][jumps] = np.nan
    if not np.any(zz < 0) or not np.any(zz > 0):
        return None
    return {'kind': 'contour', 'name': label, 'x': a[0].tolist(), 'y': yy.tolist(),
            'z': [json_points(row) for row in zz], 'sample': partial, 'legend': True}


def field(e, xs, y0):
    parts = slope_parts(e)
    if parts is None:
        return None
    _, a, slope = parts
    ycenter = y0 if y0 is not None else 0
    xcoords = np.linspace(xs[0], xs[-1], 18)
    ycoords = np.linspace(ycenter-4, ycenter+4, 15)
    xx, yy = np.meshgrid(xcoords, ycoords)
    ratios = numeric(slope, (X, Y), xx, yy)
    guards = tuple(item.subs(D[1], slope) for item in (*e.restrictions, 1/a))
    ok = np.isfinite(ratios) & allowed(guards, (X, Y), xx, yy)
    dx = 0.29*(xcoords[1]-xcoords[0])
    dy = 0.29*(ycoords[1]-ycoords[0])
    traces_x, traces_y = [], []
    for a, b, slope in zip(xx[ok], yy[ok], ratios[ok]):
        angle = np.arctan2(slope*dx, dy)
        sx, sy = dx*np.cos(angle), dy*np.sin(angle)
        traces_x.extend([float(a-sx), float(a+sx), None])
        traces_y.extend([float(b-sy), float(b+sy), None])
    return {'kind': 'field', 'name': 'Campo de pendientes', 'x': traces_x, 'y': traces_y} if traces_x else None


def graph(report, custom_range=None):
    if not report.curves and not report.parametric:
        return None
    e = report.equation
    lo, hi = custom_range or window(report)
    low, high = (float(value) if value is not None else None for value in report.interval)
    lo = max(lo, low) if low is not None else lo
    hi = min(hi, high) if high is not None else hi
    if hi <= lo:
        return None
    xs = np.linspace(lo, hi, SAMPLES, endpoint=high is None or hi != high)
    initials = [(float(x), float(y)) for (n, x), y in e.conditions.items() if n == 0]
    y0 = initials[0][1] if initials else None
    traces = []
    selection = report.curves
    # Un solo nivel por familia implícita basta para que se lean las ramas.
    for curve in selection[:6]:
        if curve.expr.has(sp.Integral):
            continue
        cases = parameter_cases(curve)
        if curve.implicit and len(cases) == 3:
            cases = [cases[1], cases[2], cases[0]]
        for label, substitutions, partial in cases:
            label = f'{curve.label} · {label}' if partial else label
            expression = curve.expr.subs(substitutions, simultaneous=True)
            guards = (*e.restrictions, *(r.subs(substitutions, simultaneous=True) for r in curve.guards))
            if invalid(expression):
                continue
            if curve.implicit:
                trace = contour_trace(curve, e, expression, guards, xs, label, partial, y0)
                if trace:
                    traces.append(trace)
                    if partial:
                        break
            else:
                traces.extend(explicit_traces(e, expression, guards, xs, label, partial))
    for curve in report.parametric:
        center = float(curve.initial) if curve.initial is not None else 0
        params = np.linspace(center-6, center+6, 601)
        constants = {key: 1 for key in C if curve.x.has(key) or curve.y.has(key)}
        x = numeric(curve.x.subs(constants), (curve.parameter,), params)
        y = numeric(curve.y.subs(constants), (curve.parameter,), params)
        valid = allowed(tuple(g.subs(constants) for g in curve.guards), (curve.parameter,), params)
        valid &= np.isfinite(x) & np.isfinite(y) & (x >= lo) & (x <= hi)
        if not np.any(valid):
            continue
        speed = numeric(derivative(curve.x.subs(constants), curve.parameter), (curve.parameter,), params)
        jumps = (np.abs(np.diff(x)) > (hi-lo)/2) | (np.signbit(speed[:-1]) != np.signbit(speed[1:]))
        valid[1:][jumps] = False
        x[~valid] = y[~valid] = np.nan
        label = curve.label + (' · C1 = 1' if constants else '')
        traces.append({'kind': 'line', 'name': label, 'x': json_points(x), 'y': json_points(y),
                       'sample': bool(constants), 'legend': True})
    inside = [(x, y) for x, y in initials if lo <= x <= hi]
    if inside:
        traces.append({'kind': 'points', 'name': 'Condición inicial', 'legend': True,
                       'x': [a for a, _ in inside], 'y': [b for _, b in inside]})
    field_data = field(e, xs, y0) if e.order == 1 and not report.axes else None
    if not any(item['kind'] != 'points' for item in traces):
        return None
    axes = report.axes or (e.xname, e.yname)
    return {'axes': axes, 'traces': traces, 'field': field_data,
            'range': [lo, hi], 'implicit': any(t['kind'] == 'contour' for t in traces),
            'sample': any(t.get('sample') for t in traces)}
