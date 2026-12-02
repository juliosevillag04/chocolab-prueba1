"""Álgebra vectorial, geometría del espacio y curvas parametrizadas."""
import sympy as sp

from av_diferencial import local_regular
from av_graficas import curve, sheet, trail, vector_plot
from av_nucleo import (
    XYZ, EntradaInvalida, Expression, Result, approx, assert_boundary, clean, domain, eq,
    finish_integral, integral_steps, nonzero, norm, numeric_check, real, real_required,
    t, u, v, vzero, zero,
)


def vector_basico(data):
    axes = data.choice('dim', ('xy', 'xyz'))
    a, b = data.point('A', axes), data.point('B', axes)
    k = real_required(data.q('k'))
    res = Result('Operaciones con vectores')
    a_norm, b_norm = norm(a), norm(b)
    dot = clean(a.dot(b))
    for label, value in [('A + B', a+b), ('A − B', a-b), ('kA', k*a), ('‖A‖', a_norm),
                         ('‖B‖', b_norm), ('A · B', dot)]:
        res.answer(label, value)
    res.step('Opera componente a componente', 'Suma, resta o escala las coordenadas de la misma posición.',
             eq(sp.Symbol('A+B'), a+b), eq(sp.Symbol('A-B'), a-b), eq(sp.Symbol('kA'), k*a))
    terms = [sp.Mul(p, q, evaluate=False) for p, q in zip(a, b)]
    res.step('Calcula el producto punto', 'Multiplica las componentes correspondientes y suma los productos.',
             eq(sp.Add(*terms, evaluate=False), dot))
    res.step('Mide magnitudes', 'La norma es la raíz cuadrada del producto punto del vector consigo mismo.',
             eq(sp.Symbol('‖A‖'), a_norm), eq(sp.Symbol('‖B‖'), b_norm))
    if axes == 'xy' and not vzero(a):
        res.answer('Dirección de A desde +x (radianes)', sp.Mod(sp.atan2(a[1], a[0]), 2*sp.pi))
    if not vzero(a):
        res.answer('Unitario de A', a/a_norm)
        if axes == 'xyz':
            res.answer('Ángulos directores de A (radianes)', (a/a_norm).applyfunc(sp.acos))
        res.check('Vector unitario', 'Al dividir A por su magnitud se obtiene norma uno.', norm(a/a_norm))
    if not vzero(b):
        res.answer('Unitario de B', b/b_norm)
    if not (vzero(a) or vzero(b)):
        angle = sp.acos(clean(dot/(a_norm*b_norm)))
        res.answer('Ángulo entre A y B (grados)', clean(180*angle/sp.pi))
        minors = [a[i]*b[j]-a[j]*b[i] for i in range(len(a)) for j in range(i+1,len(a))]
        res.answer('Relación', 'Ortogonales' if zero(dot) else 'Paralelos' if all(zero(q) for q in minors) else 'Oblicuos')
        res.step('Relaciona el producto punto con el ángulo', 'Divide entre el producto de las normas y aplica arccos.',
                 eq(sp.Symbol('θ'), angle))
    else:
        res.notes.append('El ángulo, la dirección y el vector unitario del vector cero quedan sin definir.')
    vector_plot(res, [('A', a), ('B', b), ('A + B', a+b)])
    return res


def desplazamiento(data):
    axes = data.choice('dim', ('xy', 'xyz'))
    a,b = data.point('A', axes), data.point('B', axes)
    delta = b-a
    res = Result('Vector de posición y desplazamiento')
    res.answer('Vector de posición de A', a)
    res.answer('Vector de posición de B', b)
    res.answer('Desplazamiento AB', delta)
    res.answer('Distancia AB', norm(delta))
    res.step('Resta final menos inicial', 'Cada componente de AB representa el cambio de coordenada.',
             eq(sp.Symbol('AB'), delta), eq(sp.Symbol('d'), norm(delta)))
    res.check('Reconstruye el punto final', 'Al aplicar el desplazamiento a A se recupera B.', eq(sp.Symbol('A+AB'), a+delta))
    vector_plot(res, [('AB', delta)], origin=a)
    return res


def proyeccion(data):
    axes = data.choice('dim', ('xy', 'xyz'))
    a, b = data.point('A', axes), nonzero(data.point('B', axes), 'B')
    b_norm = norm(b)
    dot = clean(a.dot(b))
    scalar = clean(dot/b_norm)
    projected = (dot*b/b_norm**2).applyfunc(clean)
    res = Result('Proyección ortogonal y trabajo')
    res.answer('Componente escalar de A sobre B', scalar)
    res.answer('Proyección vectorial de A sobre B', projected)
    res.answer('Trabajo de A como fuerza y B como desplazamiento', dot)
    res.step('Calcula A · B', 'Para una fuerza constante, este producto da el trabajo. El signo indica el sentido de la componente de la fuerza.', dot)
    res.step('Proyecta sobre la dirección unitaria de B', 'Divide A · B por ‖B‖ para obtener la componente con signo. Multiplícala por el unitario de B para obtener la proyección.', scalar, projected)
    res.check('Componente perpendicular', 'El residuo A − proyᵦ A es ortogonal a B.', eq(sp.Symbol('(A−proy)·B'), clean((a-projected).dot(b))))
    vector_plot(res, [('A', a), ('B', b), ('Proyección', projected)])
    return res


def cruz(data):
    a,b,c = (data.point(q) for q in 'ABC')
    cross = a.cross(b).applyfunc(clean)
    area = norm(cross)
    triple = clean(cross.dot(c))
    res = Result('Producto cruz, áreas y volumen')
    for label, value in [('A × B', cross), ('Área del paralelogramo', area), ('Área del triángulo', area/2),
                         ('Producto mixto con signo', triple), ('Volumen del paralelepípedo', sp.Abs(triple))]:
        res.answer(label, value)
    res.step('Expande el determinante', 'El producto cruz usa el orden A, B y la regla de la mano derecha.',
             sp.Matrix([[sp.Symbol(s) for s in 'ijk'], list(a), list(b)]), cross)
    res.step('Calcula área y volumen', 'La norma del producto cruz da el área de la base. El valor absoluto del producto mixto da el volumen.', area, triple)
    res.check('Ortogonalidad del producto cruz', 'Los dos productos punto deben ser cero.', cross.dot(a), cross.dot(b))
    if not (vzero(a) or vzero(b)) and vzero(cross):
        res.notes.append('A y B son paralelos y la base es degenerada.')
    vector_plot(res, [('A', a), ('B', b), ('A × B', cross)])
    return res


def recta(data):
    p,b = data.point('P'), data.point('B')
    mode = data.choice('mode', ('points','direction'))
    d = nonzero(b-p if mode == 'points' else b, 'La dirección de la recta')
    line = p+t*d
    res = Result('Ecuaciones de la recta')
    res.answer('Forma vectorial', eq(sp.Symbol('r(t)'), line))
    for var, component in zip(XYZ, line):
        res.answer(f'Coordenada {var}(t)', eq(var, component))
    ratios = [(var-a)/di for var,a,di in zip(XYZ,p,d) if not zero(di)]
    fixed = [eq(var,a) for var,a,di in zip(XYZ,p,d) if zero(di)]
    if len(ratios) > 1:
        res.answer('Forma simétrica', sp.Tuple(*(eq(ratios[0], q) for q in ratios[1:])))
    for row in fixed:
        res.answer('Coordenada fija en forma cartesiana', row)
    res.step('Identifica un punto y una dirección', 'Con dos puntos usa B − P. Con un vector director, úsalo directamente.', p, d)
    res.step('Parametriza', 'Suma al punto P un múltiplo t del director. En la forma simétrica solo se divide por componentes distintas de cero.', line)
    res.check('Evalúa dos parámetros', 'En t = 0 se obtiene P. En t = 1 se obtiene B si ingresaste dos puntos, o P más el director.', line.subs(t,0), line.subs(t,1))
    curve(res, tuple(Expression(q) for q in line), t, (sp.Integer(-2),sp.Integer(2)), label='Recta')
    return res


def plano(data):
    p,b = data.point('P'), data.point('B')
    mode = data.choice('mode', ('points','normal'))
    if mode == 'points':
        d1,d2 = b-p,data.point('C')-p
        n = nonzero(d1.cross(d2), 'La normal calculada con los tres puntos')
    else:
        n = nonzero(b, 'La normal del plano')
        d1,d2 = sp.Matrix([list(n)]).nullspace()
    xyz = sp.Matrix(XYZ)
    res = Result('Ecuaciones del plano')
    res.answer('Forma punto-normal', eq(n.dot(xyz-p), sp.S.Zero))
    res.answer('Forma cartesiana', eq(n.dot(xyz), n.dot(p)))
    position = p+u*d1+v*d2
    res.answer('Forma paramétrica', eq(sp.Symbol('r(u,v)'), position))
    res.step('Halla la normal', 'Con tres puntos, haz el producto cruz de las direcciones PB y PC. Si se da la normal, busca dos direcciones independientes ortogonales a ella.', d1,d2,n)
    res.step('Impón ortogonalidad con la normal', 'Todo punto del plano cumple n · (X − P) = 0.', eq(n.dot(xyz-p), sp.S.Zero))
    res.check('Sustituye la parametrización', 'El residuo de la ecuación del plano es cero para todo u y v.', clean(n.dot(position-p)))
    sheet(res, position, (u,v), ((-2,2),(-2,2)), 'Plano parametrizado')
    return res


def posicion(data):
    mode = data.choice('mode', ('lines','planes','mixed'))
    p,q = data.point('P'),data.point('Q')
    a,b = nonzero(data.point('A'), 'La primera dirección o normal'), nonzero(data.point('B'), 'La segunda dirección o normal')
    cross, dot = a.cross(b), clean(a.dot(b))
    delta = q-p
    res = Result('Posición relativa')
    ratio = clean(sp.Abs(dot)/(norm(a)*norm(b)))
    angle = sp.asin(ratio) if mode=='mixed' else sp.acos(ratio)
    res.answer('Ángulo menor entre los objetos (grados)',clean(180*angle/sp.pi))
    res.step('Compara las direcciones o normales', 'El producto punto detecta ortogonalidad y el producto cruz detecta paralelismo.', dot, cross)
    if mode == 'mixed':
        offset = clean(b.dot(p-q))
        res.step('Sustituye la recta en el plano', 'P es un punto de la recta, A su director, Q un punto del plano y B su normal.',
                 eq(offset+t*dot, sp.S.Zero))
        if zero(dot):
            res.answer('Relación', 'Recta contenida en el plano' if zero(offset) else 'Recta paralela y exterior al plano')
            res.check('Ecuación de incidencia', 'El residuo del plano es constante a lo largo de la recta.', offset)
        else:
            hit = p-offset*a/dot
            res.answer('Relación', 'Recta perpendicular al plano' if vzero(cross) else 'Recta secante al plano')
            res.answer('Intersección', hit)
            res.check('Incidencia', 'Al sustituir el punto obtenido en el plano, el residuo es cero.', clean(b.dot(hit-q)))
    elif mode == 'lines':
        if vzero(cross):
            residual = delta.cross(a)
            res.answer('Relación', 'Rectas coincidentes' if vzero(residual) else 'Rectas paralelas distintas')
            res.check('Comprueba la alineación de P y Q', 'Si (Q − P) × A se anula, los puntos pertenecen a la misma recta.', residual)
        else:
            triple = clean(delta.dot(cross))
            res.step('Comprueba coplanaridad', 'El producto mixto de Q − P con los dos directores es cero para rectas coplanares.', triple)
            if zero(triple):
                tt = clean(delta.cross(b).dot(cross)/cross.dot(cross))
                ss = clean(delta.cross(a).dot(cross)/cross.dot(cross))
                res.answer('Relación', 'Rectas perpendiculares' if zero(dot) else 'Rectas secantes oblicuas')
                res.answer('Intersección', p+tt*a)
                res.check('Evalúa ambas rectas', 'Los dos parámetros obtenidos deben dar el mismo punto.', p+tt*a, q+ss*b)
            else:
                res.answer('Relación', 'Rectas alabeadas con direcciones ortogonales' if zero(dot) else 'Rectas alabeadas')
                res.check('Mide la separación', 'La distancia es la proyección de Q − P sobre el unitario del producto cruz.', clean(sp.Abs(triple)/norm(cross)))
    elif vzero(cross):
        offset = clean(a.dot(delta))
        res.answer('Relación', 'Planos coincidentes' if zero(offset) else 'Planos paralelos distintos')
        res.check('Sustituye Q en el primer plano', 'Se obtiene cero si ambos planos coinciden.', offset)
    else:
        point = a.dot(p)*b.cross(cross)/cross.dot(cross) + b.dot(q)*cross.cross(a)/cross.dot(cross)
        res.answer('Relación', 'Planos perpendiculares' if zero(dot) else 'Planos secantes oblicuos')
        res.answer('Recta de intersección', point+t*cross)
        res.check('Sustituye en los dos planos', 'Los dos residuos se anulan a lo largo de toda la recta.', clean(a.dot(point+t*cross-p)), clean(b.dot(point+t*cross-q)))
    return res


def vector_function(data):
    axes = data.choice('dim', ('xy', 'xyz'))
    return data.vector('R', axes, (t,)), axes


def vector_operaciones(data):
    rr, axes = vector_function(data)
    ss = data.vector('S', axes, (t,))
    k = data.expression('k', (t,))
    a,b = (sp.Matrix([q.value for q in expressions]) for expressions in (rr,ss))
    res = Result('Operaciones entre funciones vectoriales')
    for label, value in [('R + S', a+b), ('R − S', a-b), ('kR', k.value*a), ('R · S', a.dot(b))]:
        res.answer(label, value.applyfunc(clean) if isinstance(value,sp.MatrixBase) else clean(value))
    if axes == 'xyz':
        res.answer('R × S', a.cross(b).applyfunc(clean))
    res.step('Opera con t fijo', 'Para cada valor de t se aplican las mismas reglas que a vectores de coordenadas numéricas.', a,b,a+b)
    res.check('Intersección de dominios', 'Las operaciones entre R y S se estudian donde ambas están definidas. Para kR también se requiere que k esté definida.')
    try:
        res.answer('Dominio común de R y S', sp.Intersection(*(domain(q,t) for q in rr+ss)))
        res.answer('Dominio común de k y R', sp.Intersection(*(domain(q,t) for q in rr+(k,))))
    except NotImplementedError:
        res.notes.append('Queda por determinar la intersección exacta de los dominios de las componentes.')
    return res


def vector_limite(data):
    rr, axes = vector_function(data)
    at = data.q('at')
    res = Result('Dominio, límites y continuidad de R(t)')
    rows, domains = [], []
    left, right = [], []
    for label,q in zip(axes,rr):
        try:
            current = domain(q,t)
        except NotImplementedError:
            current = None
        domains.append(current)
        row = [label, current if current is not None else 'Pendiente']
        for direction, target in (('-',left),('+',right)):
            if current is not None:
                interval = sp.Interval.open(-sp.oo,at) if direction == '-' else sp.Interval.open(at,sp.oo)
                if not current.intersect(interval).closure.contains(at) == sp.S.true:
                    target.append(None)
                    row.append('Sin dominio adyacente')
                    continue
            try:
                value = sp.limit(q.value,t,at,dir=direction)
            except (NotImplementedError, ValueError, TypeError):
                value = None
            target.append(value)
            row.append(value if value is not None else 'Indeterminado')
        rows.append(tuple(row))
    if all(q is not None for q in domains):
        common_domain = sp.Intersection(*domains)
        res.answer('Dominio de R', common_domain)
        if common_domain.intersect(sp.Interval.open(-sp.oo,at)).closure.contains(at) is not sp.S.true:
            left = [None]*len(rr)
        if common_domain.intersect(sp.Interval.open(at,sp.oo)).closure.contains(at) is not sp.S.true:
            right = [None]*len(rr)
    res.grid(['Componente', 'Dominio de continuidad', 'Por la izquierda', 'Por la derecha'], rows)
    res.step('Analiza cada componente', 'El dominio común es la intersección de los dominios. El límite vectorial se obtiene reuniendo límites escalares finitos y compatibles.')
    for label, side in [('Límite izquierdo',left),('Límite derecho',right)]:
        if all(q is not None and real(q) for q in side):
            res.answer(label,sp.Tuple(*side))
    if all(q is not None and real(q) for q in left+right) and vzero(sp.Matrix(left)-sp.Matrix(right)):
        res.answer('Límite bilateral',sp.Tuple(*left))
    common = [a if a is not None else b for a,b in zip(left,right)]
    available = all(q is not None and real(q) for q in common)
    match = all(a is None or b is None or zero(a-b) for a,b in zip(left,right))
    try:
        values = [q.at({t:at}) for q in rr]
        res.check('Evalúa R en el punto', 'Para continuidad, R(t₀) debe coincidir con los límites desde los lados donde hay dominio.', sp.Tuple(*values))
        if available and match and vzero(sp.Matrix(values)-sp.Matrix(common)):
            res.answer('Continuidad en t₀', 'Continua respecto a su dominio')
        elif all(q is not None for q in left+right):
            res.answer('Continuidad en t₀', 'Discontinua o sin límite finito')
    except EntradaInvalida:
        res.check('Evalúa R en el punto', 'Al menos una de las componentes queda fuera del dominio en t₀.')
        res.answer('Continuidad en t₀', 'R(t₀) no está definida')
    if not any(a['label'].startswith('Límite') for a in res.answers):
        res.answer('Límite vectorial', 'No se obtuvo un límite finito para la trayectoria en el dominio común')
    curve(res,rr,t,(at-2,at+2),False)
    return res


def vector_derivada(data):
    rr, _ = vector_function(data)
    order = data.q('order')
    if order not in range(1,7):
        raise EntradaInvalida('El orden de derivación debe ser un entero de 1 a 6.')
    a = sp.Matrix([q.value for q in rr])
    order = int(order)
    res = Result('Derivadas, velocidad y aceleración')
    had_jumps = False

    def classical(n):
        nonlocal had_jumps
        original = a.diff(t,n)
        had_jumps |= original.has(sp.DiracDelta)
        return original.replace(lambda q:q.func==sp.DiracDelta,lambda q:sp.S.Zero).applyfunc(clean)

    velocity, acceleration = classical(1), classical(2)
    res.answer('Velocidad R′(t)', velocity)
    res.answer('Aceleración R″(t)', acceleration)
    res.answer('Rapidez ‖R′(t)‖', norm(velocity))
    res.step('Deriva componente a componente', 'Conserva el orden de las coordenadas y aplica las reglas de derivación a cada una.', velocity,acceleration)
    derivative = classical(order) if order>2 else (velocity,acceleration)[order-1]
    if had_jumps or a.has(sp.Abs,sp.sign):
        res.notes.append('Las fórmulas simbólicas clásicas se muestran en los tramos suaves. En esquinas o saltos usa el análisis puntual.')
    if order > 2:
        res.answer(f'Derivada de orden {order}', derivative)
        res.step('Deriva repetidamente', 'Cada derivada se obtiene derivando la anterior una vez respecto de t.', derivative)
    at = data.optional('at')
    if at is not None:
        point = [q.at({t:at}) for q in rr]
        if all(local_regular(q,{t:at},smooth=True) for q in rr):
            val = derivative.subs(t,at)
            if all(real(q) for q in val):
                res.answer('Derivada solicitada en t₀', val)
                res.check('Sustituye en las derivadas', 'Las componentes son regulares en el punto indicado.', sp.Tuple(*point),val)
        elif order == 1:
            try:
                left,right = derivative_sides(rr,at,point)
            except (NotImplementedError,ValueError,TypeError):
                left = right = None
            if left is not None and right is not None:
                if not any(q.has(sp.Limit) for q in (*left,*right)) and any(not zero(a-b) for a,b in zip(left,right)):
                    res.answer('Derivada solicitada en t₀','No existe una derivada bilateral finita')
                elif all(real(q) for q in (*left,*right)) and vzero(left-right):
                    res.answer('Derivada solicitada en t₀', left)
                res.check('Usa el cociente incremental', 'Compara los límites izquierdo y derecho para cada componente.',left,right)
            else:
                res.notes.append('El punto puede estar en un extremo de dominio. Hay que estudiar las derivadas laterales por separado.')
        else:
            res.notes.append('La derivada puntual de orden superior requiere estudiar los límites de las derivadas en este punto.')
    lo,hi = data.optional('ta'),data.optional('tb')
    if lo is None and hi is None:
        center = at if at is not None else sp.S.Zero
        lo,hi = center-2,center+2
    if lo is None or hi is None or not bool(lo<hi):
        raise EntradaInvalida('Completa los dos límites de la gráfica y escribe el menor primero, o deja ambos vacíos.')
    curve(res,rr,t,(lo,hi))
    return res


def derivative_sides(expressions, at, values):
    common = sp.Intersection(*(domain(q,t) for q in expressions))
    sides = []
    for direction,interval in (('-',sp.Interval.open(-sp.oo,at)),('+',sp.Interval.open(at,sp.oo))):
        if common.intersect(interval).closure.contains(at) is not sp.S.true:
            sides.append(None)
            continue
        sides.append(sp.Matrix([sp.limit((q.value-value)/(t-at),t,at,dir=direction)
                                for q,value in zip(expressions,values)]))
    return sides

def vector_integral(data):
    rr, axes = vector_function(data)
    mode = data.choice('mode', ('defined','primitive'))
    res = Result('Integración de funciones vectoriales')
    if mode == 'defined':
        bounds = data.bounds('t', ordered=False)
        assert_boundary(rr,{},t,bounds,allow_open_end=True)
        out = [integral_steps(res,q.value,[(t,*bounds)]) for q in rr]
        finish_integral(res,'Integral vectorial',sp.Tuple(*out))
        res.grid(['Componente','Integrando','Integral'],[(a,q.value,value) for a,q,value in zip(axes,rr,out)])
        res.check('Invierte los límites', 'Cada componente cambia de signo al intercambiar los extremos.',
                  sp.Tuple(*(sp.Integral(q.value,(t,bounds[1],bounds[0])).doit() for q in rr)),sp.Tuple(*(-a for a in out)))
        curve(res,rr,t,bounds,False)
    else:
        out = [sp.integrate(q.value,t) for q in rr]
        constants = sp.symbols('C_1:'+str(len(rr)+1))
        res.answer('Familia de primitivas', sp.Tuple(*(a+c for a,c in zip(out,constants))))
        res.step('Integra cada coordenada', 'Introduce una constante de integración independiente por componente.', sp.Tuple(*out))
        res.check('Deriva la primitiva', 'La derivada componente a componente debe devolver R(t). El residuo esperado es cero.',
                  sp.Tuple(*(clean(sp.diff(a,t)-q.value) for a,q in zip(out,rr))))
    return res


def arco(data):
    rr, _ = vector_function(data)
    a,b = data.bounds('t')
    point = data.q('at')
    if not bool(a <= point <= b):
        raise EntradaInvalida('El parámetro t₀ debe estar en el intervalo de la curva.')
    assert_boundary(rr,{},t,(a,b), allow_open_end=True)
    pos = sp.Matrix([q.value for q in rr])
    speed_vec = pos.diff(t)
    speed = norm(speed_vec)
    res = Result('Longitud de arco, tangente, normal y curvatura')
    res.step('Deriva la posición', 'Calcula la velocidad y su norma, que es la rapidez que se integra para medir el arco.', speed_vec, speed)
    length = integral_steps(res,speed,[(t,a,b)])
    finish_integral(res,'Longitud de arco',length)
    numeric_check(res,speed,[(t,a,b)],length)
    curve(res,rr,t,(a,b),False)
    at_pos = sp.Matrix([q.at({t:point}) for q in rr])
    speed_at = clean(speed.subs(t,point))
    regular = all(local_regular(q,{t:point},smooth=True) for q in rr)
    if regular and real(speed_at) and not zero(speed_at):
        tangent = (speed_vec/speed).applyfunc(clean)
        tangent_at = tangent.subs(t,point).applyfunc(clean)
        derivative = tangent.diff(t).subs(t,point).applyfunc(clean)
        curvature = clean(norm(derivative)/speed_at)
        res.answer('Tangente unitaria en t₀', tangent_at)
        res.step('Normaliza la velocidad', 'La tangente es R′/‖R′‖. La curvatura es ‖T′‖/‖R′‖.', tangent, curvature)
        if real(curvature):
            res.answer('Curvatura en t₀',curvature)
        if not vzero(derivative) and all(real(q) for q in derivative):
            normal = (derivative/norm(derivative)).applyfunc(clean)
            res.answer('Normal principal en t₀',normal)
            res.check('Ortonormalidad', 'La tangente y la normal tienen norma uno y su producto punto es cero.',
                      norm(tangent_at),norm(normal),clean(tangent_at.dot(normal)))
        else:
            normal = None
            res.notes.append('La normal principal requiere que T′ exista y tenga magnitud distinta de cero.')
        if res.plot and all(real(q) for q in tangent_at):
            vectors = [('Tangente',tangent_at)] + ([('Normal',normal)] if normal is not None else [])
            for label,q in vectors:
                res.plot['traces'].append(trail(label,[[approx(s),approx(e)] for s,e in zip(at_pos,at_pos+q)],True))
    else:
        res.notes.append('Para calcular la tangente y normal en t₀, comprueba que la curva sea diferenciable y que su velocidad sea finita y distinta de cero.')
    return res
