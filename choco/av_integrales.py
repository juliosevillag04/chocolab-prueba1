"""Integrales múltiples y teoremas de campos vectoriales."""
import numpy as np
import sympy as sp

from av_diferencial import restrictions
from av_graficas import curve, field_plane, outline, sheet
from av_nucleo import (
    XYZ, EntradaInvalida, Expression, Result, assert_boundary, clean, eq,
    finish_integral, integral_steps, map_bounds, norm, numeric_check, numeric_grid,
    real, phi, rho, r, t, theta, u, v, x, y, z, zero,
)


UNIT = (sp.S.Zero, sp.S.One)


def substitute(expression, variables, values):
    return expression.subs(dict(zip(variables,values)),simultaneous=True)


def interval_sign(expr, params):
    """Acota polinomios sobre [0,1]^n con coeficientes de Bernstein."""
    expr = clean(expr)
    if expr.is_nonnegative is True:
        return True
    if expr.is_negative is True:
        return False
    if expr.is_number:
        return None
    try:
        poly = sp.Poly(expr,*params)
    except sp.PolynomialError:
        return None
    degrees = poly.degree_list()
    if any(d > 12 for d in degrees):
        return None
    from itertools import product
    from math import comb
    coefficients = []
    for powers in product(*(range(int(n)+1) for n in degrees)):
        terms = (c*sp.prod(sp.Rational(comb(k,i),comb(int(n),i)) for i,k,n in zip(m,powers,degrees))
                 for m,c in poly.terms() if all(i<=k for i,k in zip(m,powers)))
        coefficients.append(sum(terms,sp.S.Zero))
    if all(c.is_nonnegative is True for c in coefficients):
        return True
    if any(poly.eval(dict(zip(params,corner))).is_negative is True for corner in product((0,1),repeat=len(params))):
        return False
    return None


def valid_region(res, limits, radial=None):
    params,mapping,_ = map_bounds(limits)
    unresolved = False
    for var,lo,hi in limits:
        checks = [(hi-lo,'Los límites de la región se cruzan o están invertidos.')]
        if var == theta:
            checks.append((2*sp.pi-(hi-lo),'El intervalo de θ debe abarcar como máximo una vuelta completa.'))
        if var == radial:
            checks.append((lo,'El radio inferior debe ser mayor o igual que cero.'))
        if zero(hi-lo):
            raise EntradaInvalida('Los límites deben definir una región con interior.')
        for check,message in checks:
            q = check.subs(mapping,simultaneous=True)
            status = interval_sign(q,params)
            if status is None:
                grid = np.meshgrid(*[np.linspace(0,1,15)]*len(params),indexing='ij')
                sample = numeric_grid(q,params,grid)
                if not np.isfinite(sample).all() or np.min(sample) < -1e-10:
                    status = False
            if status is False:
                raise EntradaInvalida(message)
            unresolved |= status is None
    if unresolved:
        res.notes.append('Se detectó un dominio con límites variables. Comprueba analíticamente el orden de las cotas en toda la región.')
    return params,mapping


def check_region(res, expressions, mapping, params, strict=False):
    """Identifica dominio inválido y conserva hipótesis cuando no hay certificado."""
    for expression in expressions:
        transformed = expression.along(mapping)
        if strict and expression.value.has(sp.Abs):
            note = 'Antes de aplicar el teorema, comprueba que el campo es de clase C¹ en un entorno de toda la región.'
            if note not in res.notes:
                res.notes.append(note)
        for condition in restrictions(transformed):
            if condition is sp.S.false:
                raise EntradaInvalida('El integrando o la parametrización queda fuera de su dominio en la región.')
            if not isinstance(condition,str) and condition.is_Relational:
                diff = condition.lhs-condition.rhs
                op = condition.rel_op
                if op in ('<','<='):
                    diff,op = -diff,'>' if op=='<' else '>='
                if op == '>=' and interval_sign(diff,params) is True:
                    continue
                if op == '>' and interval_sign(diff-sp.Rational(1,10**12),params) is True:
                    continue
                if op == '!=' and any(interval_sign(p-sp.Rational(1,10**12),params) is True for p in (diff,-diff)):
                    continue
                variables = diff.free_symbols
                if op=='!=' and len(variables)==1:
                    variable = next(iter(variables))
                    if diff.is_polynomial(variable):
                        interior = sp.Interval(*UNIT) if strict else sp.Interval.open(*UNIT)
                        roots = sp.solveset(diff,variable,domain=interior)
                        if isinstance(roots,sp.FiniteSet):
                            raise EntradaInvalida('Se encontró un cero del denominador en el dominio de integración.')
                        if roots is sp.S.EmptySet and strict:
                            continue
                # Una frontera singular puede pertenecer a una integral impropia.
                # Se buscan problemas de dominio en el interior sin confundirlo con la frontera.
                coords = np.linspace(0,1,13) if strict else np.linspace(.01,.99,13)
                grid = np.meshgrid(*[coords]*len(params),indexing='ij')
                sample = numeric_grid(diff,params,grid)
                if not np.isfinite(sample).all():
                    raise EntradaInvalida('Se detectó una singularidad o un punto fuera del dominio.')
                if op=='>=' and np.min(sample)<-1e-10 or op in ('>','!=') and np.any(sample<=0 if op=='>' else sample==0):
                    raise EntradaInvalida('Se detectó una singularidad o un punto fuera del dominio.')
                if op == '!=' and np.min(sample)<0<np.max(sample):
                    raise EntradaInvalida('El denominador cambia de signo dentro de la región. Divide el dominio y analiza la singularidad.')
            note = ('Antes de aplicar el teorema, comprueba que el campo es de clase C¹ en un entorno de toda la región.'
                    if strict else 'El dominio y la convergencia del integrando deben comprobarse analíticamente en toda la región.')
            if note not in res.notes:
                res.notes.append(note)


def region_edges(inner, outer, bounds, position=None, direction=1):
    """Borde positivo del dominio (primera coordenada interior, segunda exterior)."""
    lo,hi,a,b = bounds
    unit = (t,*UNIT)
    p = [(lo.subs(outer,a)+t*(hi-lo).subs(outer,a),a),
         (hi.subs(outer,a+t*(b-a)),a+t*(b-a)),
         (hi.subs(outer,b)-t*(hi-lo).subs(outer,b),b),
         (lo.subs(outer,b-t*(b-a)),b-t*(b-a))]
    position = position if position is not None else (inner,outer)
    segments = [(tuple(substitute(q,(inner,outer),values) for q in position),unit[1:]) for values in p]
    if direction < 0:
        segments = [(tuple(q.subs(t,1-t) for q in path),bounds) for path,bounds in reversed(segments)]
    return segments


def setup_limits(data, system):
    orders = {
        'xy': (y,x), 'yx': (x,y), 'polar': (r,theta),
        'xyz': (z,y,x), 'xzy': (y,z,x), 'yxz': (z,x,y), 'yzx': (x,z,y),
        'zxy': (y,x,z), 'zyx': (x,y,z), 'cyl': (z,r,theta),
    }
    variables = orders[system]
    limits = [(var,*data.bounds(key,variables[i+1:]))
              for i,(var,key) in enumerate(zip(variables,'IJK'))]
    return limits


def multiple(data):
    system = data.choice('system',('xy','yx','polar','xyz','xzy','yxz','yzx','zxy','zyx','cyl'))
    quantity = data.choice('quantity',('integral','area','volume','height'))
    polar, cyl = system=='polar',system=='cyl'
    dim = 2 if system in ('xy','yx','polar') else 3
    if quantity in ('area','height') and dim!=2 or quantity=='volume' and dim!=3:
        raise EntradaInvalida('Selecciona el número de variables adecuado para el área o volumen.')
    limits = setup_limits(data,system)
    res = Result('Integración doble' if dim==2 else 'Integración triple')
    params,mapping = valid_region(res,limits,r if polar or cyl else None)
    variables = XYZ[:dim]
    coords = ((r*sp.cos(theta),r*sp.sin(theta),z)[:dim] if polar or cyl else variables)
    jacobian = r if polar or cyl else sp.S.One
    if quantity == 'height':
        upper,lower = (data.expression(key,variables) for key in ('f','g'))
        f = Expression(upper.value-lower.value,upper.guards+lower.guards)
        res.step('Resta superficie inferior de la superior', 'La altura debe ser no negativa en toda la base para representar volumen.',f.value)
    elif quantity == 'integral':
        f = data.expression('f',variables)
    else:
        f = Expression(sp.S.One)
    physical = dict(zip(variables,coords))
    physical_mapped = {var:q.subs(mapping,simultaneous=True) for var,q in physical.items()}
    check_region(res,[f],physical_mapped,params)
    transformed = f.along(physical)
    if quantity == 'height':
        height = transformed.value.subs(mapping,simultaneous=True)
        status = interval_sign(height,params)
        if status is None:
            grid = np.meshgrid(*[np.linspace(0,1,15)]*len(params),indexing='ij')
            sample = numeric_grid(height,params,grid)
            status = False if np.any(sample < -1e-10) else None
        if status is False:
            raise EntradaInvalida('Las superficies superior e inferior se cruzan o están intercambiadas. Divide la base en regiones.')
        if status is None:
            res.notes.append('Confirma que la altura es no negativa en toda la base para interpretar el resultado como volumen.')
    integrand = clean(transformed.value*jacobian)
    if polar or cyl:
        res.step('Cambia de coordenadas', 'Sustituye x = r cos θ, y = r sen θ y multiplica por el jacobiano r.',
                 sp.Tuple(*coords),jacobian,integrand)
    else:
        res.step('Identifica el orden de integración', 'Lee los límites desde la variable interior a la exterior.',sp.Integral(integrand,*limits))
    value = integral_steps(res,integrand,limits)
    finish_integral(res,{'area':'Área','volume':'Volumen','height':'Volumen entre superficies','integral':'Valor de la integral'}[quantity],value)
    numeric_check(res,integrand,limits,value)
    if not res.notes and all(not (a.free_symbols or b.free_symbols) for _,a,b in limits):
        alternative = sp.Integral(integrand,*reversed(limits)).doit()
        compare(res,'Cambia el orden de integración', 'En un dominio de intervalos independientes y con un integrando continuo, el teorema de Fubini permite invertir el orden.',value,alternative)
    if dim==2:
        (inner,lo,hi),(outer,a,b) = limits
        outline(res,region_edges(inner,outer,(lo,hi,a,b),coords),t)
    else:
        show_volume(res,limits,params,physical_mapped)
    return res


def show_volume(res,limits,params,physical):
    traces = []
    for i,param in enumerate(params):
        remaining = tuple(q for q in params if q!=param)
        for edge,label in zip(UNIT,('inferior','superior')):
            side = tuple(q.subs(param,edge) for q in physical.values())
            sheet(res,side,remaining,(UNIT,UNIT),f'Cara {limits[i][0]} {label}')
            if res.plot and res.plot['traces'][-1]['name']==f'Cara {limits[i][0]} {label}':
                traces.append(res.plot['traces'][-1])
    if traces:
        res.plot = {'title':'Frontera del sólido','traces':traces}


def field(data, axes):
    variables = XYZ[:len(axes)]
    expressions = data.vector('F',axes,variables)
    return expressions, sp.Matrix([q.value for q in expressions]), variables


def calculus_field(f, variables):
    jac = f.jacobian(variables)
    if len(variables)==2:
        curl = clean(jac[1,0]-jac[0,1])
    else:
        curl = sp.Matrix((jac[2,1]-jac[1,2],jac[0,2]-jac[2,0],jac[1,0]-jac[0,1])).applyfunc(clean)
    return clean(jac.trace()),curl,jac


def potential(f, variables):
    phi = sp.S.Zero
    partials = []
    for var,component in zip(variables,f):
        missing = clean(component-phi.diff(var))
        correction = sp.integrate(missing,var)
        phi += correction
        partials.append((var,missing,correction))
    residual = sp.Matrix([clean(phi.diff(var)-component) for var,component in zip(variables,f)])
    if phi.has(sp.Integral) or any(not zero(q) for q in residual):
        return None,partials
    return clean(phi),partials


def vector_field(data):
    axes = data.choice('dim',('xy','xyz'))
    expressions,f,variables = field(data,axes)
    div,curl,jac = calculus_field(f,variables)
    res = Result('Campo vectorial, divergencia, rotacional y potencial')
    res.answer('Divergencia ∇ · F',div)
    res.answer('Rotacional ∇ × F' if axes=='xyz' else 'Rotacional escalar (componente z)',curl)
    res.step('Calcula las parciales del campo', 'En el jacobiano cada fila representa una componente y cada columna una variable.',jac)
    res.step('Combina las parciales', 'La divergencia suma la diagonal. El rotacional usa diferencias de parciales cruzadas.',div,curl)
    at = data.choice('evaluation',('symbolic','point'))
    if at=='point':
        point = data.point('A',axes)
        mapping = dict(zip(variables,point))
        from av_diferencial import smooth_at
        for expression in expressions:
            smooth_at(expression,mapping)
        res.answer('Campo en A',sp.Tuple(*(q.at(mapping) for q in expressions)))
        res.answer('Divergencia en A',clean(div.subs(mapping)))
        res.answer('Rotacional en A',curl.subs(mapping) if isinstance(curl,sp.MatrixBase) else clean(curl.subs(mapping)))
    curl_components = tuple(curl) if isinstance(curl,sp.MatrixBase) else (curl,)
    if any(q.is_zero is False or not zero(q) and q.is_polynomial(*variables) for q in curl_components):
        res.answer('Conservatividad','El rotacional no se anula idénticamente. El campo no es conservativo donde el rotacional es distinto de cero.')
        res.check('Prueba de parciales cruzadas', 'Un gradiente de clase C¹ debe tener rotacional nulo.',curl)
    elif all(zero(q) for q in curl_components):
        conditions = [q for expr in expressions for q in restrictions(expr)]
        smooth = all(not q.value.has(sp.Abs) and not restrictions(q) for q in expressions)
        if axes=='xy':
            # Para un dominio con un agujero, probar circulación en un círculo
            # cuando el campo es regular sobre él (ejemplo clásico del curso).
            if conditions:
                _check_circle(res,expressions,f,variables)
        if not any(item['label']=='Conservatividad' for item in res.answers):
            phi,parts = potential(f,variables)
            if phi is not None:
                safe_phi = not restrictions(Expression(phi))
                res.answer('Potencial' if smooth and safe_phi else 'Potencial donde la fórmula es válida',phi)
                res.answer('Conservatividad','Campo conservativo en ℝ^'+str(len(axes)) if smooth and safe_phi else
                           'El gradiente del potencial coincide con F donde ambas fórmulas son diferenciables. Revisa el dominio completo.')
                for var,missing,correction in parts:
                    res.step(f'Integra respecto a {var}', 'Integra la componente que falta tras restar la contribución del potencial acumulado.',missing,correction)
                res.check('Deriva el potencial', 'El residuo ∇φ − F se anula donde el potencial es diferenciable.',
                          sp.Tuple(*(clean(phi.diff(var)-q) for var,q in zip(variables,f))))
            else:
                res.answer('Conservatividad','Rotacional nulo. La conclusión global requiere comprobar el dominio o hallar un potencial.')
                res.check('Hipótesis del criterio', 'Un dominio abierto y simplemente conexo permite deducir conservatividad a partir de un campo C¹ con rotacional nulo.')
    else:
        res.answer('Conservatividad','El cálculo simbólico no pudo determinar si todas las componentes del rotacional son cero.')
    if axes=='xy':
        field_plane(res,f,variables,guards=tuple(q for expr in expressions for q in expr.guards))
    return res


def _check_circle(res,expressions,f,variables):
    path = (sp.cos(t),sp.sin(t))
    mapping = dict(zip(variables,path))
    try:
        assert_boundary(expressions,mapping,t,(sp.S.Zero,2*sp.pi))
    except EntradaInvalida:
        return
    integrand = clean(substitute_vector(f,variables,path).dot(sp.Matrix(path).diff(t)))
    # La prueba solo se efectúa cuando cada restricción se certifica sobre el círculo.
    conditions = [c for q in expressions for c in restrictions(q.along(mapping))]
    if any(isinstance(c,str) or clean(c) is not sp.S.true for c in conditions):
        return
    value=sp.integrate(integrand,(t,0,2*sp.pi))
    if real(value) and value.is_zero is False:
        res.answer('Conservatividad','El campo no es conservativo sobre un dominio que contiene el círculo unitario.')
        res.check('Prueba con un camino cerrado', 'La circulación sobre el círculo unitario es distinta de cero.',value)


def substitute_vector(f,variables,path):
    return f.subs(dict(zip(variables,path)),simultaneous=True).applyfunc(clean)


def line_integral(data):
    axes = data.choice('dim',('xy','xyz'))
    variables=XYZ[:len(axes)]
    mode = data.choice('mode',('scalar','work'))
    if data.choice('path',('parametric','polygon'))=='polygon':
        return line_polygon(data,axes,variables,mode)
    rr = data.vector('R',axes,(t,))
    path = sp.Matrix([q.value for q in rr])
    bounds = data.bounds('t',ordered=False)
    assert_boundary(rr,{},t,bounds,allow_open_end=True)
    derivative = path.diff(t)
    res = Result('Integral de línea escalar' if mode=='scalar' else 'Integral de línea y trabajo')
    mapping = dict(zip(variables,path))
    if mode=='scalar':
        expr = data.expression('f',variables)
        assert_boundary([expr],mapping,t,bounds,allow_open_end=True)
        on_path = expr.along(mapping).value
        integrand = clean(on_path*norm(derivative))
        if bounds[0]>bounds[1]:
            bounds = bounds[::-1]
        res.step('Sustituye la curva en la función escalar', 'Multiplica f(R(t)) por ‖R′(t)‖. La integral con ds es independiente de la orientación.',
                 path,derivative,on_path,integrand)
    else:
        expressions,f,_ = field(data,axes)
        assert_boundary(expressions,mapping,t,bounds,allow_open_end=True)
        on_path = substitute_vector(f,variables,path)
        integrand = clean(on_path.dot(derivative))
        res.step('Proyecta el campo sobre el recorrido', 'Calcula F(R(t)) · R′(t). Invertir el sentido de la curva cambia el signo del trabajo.',
                 path,derivative,on_path,integrand)
    if bounds[0]==bounds[1]:
        value=sp.S.Zero
        res.step('Intervalo degenerado','La trayectoria tiene parámetro fijo y la integral vale cero.')
    else:
        value=integral_steps(res,integrand,[(t,*bounds)])
        numeric_check(res,integrand,[(t,*bounds)],value)
    finish_integral(res,'Integral con ds' if mode=='scalar' else 'Trabajo o circulación',value)
    if mode=='work' and all(q.value.is_polynomial(*variables) and not restrictions(q) for q in expressions):
        _,curl,_ = calculus_field(f,variables)
        if (all(zero(q) for q in curl) if axes=='xyz' else zero(curl)):
            phi,_ = potential(f,variables)
            if phi is not None:
                on_curve = phi.subs(mapping,simultaneous=True)
                if all(real(on_curve.subs(t,b)) for b in bounds):
                    res.check('Teorema fundamental de integrales de línea', 'El campo es un gradiente. Resta el potencial inicial del final.',phi,
                              clean(on_curve.subs(t,bounds[1])-on_curve.subs(t,bounds[0])))
    curve(res,rr,t,bounds,not bool(res.table))
    return res



def line_polygon(data,axes,variables,mode):
    count = int(data.choice('count',('2','3','4','5')))
    closed = data.choice('closed',('open','closed'))=='closed'
    points = [data.point(f'V{i}',axes) for i in range(1,count+1)]
    if closed:
        points.append(points[0])
    scalar = mode=='scalar'
    if scalar:
        expressions = [data.expression('f',variables)]
    else:
        expressions,f,_ = field(data,axes)
    res = Result('Integral de línea por segmentos')
    res.step('Divide la trayectoria en segmentos',
             'Para cada par de vértices consecutivos usa R(t) = A + t(B − A), con 0 ≤ t ≤ 1. Suma las integrales de los tramos.')
    segments,rows = [], []
    for i,(a,b) in enumerate(zip(points,points[1:]),1):
        d = b-a
        if all(zero(q) for q in d):
            continue
        path = a+t*d
        mapping = dict(zip(variables,path))
        assert_boundary(expressions,mapping,t,UNIT)
        kernel = (expressions[0].along(mapping).value*norm(d) if scalar else
                  substitute_vector(f,variables,path).dot(d))
        kernel = clean(kernel)
        value = sp.integrate(kernel,(t,*UNIT))
        finish = sp.Integral(kernel,(t,*UNIT))
        res.step(f'Tramo {i}', 'Sustituye la recta en el integrando y usa la rapidez para ds o el director para el trabajo.',
                 path,eq(finish,value))
        segments.append((tuple(path),UNIT))
        rows.append((str(i),a,b,kernel,value))
    if not segments:
        raise EntradaInvalida('Se necesitan al menos dos puntos distintos para formar un recorrido.')
    total = clean(sum(q[-1] for q in rows))
    finish_integral(res,'Integral escalar' if scalar else 'Trabajo o circulación',total)
    res.grid(['Tramo','Punto inicial','Punto final','Integrando','Aporte'],rows)
    res.check('Revisa el sentido del recorrido',
              'La integral escalar se conserva al invertir todos los segmentos.' if scalar else
              'Invertir todos los segmentos produce el trabajo con signo contrario.',
              total if scalar else -total)
    if not scalar and all(q.value.is_polynomial(*variables) and not restrictions(q) for q in expressions):
        phi,_ = potential(f,variables)
        if phi is not None:
            res.check('Teorema fundamental de integrales de línea','La diferencia del potencial depende solo de los extremos.',
                      clean(substitute(phi,variables,points[-1])-substitute(phi,variables,points[0])))
    outline(res,segments,t,'Recorrido por segmentos')
    return res


def gravity(data):
    attraction = data.q('k')
    if not real(attraction) or attraction.is_positive is not True:
        raise EntradaInvalida('La constante K de atracción debe ser positiva y finita.')
    a,b = data.point('A'),data.point('B')
    radii = norm(a),norm(b)
    if any(zero(d) for d in radii):
        raise EntradaInvalida('La fuerza gravitatoria no está definida en el centro (0, 0, 0).')
    radial = norm(sp.Matrix(XYZ))
    potential_value = attraction/radial
    force = sp.Matrix([-attraction*q/radial**3 for q in XYZ])
    point_a,point_b = dict(zip(XYZ,a)),dict(zip(XYZ,b))
    work = clean(potential_value.subs(point_b)-potential_value.subs(point_a))
    res = Result('Campo gravitatorio y trabajo')
    res.answer('Fuerza F(x,y,z)',force)
    res.answer('Potencial de la fuerza φ',potential_value)
    res.answer('Energía potencial U = −φ',-potential_value)
    res.answer('Trabajo de A a B',work)
    res.step('Identifica la distancia al centro', 'Las posiciones se miden desde la masa que atrae. La intensidad es K/r² y el sentido apunta al origen.',*radii,force)
    res.step('Usa el potencial', 'El potencial matemático satisface F = ∇φ. El trabajo es φ(B) − φ(A) para cualquier trayectoria que evite el origen.',potential_value,work)
    res.check('Deriva el potencial', 'El residuo ∇φ − F es el vector cero fuera del origen.',sp.Matrix([clean(potential_value.diff(q)-c) for q,c in zip(XYZ,force)]))
    rad = sp.Symbol('d',positive=True)
    res.check('Compara con el desplazamiento radial', 'Un desplazamiento a radio fijo es perpendicular a la fuerza. El tramo radial equivalente integra −K/d² entre ambas distancias.',
              sp.integrate(-attraction/rad**2,(rad,*radii)))
    res.grid(['Punto','Distancia al centro','Fuerza en el punto'],[('A',radii[0],force.subs(point_a)),('B',radii[1],force.subs(point_b))])
    field_plane(res,[q.subs(z,0) for q in force[:2]],(x,y))
    if res.plot:
        res.plot['title']='Corte del campo gravitatorio en z = 0'
    return res

def boundary_integrals(res,segments,f,variables,expressions,mode):
    total = sp.S.Zero
    rows = []
    for i,(path,bounds) in enumerate(segments,1):
        assert_boundary(expressions,dict(zip(variables,path)),t,bounds)
        derivative = sp.Matrix(path).diff(t)
        if mode=='flux':
            derivative = sp.Matrix([derivative[1],-derivative[0]])
        term = clean(substitute_vector(f,variables,path).dot(derivative))
        value = sp.integrate(term,(t,*bounds))
        rows.append((str(i),sp.Tuple(*path),term,value))
        total += value
    total = clean(total)
    res.grid(['Tramo','Parametrización para 0 ≤ t ≤ 1','Integrando','Integral directa'],rows)
    return total


def compare(res,title,text,main,alternative):
    if main.has(sp.Integral) or alternative.has(sp.Integral):
        res.check(title,text+' Se muestran las dos formas simbólicas para comparar.',main,alternative)
    elif zero(main-alternative):
        res.check(title,text+' La diferencia es cero.',main,alternative,sp.S.Zero)
    else:
        res.check(title,text+' Los valores obtenidos deben revisarse antes de afirmar la igualdad.',main,alternative,clean(main-alternative))


def green(data):
    mode = data.choice('mode',('work','flux'))
    system = data.choice('system',('xy','yx','polar'))
    sense = data.choice('sense',('positive','negative'))
    sign = 1 if sense=='positive' else -1
    expressions,f,variables = field(data,'xy')
    limits = setup_limits(data,system)
    (inner,lo,hi),(outer,a,b) = limits
    res = Result('Teorema de Green: circulación' if mode=='work' else 'Teorema de Green: flujo plano (Gauss en el plano)')
    params,map2 = valid_region(res,limits,r if system=='polar' else None)
    positions = (r*sp.cos(theta),r*sp.sin(theta)) if system=='polar' else variables
    physical = dict(zip(variables,positions))
    check_region(res,expressions,{q:p.subs(map2,simultaneous=True) for q,p in physical.items()},params,strict=True)
    div,curl,_=calculus_field(f,variables)
    kernel = curl if mode=='work' else div
    jacobian = r if system=='polar' else sp.S.One
    kernel_transformed = clean(sign*kernel.subs(physical,simultaneous=True)*jacobian)
    res.step('Identifica la orientación y la forma de Green',
             ('Usa Qₓ − Pᵧ para circulación. El sentido antihorario es positivo.' if mode=='work' else
              'Usa Pₓ + Qᵧ para flujo. El recorrido antihorario induce normal exterior y el horario induce normal interior.')
             + (' En polares: x = r cos θ, y = r sen θ y dA = r dr dθ.' if system=='polar' else ''),kernel,kernel_transformed)
    value = integral_steps(res,kernel_transformed,limits)
    finish_integral(res,'Circulación por Green' if mode=='work' else 'Flujo por Green',value)
    segments = region_edges(inner,outer,(lo,hi,a,b),positions,sign*(-1 if system=='xy' else 1))
    direct = boundary_integrals(res,segments,f,variables,expressions,mode)
    compare(res,'Calcula directamente sobre el borde', 'Suma las contribuciones orientadas de cada tramo del contorno.',value,direct)
    outline(res,segments,t,'Contorno orientado de Green')
    if system=='polar':
        res.notes.append('Usa una región polar recorrida una sola vez, salvo solapamientos de frontera.')
    return res


def get_surface(data):
    mode = data.choice('surface',('graph','parametric'))
    parameters = (u,v)
    if mode=='graph':
        f = data.expression('h',(x,y))
        q = f.along({x:u,y:v})
        expressions = (Expression(u),Expression(v),q)
    else:
        expressions = data.vector('S','xyz',parameters)
    limits = [(u,*data.bounds('u')),(v,*data.bounds('v'))]
    path = sp.Matrix([q.value for q in expressions])
    du,dv = path.diff(u),path.diff(v)
    normal = du.cross(dv).applyfunc(clean)
    if all(zero(q) for q in normal):
        raise EntradaInvalida('La parametrización es degenerada: Sᵤ × Sᵥ es el vector cero en toda la región.')
    return expressions,path,limits,normal


def surface_integral(data):
    mode = data.choice('mode',('area','scalar','flux'))
    expressions,path,limits,normal = get_surface(data)
    params,map2,_ = map_bounds(limits)
    res = Result('Área de superficie' if mode=='area' else 'Integral de superficie escalar' if mode=='scalar' else 'Flujo a través de una superficie')
    check_region(res,expressions,map2,params)
    mapping = dict(zip(XYZ,path))
    physical = {q:p.subs(map2,simultaneous=True) for q,p in mapping.items()}
    if mode=='flux':
        sense = data.choice('sense',('positive','negative'))
        if sense=='negative':
            normal=-normal
        f_ex,f,_=field(data,'xyz')
        check_region(res,f_ex,physical,params)
        on_surface = substitute_vector(f,XYZ,path)
        integrand = clean(on_surface.dot(normal))
        res.step('Evalúa F en la superficie', 'El flujo usa F(S(u,v)) · n. Mantén la normal orientada sin normalizar, pues su magnitud aporta el elemento de área.',on_surface,normal,integrand)
    else:
        g = data.expression('f',XYZ) if mode=='scalar' else Expression(sp.S.One)
        check_region(res,[g],physical,params)
        on_surface = g.value.subs(mapping,simultaneous=True)
        integrand = clean(on_surface*norm(normal))
        res.step('Calcula la magnitud de la normal', 'Multiplica el integrando evaluado en S por ‖Sᵤ × Sᵥ‖ para obtener la densidad de área.',on_surface,normal,norm(normal),integrand)
    res.step('Construye la parametrización y su normal', 'Deriva las coordenadas respecto de u y v. El producto cruz fija la orientación natural.',path,path.diff(u),path.diff(v))
    res.steps.reverse()
    value = integral_steps(res,integrand,limits)
    finish_integral(res,'Área' if mode=='area' else 'Integral de superficie',value)
    numeric_check(res,integrand,limits,value)
    sheet(res,path,(u,v),[k[1:] for k in limits],guards=tuple(q for expr in expressions for q in expr.guards))
    return res


def stokes(data):
    expressions,path,limits,normal = get_surface(data)
    sense = data.choice('sense',('positive','negative'))
    sign = 1 if sense=='positive' else -1
    params,map2,_ = map_bounds(limits)
    field_ex,f,variables = field(data,'xyz')
    res = Result('Teorema de Stokes')
    mapping = dict(zip(variables,path))
    physical = {q:p.subs(map2,simultaneous=True) for q,p in mapping.items()}
    check_region(res,expressions,map2,params,strict=True)
    check_region(res,field_ex,physical,params,strict=True)
    _,curl,_ = calculus_field(f,variables)
    res.step('Calcula el rotacional del campo', 'Stokes relaciona la circulación en el borde con el flujo del rotacional a través de la superficie.',curl)
    integrand = clean(sign*substitute_vector(curl,variables,path).dot(normal))
    res.step('Orienta el borde con la mano derecha', 'La orientación positiva corresponde a Sᵤ × Sᵥ y al borde antihorario en el plano de parámetros. La orientación negativa invierte ambos signos.',sign*normal,integrand)
    value = integral_steps(res,integrand,limits)
    finish_integral(res,'Circulación por Stokes',value)
    (_,lo,hi),(_,a,b) = limits
    segments = region_edges(u,v,(lo,hi,a,b),path,sign)
    direct = boundary_integrals(res,segments,f,variables,field_ex,'work')
    compare(res,'Calcula la circulación directamente', 'Integra F · dR en los cuatro bordes inducidos por el dominio de parámetros.',value,direct)
    sheet(res,path,(u,v),[q[1:] for q in limits])
    traces = res.plot.get('traces',[])
    outline(res,segments,t,'Superficie y borde orientado')
    res.plot.get('traces',[])[:0] = traces
    res.notes.append('Usa una superficie orientable recorrida una vez y comprueba la regularidad de la parametrización.')
    return res


def gauss(data):
    field_ex,f,variables = field(data,'xyz')
    res=Result('Teorema de la divergencia de Gauss en el espacio')
    if data.choice('solid',('bounds','sphere'))=='sphere':
        return gauss_sphere(data,res,field_ex,f,variables)
    limits = setup_limits(data,'zyx')
    params,mapping=valid_region(res,limits)
    check_region(res,field_ex,mapping,params,strict=True)
    div,_,_=calculus_field(f,variables)
    res.step('Calcula la divergencia', 'El flujo exterior de un campo C¹ a través de una superficie cerrada equivale a la integral de Pₓ + Qᵧ + R_z en el sólido.',div)
    value=integral_steps(res,div,limits)
    finish_integral(res,'Flujo exterior por Gauss',value)
    path=sp.Matrix([mapping[q] for q in variables])
    # p0, p1, p2 mapean respectivamente x, y, z. El jacobiano es
    # positivo cuando el orden de las cotas define una región válida.
    rows=[]
    for i,param in enumerate(params):
        for e,label in zip(UNIT,('inferior','superior')):
            j,k=(i+1)%3,(i+2)%3
            face=path.subs(param,e)
            normal=face.diff(params[j]).cross(face.diff(params[k]))*(2*e-1)
            kernel=clean(substitute_vector(f,variables,face).dot(normal))
            integral=sp.integrate(kernel,(params[j],*UNIT),(params[k],*UNIT))
            rows.append((f'{limits[i][0]} {label}',normal,kernel,integral))
    res.grid(['Cara','Normal exterior × factor de área','Integrando en [0,1]²','Flujo directo'],rows)
    compare(res,'Suma los flujos directos', 'Parametriza cada cara del sólido con su normal exterior y suma las seis contribuciones.',value,clean(sum(row[-1] for row in rows)))
    show_volume(res,limits,params,mapping)
    return res


def gauss_sphere(data,res,field_ex,f,variables):
    center = data.point('P')
    radius = data.q('radius')
    if not real(radius) or radius.is_positive is not True:
        raise EntradaInvalida('El radio de la esfera debe ser positivo y finito.')
    spherical = sp.Matrix([sp.sin(phi)*sp.cos(theta),sp.sin(phi)*sp.sin(theta),sp.cos(phi)])
    volume_path = center+rho*spherical
    limits = [(rho,sp.S.Zero,radius),(phi,sp.S.Zero,sp.pi),(theta,sp.S.Zero,2*sp.pi)]
    params,mapped,_ = map_bounds(limits)
    mapping = {q:p.subs(mapped,simultaneous=True) for q,p in zip(variables,volume_path)}
    check_region(res,field_ex,mapping,params,strict=True)
    div,_,_ = calculus_field(f,variables)
    integrand = clean(substitute(div,variables,volume_path)*rho**2*sp.sin(phi))
    res.step('Calcula la divergencia y cambia a coordenadas esféricas',
             'La esfera se centra en P. ρ es la distancia al centro, φ se mide desde el eje z positivo y θ en el plano xy. El jacobiano es ρ² sen φ.',
             div,volume_path,integrand)
    value = integral_steps(res,integrand,limits)
    finish_integral(res,'Flujo exterior por Gauss',value)
    boundary = center+radius*spherical
    outward = spherical*radius**2*sp.sin(phi)
    direct_integrand = clean(substitute_vector(f,variables,boundary).dot(outward))
    direct = sp.integrate(direct_integrand,(phi,0,sp.pi),(theta,0,2*sp.pi))
    res.grid(['Parametrización de la esfera','Normal exterior × factor de área','Integrando directo'],[(boundary,outward,direct_integrand)])
    compare(res,'Flujo directo en la esfera',
            'Integra el producto punto del campo con el vector de área exterior. No hace falta dividir por su magnitud.',value,direct)
    sheet(res,boundary,(theta,phi),((0,2*sp.pi),(0,sp.pi)),'Esfera y frontera del sólido')
    return res
