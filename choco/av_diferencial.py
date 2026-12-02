"""Cálculo diferencial de funciones de varias variables."""
from itertools import combinations

import sympy as sp

from av_graficas import sheet
from av_nucleo import (
    XYZ, EntradaInvalida, Expression, Result, clean, eq, nonzero, norm,
    real, t, u, v, vzero, w, x, y, z, zero,
)


def restrictions(expression):
    """Describe las restricciones explícitas, incluidas las de factores cancelados."""
    conditions = []
    for expr in (expression.value, *expression.guards):
        for q in sp.preorder_traversal(expr):
            if q.func == sp.log:
                conditions.append(sp.Gt(q.args[0], 0))
            elif q.func in (sp.asin, sp.acos):
                conditions.append(sp.Le(sp.Abs(q.args[0]), 1))
            elif q.func in (sp.tan, sp.sec, sp.cot, sp.csc):
                trig = sp.cos if q.func in (sp.tan, sp.sec) else sp.sin
                conditions.append(sp.Ne(trig(q.args[0]), 0))
            elif q.is_Pow:
                base, exponent = q.args
                if exponent.is_integer:
                    if exponent.is_negative:
                        conditions.append(sp.Ne(base, 0))
                elif exponent.is_Rational and exponent.q % 2 == 0:
                    conditions.append(sp.Gt(base,0) if exponent < 0 else sp.Ge(base,0))
                elif exponent.is_Rational and exponent.is_negative:
                    conditions.append(sp.Ne(base,0))
                elif not exponent.is_Rational and base.is_positive is not True:
                    conditions.append(f'Estudia cuándo {q} es real y finita.')
    return list(dict.fromkeys(q for q in conditions if q is not sp.S.true))


def local_regular(expression, point, *, smooth=False):
    try:
        expression.at(point)
    except EntradaInvalida:
        return False
    for condition in restrictions(expression):
        if isinstance(condition, str):
            return False
        if condition.subs(point) is not sp.S.true:
            return False
        if condition.rel_op in ('<=', '>=') and zero((condition.lhs-condition.rhs).subs(point)):
            return False
    if smooth:
        abs_args = expression.value.atoms(sp.Abs)
        if any(zero(q.args[0].subs(point)) for q in abs_args):
            return False
        for q in expression.value.atoms(sp.Pow):
            if q.exp.is_integer is not True and zero(q.base.subs(point)):
                return False
    return True


def smooth_at(expression, point):
    if not local_regular(expression, point, smooth=True):
        raise EntradaInvalida('No se puede aplicar esta fórmula de diferenciabilidad en el punto indicado. Revisa el dominio, raíces y valores absolutos.')


def scalar(data, key='f'):
    axes = data.choice('dim',('xy','xyz','xyzw'))
    variables = (*XYZ,w)[:len(axes)]
    return data.expression(key,variables), axes, variables


def higher_partials(data):
    f, axes, variables = scalar(data)
    order = int(data.choice('order',tuple(str(i) for i in range(1,7))))
    sequence = tuple(data.choice(f'derivative{i}',tuple(axes)) for i in range(1,order+1))
    gradient = sp.Matrix([clean(sp.diff(f.value,q)) for q in variables])
    hessian = sp.hessian(f.value,variables).applyfunc(clean)
    res = Result('Derivadas parciales')
    res.answer('Vector de primeras derivadas',gradient)
    res.answer('Matriz Hessiana de segundas derivadas',hessian)
    res.step('Deriva una variable a la vez', 'Al derivar respecto de una variable, trata las otras como constantes.',f.value,gradient)
    out = f.value
    for letter in sequence:
        var = variables[axes.index(letter)]
        before = sp.Derivative(out,var,evaluate=False)
        out = clean(sp.diff(out,var))
        res.step(f'Derivar respecto a {letter}', 'Aplica la derivada parcial a la expresión de la línea anterior.',eq(before,out))
    res.answer(f'Parcial en el orden {", ".join(sequence)}',out)
    reversed_partial = clean(sp.diff(f.value,*(variables[axes.index(q)] for q in reversed(sequence))))
    res.check('Compara el orden inverso', 'Con parciales de orden correspondiente continuas, el orden puede intercambiarse. La diferencia simbólica se muestra donde ambas expresiones están definidas.',
              clean(out-reversed_partial))
    return res


def cadena(data):
    f, axes, variables = scalar(data)
    mode = data.choice('mode',('curve','surface'))
    parameters = (t,) if mode == 'curve' else (u,v)
    components = data.vector('S',axes,parameters)
    mapping = {a:q.value for a,q in zip(variables,components)}
    gradient = sp.Matrix([sp.diff(f.value,q) for q in variables])
    j = sp.Matrix([q.value for q in components]).jacobian(parameters)
    composed = f.along(mapping)
    res = Result('Regla de la cadena')
    res.answer('Función compuesta',clean(composed.value))
    res.step('Deriva la función exterior', 'Calcula las parciales respecto de las variables originales y evalúalas en la sustitución.',gradient,gradient.subs(mapping,simultaneous=True))
    res.step('Deriva las funciones interiores', 'El jacobiano reúne las derivadas interiores por columnas, una por parámetro.', j)
    for i,p in enumerate(parameters):
        value = clean(gradient.subs(mapping,simultaneous=True).dot(j[:,i]))
        res.answer(f'Derivada respecto a {p}',value)
        res.step(f'Combina las derivadas respecto a {p}', 'Multiplica parciales exteriores por las derivadas interiores correspondientes y suma.',value)
        res.check(f'Derivación directa respecto a {p}', 'Deriva la expresión después de sustituir. El residuo esperado es cero en la región de diferenciabilidad.',
                  clean(sp.diff(composed.value,p)-value))
    return res


def directional(data):
    f, axes, variables = scalar(data)
    point,d = data.point('P',axes), nonzero(data.point('D',axes),'La dirección')
    substitutions = dict(zip(variables,point))
    smooth_at(f,substitutions)
    gradient = sp.Matrix([clean(sp.diff(f.value,q)) for q in variables])
    g = gradient.subs(substitutions)
    d_unit = d/norm(d)
    value = clean(g.dot(d_unit))
    res = Result('Gradiente y derivada direccional')
    for label,q in [('Gradiente simbólico',gradient),('Gradiente en P',g),('Dirección unitaria',d_unit),
                    ('Derivada direccional en P',value),('Máxima tasa de crecimiento en P',norm(g))]:
        res.answer(label,q)
    res.answer('Dirección de máximo crecimiento',g/norm(g) if not vzero(g) else 'Todas las direcciones tienen derivada cero')
    res.step('Calcula y evalúa el gradiente', 'Agrupa las primeras parciales y sustitúyelas en P.',gradient,g)
    res.step('Normaliza y proyecta', 'Divide la dirección por su magnitud. El resultado es la proyección escalar del gradiente sobre ella.',d_unit,value)
    restricted = f.value.subs(dict(zip(variables,point+t*d_unit)),simultaneous=True)
    res.check('Deriva sobre la recta en la dirección elegida', 'Restringe la función a P + t·û, deriva en t = 0 y compara.',clean(sp.diff(restricted,t).subs(t,0)),value)
    if axes == 'xy':
        surface_graph(res,f,point)
    return res


def surface_graph(res,f,point,label='Superficie z = f(x,y)'):
    spans = [(a-2,a+2) for a in point[:2]]
    sheet(res,(x,y,f.value),(x,y),spans,label,guards=f.guards)


def tangent(data):
    mode = data.choice('mode',('explicit','implicit'))
    if mode == 'explicit':
        f = data.expression('f',(x,y))
        point = data.point('P','xy')
        substitutions = dict(zip((x,y),point))
        smooth_at(f,substitutions)
        position = sp.Matrix([*point,f.at(substitutions)])
        expr = Expression(z-f.value,f.guards)
    else:
        expr = data.expression('f',XYZ,equation=True)
        position = data.point('P')
    substitutions = dict(zip(XYZ,position))
    smooth_at(expr,substitutions)
    if not zero(expr.at(substitutions)):
        raise EntradaInvalida('El punto P debe pertenecer a la superficie F = 0.')
    normal = nonzero(sp.Matrix([clean(expr.value.diff(q).subs(substitutions)) for q in XYZ]),'El gradiente en P')
    relation = normal.dot(sp.Matrix(XYZ)-position)
    res = Result('Plano tangente y recta normal')
    res.answer('Punto de tangencia',position)
    res.answer('Plano tangente',eq(relation,sp.S.Zero))
    res.answer('Recta normal',eq(sp.Symbol('r(t)'),position+t*normal))
    res.step('Escribe la superficie como un nivel', 'Para z = f(x,y), utiliza F = z − f(x,y). Para una ecuación implícita, lleva todos los términos a un lado.',eq(expr.value,sp.S.Zero))
    res.step('Evalúa el gradiente de F', 'El gradiente en P es normal al nivel. Usa ese vector en la forma punto-normal del plano y como director de la recta normal.',normal)
    res.check('Sustituye P', 'El punto pertenece a la superficie, al plano y a la recta con parámetro cero.',
              expr.at(substitutions),clean(relation.subs(substitutions)),position)
    d1,d2 = sp.Matrix([list(normal)]).nullspace()
    sheet(res,position+u*d1+v*d2,(u,v),((-2,2),(-2,2)),'Plano tangente')
    if mode == 'explicit':
        traces = res.plot.get('traces', [])
        surface_graph(res,f,position)
        if res.plot.get('traces') is not traces:
            res.plot.get('traces',[]).extend(traces)
        if traces:
            traces[0]['opacity'] = .45
            res.plot['title'] = 'Superficie y plano tangente'
    return res


def polynomial_bound(value, variables, point, candidate):
    """Certificado uniforme para cocientes racionales de orden positivo."""
    shifts = tuple(sp.Dummy(str(q),real=True) for q in variables)
    delta = clean((value-candidate).subs(dict(zip(variables,[a+b for a,b in zip(point,shifts)])),simultaneous=True))
    top,bottom = sp.fraction(sp.cancel(delta))
    try:
        p,q = (sp.Poly(a,*shifts) for a in (top,bottom))
    except sp.PolynomialError:
        return None
    if p.is_zero:
        return (sp.S.Zero,sp.S.One)
    den_order = min(sum(m) for m,c in q.terms())
    num_order = min(sum(m) for m,c in p.terms())
    if num_order <= den_order:
        return None
    leading = [(m,c) for m,c in q.terms() if sum(m) == den_order]
    if den_order == 0:
        coefficient = sp.Abs(leading[0][1])
    elif den_order == 2:
        form = sum(c*sp.prod(a**e for a,e in zip(shifts,m)) for m,c in leading)
        eigenvalues = list((sp.hessian(form,shifts)/2).eigenvals())
        if not (all(p.is_positive is True for p in eigenvalues) or all(p.is_negative is True for p in eigenvalues)):
            return None
        coefficient = min(map(sp.Abs,eigenvalues))
    elif den_order % 2 == 0:
        sign = sp.sign(leading[0][1])
        pure = [sum((sign*c for m,c in leading if m[i] == den_order),sp.S.Zero) for i in range(len(shifts))]
        if not all(c.is_positive is True for c in pure) or not all(sign*c>0 and all(e%2==0 for e in m) for m,c in leading):
            return None
        coefficient = min(pure)/len(shifts)**(den_order//2)
    else:
        return None
    return clean(2*sum(sp.Abs(c) for _,c in p.terms())/coefficient),num_order-den_order


def mult_limit(data):
    f, axes, variables = scalar(data)
    mode = data.choice('mode',('domain','limit'))
    res = Result('Dominio, límites y continuidad')
    conditions = restrictions(f)
    res.answer('Función',f.value)
    if conditions:
        for condition in conditions:
            res.answer('Condición de dominio',condition)
    else:
        res.answer('Dominio',f'Todo ℝ^{len(axes)} para la expresión introducida')
    res.step('Determina dónde es real y finita', 'Interseca las restricciones de denominadores, raíces, logaritmos y trigonometría. Se conservan las restricciones de la escritura original al simplificar.',*conditions)
    if mode == 'domain':
        if axes == 'xy':
            surface_graph(res,f,(sp.S.Zero,sp.S.Zero))
        return res
    point = data.point('P',axes)
    substitutions = dict(zip(variables,point))
    if local_regular(f,substitutions):
        value = f.at(substitutions)
        res.answer('Límite',value)
        res.answer('Continuidad en P','Continua en P')
        res.step('Sustituye por continuidad', 'Las operaciones que forman la función son continuas en un entorno del punto.',value)
        res.check('Compara con la evaluación directa', 'El valor en el punto coincide con el límite.',value)
    else:
        directions = list(sp.eye(len(axes)).columnspace())
        padding = [sp.S.Zero]*(len(axes)-2)
        directions += [sp.ones(len(axes),1),sp.Matrix([1,-1,*padding])]
        paths = [tuple(point+t*d) for d in directions]
        paths.extend((tuple(point+sp.Matrix([t,t**2,*padding])),
                      tuple(point+sp.Matrix([t**2,t,*padding]))))
        if data.choice('path',('default','custom')) == 'custom':
            path = data.vector('S',axes,(t,))
            if any(not zero(q.at({t:sp.S.Zero})-a) for q,a in zip(path,point)):
                raise EntradaInvalida('La trayectoria personalizada debe pasar por P cuando t = 0.')
            if all(zero(q.value-a) for q,a in zip(path,point)):
                raise EntradaInvalida('Escribe una trayectoria que se acerque a P desde otros puntos.')
            paths.append(tuple(q.value for q in path))
        rows, candidates = [], []
        for path in paths:
            q = f.along(dict(zip(variables,path)))
            try:
                from av_nucleo import domain
                d = domain(q,t)
                sides = [sign for sign,window in (('-',sp.Interval.open(-sp.oo,0)),('+',sp.Interval.open(0,sp.oo)))
                         if d.intersect(window).closure.contains(0) is sp.S.true]
                for sign in sides:
                    limit = sp.limit(q.value,t,0,dir=sign)
                    rows.append((sp.Tuple(*path),sign,q.value,limit))
                    if real(limit) or limit in (sp.oo,-sp.oo):
                        candidates.append(limit)
                if not sides:
                    rows.append((sp.Tuple(*path),'—',q.value,'Sin puntos válidos próximos'))
            except (ValueError,NotImplementedError,TypeError):
                rows.append((sp.Tuple(*path),'—',q.value,'Sin certificado de dominio o límite'))
        res.grid(['Trayectoria','Lado de t = 0','Expresión sobre la trayectoria','Límite'],rows)
        res.step('Compara trayectorias admisibles', 'Cada trayectoria forma un límite de una variable. Dos resultados diferentes prueban que el límite general no existe.')
        if candidates and any(a != candidates[0] and not zero(a-candidates[0]) for a in candidates[1:]):
            res.answer('Límite','No existe')
            res.check('Resultados incompatibles', 'La tabla contiene trayectorias o lados con límites diferentes.')
        else:
            candidate = candidates[0] if candidates else None
            active = [i for i,q in enumerate(variables) if f.value.has(q)] or list(range(len(variables)))
            proof = (polynomial_bound(f.value,tuple(variables[i] for i in active),[point[i] for i in active],candidate)
                     if candidate is not None and real(candidate) else None)
            if proof:
                coefficient,power = proof
                radius = sp.Symbol('r',nonnegative=True)
                res.answer('Límite',candidate)
                res.check('Cota uniforme', 'Para r = distancia a P suficientemente pequeña, el numerador tiene orden superior al denominador. Esta cota se cumple en toda dirección del dominio.',
                          sp.Le(sp.Symbol('|f−L|'),coefficient*radius**power,evaluate=False))
                try:
                    res.answer('Continuidad en P','Continua respecto a su dominio' if zero(f.at(substitutions)-candidate) else 'Discontinua en P')
                except EntradaInvalida:
                    res.answer('Continuidad en P','La función no está definida en P')
            else:
                res.answer('Límite', 'Las trayectorias examinadas no bastan para decidir el límite general')
                res.check('Alcance del método','La coincidencia en un conjunto de trayectorias requiere una cota válida para todos los acercamientos.')
    if axes == 'xy':
        surface_graph(res,f,point)
    return res


def classification(hessian):
    if hessian.rows == 0:
        return 'Punto aislado en la restricción regular'
    if hessian.is_positive_definite:
        return 'Mínimo local estricto'
    if hessian.is_negative_definite:
        return 'Máximo local estricto'
    if hessian.is_indefinite:
        return 'Punto de silla'
    return 'El criterio de segundo orden no concluye'


def solve_points(equations, variables):
    expressions = [clean(q) for q in equations]
    if all(q.is_polynomial(*variables) for q in expressions):
        if not any(expressions):
            return [], False
        roots = sp.nonlinsolve(expressions,variables)
        if roots is sp.S.EmptySet:
            return [], True
        if isinstance(roots,sp.FiniteSet):
            points = [tuple(q) for q in roots if isinstance(q,sp.Tuple)
                      and all(real(a) for a in q)]
            complete = all(isinstance(q,sp.Tuple) and all(a.is_number and (real(a) or a.is_real is False) for a in q) for q in roots)
            return points,complete
    roots = sp.solve(expressions,variables,dict=True)
    return [tuple(q[v] for v in variables) for q in roots if all(v in q and real(q[v]) for v in variables)],False


def stationary(data):
    f, axes, variables = scalar(data)
    objective = f.value
    grad = sp.Matrix([objective.diff(q) for q in variables])
    hessian = sp.hessian(objective,variables)
    res = Result('Puntos críticos y clasificación por Hessiano')
    res.step('Iguala el gradiente a cero', 'Resuelve simultáneamente las primeras derivadas. El criterio clasifica puntos interiores donde la función es dos veces diferenciable.',*(eq(q,sp.S.Zero) for q in grad))
    res.step('Construye la matriz Hessiana', 'Agrupa las segundas derivadas y evalúalas en cada candidato.',hessian)
    points,complete = solve_points(grad,variables)
    rows = []
    for point in points:
        sub = dict(zip(variables,point))
        if local_regular(f,sub,smooth=True):
            matrix = hessian.subs(sub).applyfunc(clean)
            rows.append((sp.Tuple(*point),f.at(sub),clean(matrix.det()),classification(matrix)))
    if rows:
        res.answer('Candidatos aislados clasificados',str(len(rows)))
        res.grid(['Punto','f(P)','Determinante del Hessiano','Clasificación'],rows)
        res.check('Revisa el sistema estacionario', 'El gradiente evaluado en los candidatos de la tabla es cero.',*(grad.subs(dict(zip(variables,p))).applyfunc(clean) for p in points[:12]))
    else:
        res.answer('Resultado','No se encontraron puntos estacionarios reales aislados y regulares')
    if not complete or len(rows) != len(points):
        res.notes.append('Pueden quedar familias, puntos no diferenciables o soluciones que requieren análisis por separado.')
    if axes == 'xy':
        surface_graph(res,f,points[0] if points else (sp.S.Zero,sp.S.Zero))
    return res


def lagrange(data):
    f, axes, variables = scalar(data)
    count = int(data.choice('count',('one','two')) == 'two') + 1
    if count >= len(axes):
        raise EntradaInvalida('Usa una restricción en 2D, o una o dos en 3D.')
    constraints = [data.expression(f'g{i}',variables,equation=True) for i in range(1,count+1)]
    gs = [q.value for q in constraints]
    multipliers = sp.symbols('lambda mu',real=True)[:count]
    lagrangian = f.value-sum(a*b for a,b in zip(multipliers,gs))
    jac = sp.Matrix(gs).jacobian(variables)
    equations = [lagrangian.diff(q) for q in variables]+gs
    candidates,complete = solve_points(equations,variables+multipliers)
    minors = [jac[:,indices].det() for indices in combinations(range(len(axes)),count)]
    singular, ranked_complete = solve_points(gs+minors,variables)
    res = Result('Extremos con multiplicadores de Lagrange')
    res.step('Escribe las restricciones como niveles cero', 'Para cada restricción usa gᵢ = 0 y un multiplicador independiente.',*(eq(q,sp.S.Zero) for q in gs))
    res.step('Deriva la lagrangiana', 'Iguala la derivada respecto de cada variable a cero y añade las restricciones.',lagrangian,*(eq(q,sp.S.Zero) for q in equations))
    rows, values = [], []
    hessian = sp.hessian(lagrangian,variables)
    for candidate in candidates:
        point = candidate[:len(axes)]
        sub = dict(zip(variables,point))
        if not all(local_regular(q,sub,smooth=True) for q in [f,*constraints]):
            complete = False
            continue
        gradients = jac.subs(sub).applyfunc(clean)
        if gradients.rank() != count:
            complete = False
            continue
        tangent_basis = sp.Matrix.hstack(*gradients.nullspace())
        hess = hessian.subs(dict(zip(variables+multipliers,candidate)))
        val = f.at(sub)
        rows.append((sp.Tuple(*point),sp.Tuple(*candidate[len(axes):]),val,classification((tangent_basis.T*hess*tangent_basis).applyfunc(clean))))
        values.append((val,point))
    for point in singular:
        try:
            val = f.at(dict(zip(variables,point)))
        except EntradaInvalida:
            continue
        rows.append((sp.Tuple(*point),'—',val,'Restricción singular: candidato a comprobar'))
        values.append((val,point))
    res.answer('Candidatos aislados',str(len(rows)))
    if rows:
        res.grid(['Punto','Multiplicadores','Valor de f','Clasificación local'],rows)
        res.check('Comprueba las restricciones', 'Se sustituyen los puntos de la tabla en las ecuaciones de nivel.',*(sp.Tuple(*(clean(g.subs(dict(zip(variables,p)))) for g in gs)) for _,p in values[:12]))
    bounded = False
    if count == 1 and gs[0].is_polynomial(*variables) and sp.Poly(gs[0],*variables).total_degree() == 2:
        h = sp.hessian(gs[0],variables)
        bounded = h.is_positive_definite or h.is_negative_definite
    if values and bounded and complete and ranked_complete and f.value.is_polynomial(*variables) and not restrictions(f) and not restrictions(constraints[0]):
        lo = min(v for v,p in values)
        hi = max(v for v,p in values)
        res.answer('Mínimo absoluto en la restricción',lo)
        res.answer('Máximo absoluto en la restricción',hi)
        res.check('Compara los valores de los candidatos', 'La restricción cuadrática definida genera un conjunto cerrado y acotado. Se comparan candidatos regulares y singulares.')
    else:
        res.notes.append('Para concluir extremos absolutos, hay que justificar el dominio, la existencia y que se han encontrado todos los candidatos.')
    return res
