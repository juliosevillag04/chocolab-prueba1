"""Muestreo de curvas, superficies, regiones y campos para Plotly."""
import numpy as np
import sympy as sp

from av_nucleo import approx, clean, numeric_grid


def limits_array(bounds, count):
    a, b = map(approx, bounds)
    if a is None or b is None or abs(a) > 1e7 or abs(b) > 1e7:
        return None
    return np.linspace(a, b, count)


def serial(data):
    return np.where(np.isfinite(data) & (np.abs(data) < 1e14), data, None).tolist()


def trail(name, coordinates, markers=False):
    three = len(coordinates) == 3
    keys = ('x', 'y', 'z') if three else ('x', 'y')
    return {'type': 'scatter3d' if three else 'scatter', 'mode': 'lines+markers' if markers else 'lines',
            'name': name, 'connectgaps': False, 'line': {'width': 5 if three else 2.5},
            **{key: serial(np.asarray(values, dtype=float)) for key, values in zip(keys, coordinates)}}


def vector_plot(result, vectors, origin=None):
    traces = []
    for label, q in vectors:
        start = origin if origin is not None else sp.zeros(len(q), 1)
        traces.append(trail(label, [[approx(a), approx(b)] for a, b in zip(start, start + q)], True))
    result.plot = {'title': 'Vectores y extremos', 'traces': traces}


def curve_trace(name, expression, parameter, bounds, guards=()):
    samples = limits_array(bounds, 141)
    if samples is None:
        return None
    grid = (samples,)
    values = [numeric_grid(q, (parameter,), grid) for q in expression]
    mask = np.ones(samples.shape, dtype=bool)
    for guard in guards:
        mask &= np.isfinite(numeric_grid(guard, (parameter,), grid))
    return trail(name, [np.where(mask, c, np.nan) for c in values])


def curve(result, expressions, parameter, bounds, sample_table=True, label='Trayectoria'):
    values = [q.value for q in expressions]
    guards = [guard for q in expressions for guard in q.guards]
    trace = curve_trace(label, values, parameter, bounds, guards)
    if trace is None:
        return
    result.plot = {'title': label, 'traces': [trace]}
    if sample_table:
        a, b = bounds
        rows = []
        for i in range(5):
            point = clean(a+(b-a)*sp.Rational(i, 4))
            vals = [approx(q.subs(parameter, point)) for q in (*values, *guards)]
            coords = [f'{n:.7g}' if n is not None and None not in vals else 'Fuera del dominio' for n in vals[:len(values)]]
            rows.append((str(point), *coords))
        result.grid([str(parameter), *list('xyz'[:len(values)])], rows)


def sheet(result, coordinates, parameters, bounds, label='Superficie', guards=()):
    spans = [limits_array(interval, 35) for interval in bounds]
    if any(span is None for span in spans):
        return
    grids = np.meshgrid(*spans, indexing='xy')
    values = [numeric_grid(q, parameters, grids) for q in coordinates]
    mask = np.ones(grids[0].shape, dtype=bool)
    for guard in guards:
        mask &= np.isfinite(numeric_grid(guard, parameters, grids))
    values = [serial(np.where(mask, c, np.nan)) for c in values]
    if not any(k is not None for row in values[2] for k in row):
        return
    result.plot = {'title': label, 'traces': [{'type': 'surface', 'name': label,
                   'x': values[0], 'y': values[1], 'z': values[2], 'showscale': False,
                   'opacity': .86, 'colorscale': [[0, '#a76b4d'], [1, '#efc79b']]}]}


def outline(result, segments, parameter, name='Región de integración'):
    traces = []
    for i, (path, bounds) in enumerate(segments, 1):
        trace = curve_trace(f'Tramo {i}', path, parameter, bounds)
        if trace:
            traces.append(trace)
    if traces:
        result.plot = {'title': name, 'traces': traces}


def field_plane(result, values, variables, guards=(), center=None):
    if center is None:
        center = (0, 0)
    coords = [np.linspace(a - 3, a + 3, 13) for a in center]
    xx, yy = np.meshgrid(*coords)
    fx, fy = (numeric_grid(q, variables, (xx, yy)) for q in values)
    mask = np.isfinite(fx) & np.isfinite(fy)
    for guard in guards:
        mask &= np.isfinite(numeric_grid(guard, variables, (xx, yy)))
    scale = np.maximum(1, np.hypot(fx, fy))
    traces = [[], []]
    for px, py, a, b, size in zip(xx[mask], yy[mask], fx[mask], fy[mask], scale[mask]):
        dx, dy = .21*a/size, .21*b/size
        if dx == 0 and dy == 0:
            continue
        ex, ey = px+dx, py+dy
        traces[0].extend((px, ex, ex-.23*dx+.22*dy, ex, ex-.23*dx-.22*dy, np.nan))
        traces[1].extend((py, ey, ey-.23*dy-.22*dx, ey, ey-.23*dy+.22*dx, np.nan))
    if traces[0]:
        result.plot = {'title': 'Campo vectorial en el plano', 'traces': [trail('Dirección del campo', traces)]}
        result.notes.append('La longitud de las flechas se reescala para facilitar la lectura del campo.')
