"""EDO lineales de segundo orden y de orden superior."""
from __future__ import annotations

from math import prod

import sympy as sp

from edo_entrada import leer_funcion
from edo_nucleo import (C, D, R, X, Y, Curve, EntradaInvalida, clean, eq,
                        linear_parts, primitive, reduce_residual)

YP, YH = sp.symbols('y_p y_h')
OP = sp.Symbol('D')


def operator(coeff, expr):
    return sum(a*sp.diff(expr, X, i) for i, a in enumerate(coeff) if a != 0)


def characteristic(coeff, cauchy=False):
    if cauchy:
        return sp.expand(sum(a*prod((R-j for j in range(i)), start=1)
                             for i, a in enumerate(coeff)))
    return sum(a*R**i for i, a in enumerate(coeff))


def basis_from_roots(poly, degree, coordinate):
    roots = sp.roots(poly, R)
    if sum(roots.values()) != degree:
        raise EntradaInvalida('No se obtuvieron todas las raíces simbólicas del polinomio característico.')
    base = []
    t = sp.log(coordinate) if coordinate is not None else X
    for root, multiplicity in sorted(roots.items(), key=lambda item: sp.default_sort_key(item[0])):
        alpha, beta = map(clean, root.as_real_imag())
        if beta == 0:
            base.extend(clean(t**j * sp.exp(alpha*t)) for j in range(multiplicity))
        elif beta.is_positive:
            if roots.get(sp.conjugate(root)) != multiplicity and not any(
                    clean(other-sp.conjugate(root)) == 0 and m == multiplicity for other, m in roots.items()):
                raise EntradaInvalida('No se pudo agrupar el par de raíces complejas conjugadas.')
            for j in range(multiplicity):
                base.extend((t**j*sp.exp(alpha*t)*sp.cos(beta*t), t**j*sp.exp(alpha*t)*sp.sin(beta*t)))
    if len(base) != degree:
        raise EntradaInvalida('No se pudo construir una base real con todas las raíces obtenidas.')
    return roots, base


def _root_label(root, multiplicity):
    if multiplicity == 1:
        return eq(R, root)
    return eq(R, root), eq(sp.Symbol('m'), multiplicity)


def characteristic_steps(e, report, coeff, cauchy, sign=0):
    poly = characteristic(coeff, cauchy)
    coordinate = (sign*X if sign else sp.Abs(X)) if cauchy else None
    roots, base = basis_from_roots(poly, e.order, coordinate)
    report.step('Formar el polinomio característico',
                'Prueba una potencia de |x| en cada intervalo que evita cero y usa los factores r(r−1)… en las derivadas.' if cauchy
                else 'Para la ecuación homogénea asociada, prueba una exponencial. El exponente satisface este polinomio.',
                eq(Y, coordinate**R if cauchy else sp.exp(R*X)), eq(poly, 0))
    math = []
    for root, multiplicity in roots.items():
        pair = _root_label(root, multiplicity)
        math.extend(pair if isinstance(pair, tuple) else (pair,))
    report.step('Encontrar las raíces y sus multiplicidades',
                'Cada raíz real aporta un modo. Una raíz repetida añade potencias de la variable transformada. Los pares complejos aportan seno y coseno reales.',
                *math)
    yh = sum(c*b for c, b in zip(C, base))
    report.step('Construir la solución homogénea', 'Combina los modos independientes de la ecuación homogénea.', eq(YH, yh))
    return poly, base, yh


def _trig_term(expr, kind):
    phase = sp.expand(expr.args[0])
    beta = phase.coeff(X)
    offset = clean(phase-beta*X)
    if offset.has(X) or not finite_constant(beta):
        return None
    if kind == sp.sin:
        return beta, sp.sin(offset), sp.cos(offset)
    return beta, sp.cos(offset), -sp.sin(offset)


def finite_constant(value):
    return not value.has(X) and value.is_number and value.is_real is True


def forcing_groups(expression):
    """Descomponer en polinomios por frecuencia y tasa exponencial."""
    groups = {}
    for item in sp.Add.make_args(sp.expand(expression, power_exp=False, log=False)):
        alpha, beta = sp.S.Zero, sp.S.Zero
        cos_factor, sin_factor = sp.S.One, sp.S.Zero
        if item == 0:
            continue
        coefficient = []
        found_trig = False
        for factor in sp.Mul.make_args(item):
            if not factor.has(X):
                coefficient.append(factor)
            elif factor.func == sp.exp:
                exponent = sp.expand(factor.args[0])
                rate = exponent.coeff(X)
                offset = clean(exponent-rate*X)
                if not finite_constant(rate) or not finite_constant(offset):
                    return None
                alpha += rate
                coefficient.append(sp.exp(offset))
            elif factor.func in (sp.sin, sp.cos) and not found_trig:
                trig = _trig_term(factor, factor.func)
                if trig is None:
                    return None
                beta, cos_factor, sin_factor = trig
                if beta.is_negative:
                    beta, sin_factor = -beta, -sin_factor
                found_trig = True
            else:
                coefficient.append(factor)
        try:
            polynomial = sp.Poly(prod(coefficient), X).as_expr()
        except sp.PolynomialError:
            return None
        key = alpha, beta
        old_cos, old_sin = groups.get(key, (0, 0))
        groups[key] = (sp.expand(old_cos+polynomial*cos_factor), sp.expand(old_sin+polynomial*sin_factor))
    return {key: parts for key, parts in groups.items() if any(parts)}


def undetermined(e, report, coeff, forcing, poly, annihilator=False):
    groups = forcing_groups(forcing)
    if groups is None:
        return None
    trial = 0
    unknowns = []
    annihilating = 1
    multiplicities = []
    for (alpha, beta), parts in groups.items():
        degree = max(int(sp.degree(part, X)) for part in parts if part != 0)
        if degree > 12 or len(unknowns) > 32:
            raise EntradaInvalida('El término independiente supera el tamaño de ensayo admitido.')
        root = alpha+sp.I*beta
        shift = 0
        p = poly
        while reduce_residual(p.subs(R, root)) == 0 and shift <= e.order:
            p = sp.diff(p, R)
            shift += 1
        if shift:
            multiplicities.append(eq(sp.Symbol('s'), shift))
        a = [sp.Symbol(f'A_{len(unknowns)+i}', real=True) for i in range(degree+1)]
        unknowns.extend(a)
        first = sum(v*X**i for i, v in enumerate(a))
        if beta:
            b = [sp.Symbol(f'B_{len(unknowns)+i}', real=True) for i in range(degree+1)]
            unknowns.extend(b)
            second = sum(v*X**i for i, v in enumerate(b))
            harmonics = first*sp.cos(beta*X)+second*sp.sin(beta*X)
            annihilating *= ((OP-alpha)**2+beta**2)**(degree+1)
        else:
            harmonics = first
            annihilating *= (OP-alpha)**(degree+1)
        trial += X**shift*sp.exp(alpha*X)*harmonics
    if annihilator:
        report.step('Construir el operador anulador', 'Cada factor elimina un bloque del término independiente. Aplicar el anulador a ambos lados produce una ecuación homogénea ampliada. Solo los modos adicionales se usan en el ensayo particular.',
                    eq(sp.Symbol('A(D)'), annihilating),
                    eq(annihilating*poly.subs(R, OP), 0))
    report.step('Proponer una solución particular',
                'Escoge el mismo tipo de términos que aparece en el forzamiento. Ante una raíz compartida, multiplica el bloque por la potencia que indica su multiplicidad.',
                *multiplicities, eq(YP, trial))
    lhs = sp.expand(operator(coeff, trial))
    by_group = forcing_groups(lhs-forcing)
    if by_group is None:
        return None
    conditions = [term for parts in by_group.values() for component in parts
                  for term in sp.Poly(component, X).all_coeffs() if term != 0]
    values = sp.linsolve(conditions, unknowns)
    if not isinstance(values, sp.FiniteSet) or len(values) != 1:
        return None
    assignment = dict(zip(unknowns, next(iter(values))))
    if any(expr.has(*unknowns) for expr in assignment.values()):
        return None
    report.step('Igualar coeficientes', 'Sustituye la propuesta y sus derivadas. Compara potencias dentro de cada bloque exponencial o trigonométrico.',
                eq(lhs, forcing), *(eq(expr, 0) for expr in conditions),
                *(eq(var, val) for var, val in assignment.items()))
    return clean(trial.subs(assignment))


def reduction(e, report, coeff, known_text):
    y1, implicit, known_guards = leer_funcion(known_text, e)
    if implicit or y1 == 0 or y1.has(*C) or reduce_residual(operator(coeff, y1)) != 0:
        raise EntradaInvalida('Ingresa una solución explícita no nula de la ecuación homogénea asociada.')
    _, a1, a2 = coeff
    p = clean(a1/a2)
    vp = clean(sp.exp(-primitive(p))/y1**2)
    v = primitive(vp)
    y2 = clean(y1*v)
    wronskian = clean(y1*sp.diff(y2, X)-sp.diff(y1, X)*y2)
    if wronskian == 0 or reduce_residual(operator(coeff, y2)) != 0:
        raise EntradaInvalida('No se pudo comprobar una segunda solución linealmente independiente con la función dada.')
    report.step('Verificar la solución conocida de la homogénea',
                'Sustituye la solución de partida y sus derivadas en la homogénea asociada.',
                eq(sp.Symbol('y_1'), y1), eq(operator(coeff, y1), 0))
    report.step('Reducir el orden con un producto',
                'Propón y₂ = vy₁ y cancela los términos ya satisfechos por y₁. Resuelve para v′ e integra una vez.',
                eq(sp.Symbol("v′"), vp), eq(sp.Symbol('v'), v), eq(sp.Symbol('y_2'), y2),
                eq(sp.Symbol('W'), wronskian))
    return [y1, y2], (1/y1, *known_guards)


def variation(report, coeff, force, base):
    y1, y2 = base
    g = clean(force/coeff[-1])
    p = clean(coeff[1]/coeff[-1])
    q = clean(coeff[0]/coeff[-1])
    w = clean(y1*sp.diff(y2, X)-sp.diff(y1, X)*y2)
    if w == 0:
        return None, ()
    u1, u2 = clean(-y2*g/w), clean(y1*g/w)
    int1, int2 = primitive(u1), primitive(u2)
    particular = clean(y1*int1+y2*int2)
    report.step('Normalizar y calcular el wronskiano', 'Deja coeficiente uno delante de la segunda derivada y utiliza las dos soluciones independientes.',
                eq(D[2]+p*D[1]+q*Y, g), eq(sp.Symbol('W'), w))
    report.step('Variar las dos constantes de la solución homogénea',
                'Resuelve las ecuaciones auxiliares para u₁′ y u₂′, integra y forma la solución particular.',
                eq(sp.Symbol("u₁′"), u1), eq(sp.Symbol("u₂′"), u2),
                eq(sp.Symbol('u_1'), int1), eq(sp.Symbol('u_2'), int2), eq(YP, particular))
    return particular, (1/w,)


def variation_n(report, coeff, force, base):
    n = len(base)
    matrix = sp.Matrix([[sp.diff(y, X, i) for y in base] for i in range(n)])
    w = clean(matrix.det(method='berkowitz'))
    if w == 0:
        return None, ()
    g = clean(force/coeff[-1])
    rhs = sp.Matrix([0]*(n-1)+[g])
    derivatives = matrix.inv(method='DM') * rhs
    rates = [clean(value) for value in derivatives]
    integrals = [primitive(rate) for rate in rates]
    report.step('Construir la matriz wronskiana',
                'Sus filas contienen las derivadas de los modos hasta orden n − 1. Normaliza el forzamiento y coloca ese término en la última entrada del sistema.',
                eq(sp.Symbol('W'), w), matrix, rhs)
    report.step('Obtener las funciones que reemplazan a las constantes',
                'Resuelve el sistema para las derivadas de los parámetros. Integra cada una y combina los modos con los nuevos parámetros.',
                *(eq(sp.Symbol(f'u_{i}′'), v) for i, v in enumerate(rates, start=1)),
                *(eq(sp.Symbol(f'u_{i}'), v) for i, v in enumerate(integrals, start=1)))
    return clean(sum(y*u for y, u in zip(base, integrals))), (1/w,)


def higher_order(e, report, method, known_text):
    parts = linear_parts(e)
    if not parts:
        return None
    coeff, force = parts
    # Dividir por un factor común, conservando el dominio de la forma original.
    normalized = [clean(a/coeff[-1]) for a in coeff]
    constant = all(not a.has(X) for a in normalized)
    cauchy_coeff = [clean(a*X**(e.order-i)) for i, a in enumerate(normalized)]
    cauchy = (not constant and e.order == 2
              and all(not a.has(X) for a in cauchy_coeff))
    uses_known = e.order == 2 and bool(known_text) and method in ('auto', 'reduccion', 'variacion')
    guards = (1/coeff[-1],)
    if constant and coeff[-1].has(X):
        force = clean(force/coeff[-1])
        coeff = normalized
    if method == 'auto':
        if uses_known and not constant and not cauchy:
            method = 'reduccion' if force == 0 else 'variacion'
        elif constant:
            if force == 0:
                method = 'caracteristica'
            elif forcing_groups(force) is not None:
                method = 'indeterminados'
            else:
                method = 'variacion'
        elif cauchy:
            method = 'cauchy'
        else:
            return None
    if method == 'caracteristica' and (not constant or force != 0):
        return None
    if method in ('indeterminados', 'anulador') and (not constant or force == 0):
        return None
    if method == 'cauchy' and not cauchy:
        return None
    if method == 'reduccion' and (not uses_known or force != 0):
        return None
    if method == 'variacion' and (force == 0 or not (constant or cauchy or uses_known)):
        return None
    sign = 0
    if cauchy:
        points = {sp.sign(x0) for _, x0 in e.conditions}
        report.notes.append(f'En Cauchy–Euler trabaja por separado en {e.xname} > 0 y {e.xname} < 0.')
        if len(points) > 1 or 0 in points:
            report.notes.append('Los datos deben estar en un solo intervalo regular que evite el punto singular.')
            return method, []
        sign = next(iter(points), 0)
        guards += (1/X,)
        if sign:
            guards += (sign*X > 0,)
    if uses_known and (method == 'reduccion' or not constant and not cauchy):
        base, extra = reduction(e, report, coeff, known_text)
        guards += extra
        poly = None
        yh = sum(c*b for c, b in zip(C, base))
        report.step('Combinar las soluciones independientes', 'Una combinación lineal de la base da la solución homogénea.', eq(YH, yh))
    else:
        poly, base, yh = characteristic_steps(e, report, cauchy_coeff if cauchy else coeff, cauchy, sign)
    if force == 0:
        return method, [Curve(yh, guards=guards)]
    if method in ('variacion', 'cauchy'):
        vary = variation if e.order == 2 else variation_n
        yp, extra = vary(report, coeff, force, base)
        guards += extra
    else:
        yp = undetermined(e, report, coeff, force, poly, method == 'anulador')
    if yp is None:
        return None
    report.step('Aplicar superposición', 'Suma la solución particular a la solución de la homogénea asociada.',
                eq(YP, yp), eq(Y, yh+yp))
    return method, [Curve(clean(yh+yp), guards=guards)]


def oscillator_checks(report, mass, damping, stiffness, force):
    # Clasificación del modelo mecánico con los parámetros físicos del ejercicio.
    discriminant = clean(damping**2-4*mass*stiffness)
    if damping == 0:
        behavior = 'sin amortiguamiento'
    elif discriminant == 0:
        behavior = 'amortiguamiento crítico'
    elif discriminant.is_positive:
        behavior = 'sobreamortiguado'
    else:
        behavior = 'subamortiguado'
    report.facts.extend([('Régimen natural', behavior), ('Excitación', 'Libre' if force == 0 else 'Forzada')])
    report.step('Relacionar el modelo con sus parámetros', 'Por la segunda ley de Newton, el término de masa multiplica la aceleración, el amortiguamiento multiplica la velocidad y la rigidez multiplica el desplazamiento.',
                eq(mass*D[2]+damping*D[1]+stiffness*Y, force),
                eq(sp.Symbol('Δ'), discriminant))


def qualitative(e, report):
    from edo_nucleo import regular_point, defined_at, record_solutions

    coefficient = clean(e.residual.coeff(D[2]))
    if coefficient == 0 or coefficient.has(D[2]):
        report.notes.append('El análisis necesita una forma local explícita para la aceleración.')
        return
    acceleration = clean(-e.residual.subs(D[2], 0)/coefficient)
    if reduce_residual(e.residual-coefficient*(D[2]-acceleration)) != 0:
        report.notes.append('La forma escrita no permite aislar una sola expresión para la aceleración.')
        return
    report.step('Aislar la aceleración',
                'Su signo indica si la pendiente de la curva crece o decrece en cada punto regular.',
                eq(D[2], acceleration))
    if len(e.conditions) == 2:
        points = {p for _, p in e.conditions}
        if len(points) == 1:
            point = points.pop()
            y0 = e.conditions.get((0, point))
            v0 = e.conditions.get((1, point))
            if y0 is not None and v0 is not None:
                derivatives = [sp.diff(acceleration, Y), sp.diff(acceleration, D[1])]
                substitutions = {X: point, Y: y0, D[1]: v0}
                rhs_guards = [r.subs(D[2], acceleration) for r in e.restrictions]
                continuous = regular_point((acceleration, 1/coefficient, *rhs_guards), substitutions)
                unique = continuous and regular_point(derivatives, substitutions)
                if unique:
                    text = 'La aceleración y sus parciales respecto de la posición y la velocidad son continuas cerca del dato completo. El problema tiene solución única local.'
                elif continuous:
                    text = 'La continuidad de la aceleración garantiza existencia local. Las parciales requeridas para garantizar unicidad no pudieron certificarse.'
                else:
                    text = 'La continuidad requerida cerca del dato inicial no pudo certificarse con la ecuación escrita.'
                report.step('Revisar el entorno del dato inicial', text, *derivatives)
    if acceleration.has(X):
        return
    at_rest = clean(acceleration.subs(D[1], 0))
    report.step('Identificar condiciones de equilibrio',
                'Una solución constante tiene velocidad cero y debe anular la aceleración en su dominio.',
                eq(at_rest, 0))
    initial = [(x, value) for (n, x), value in e.conditions.items() if n == 0]
    if initial:
        y0 = initial[0][1]
        point = {Y: y0, D[1]: 0, D[2]: 0}
        if at_rest.subs(Y, y0) == 0 and reduce_residual(e.residual.subs(point)) == 0:
            if defined_at((*e.restrictions, 1/coefficient), point):
                record_solutions(report, [Curve(y0, label='Solución de equilibrio')])
    elif at_rest != 0:
        roots = sp.solveset(at_rest, Y, domain=sp.S.Reals)
        if isinstance(roots, sp.FiniteSet):
            curves = [Curve(root, label='Solución de equilibrio') for root in roots
                      if defined_at((*e.restrictions, 1/coefficient), {Y: root, D[1]: 0, D[2]: 0})]
            if curves:
                record_solutions(report, curves)
