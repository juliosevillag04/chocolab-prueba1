"""Entradas reales, salida matemática y cuadratura para Análisis Vectorial."""
from dataclasses import dataclass, field
from functools import lru_cache
import math
import re

import numpy as np
import sympy as sp
from sympy.calculus.util import continuous_domain
from sympy.printing.mathml import mathml

from edo_entrada import EDOParser, FUNCTIONS
from motor import EntradaInvalida, latex_a_texto

x, y, z, t, u, v, w, r, theta, rho, phi = sp.symbols('x y z t u v w r theta rho phi', real=True)
XYZ = (x, y, z)
BAD = (sp.zoo, sp.nan, sp.oo, -sp.oo, sp.I)
SUPERSCRIPT = str.maketrans('⁰¹²³⁴⁵⁶⁷⁸⁹⁻', '0123456789-')


@dataclass(frozen=True)
class Expression:
    value: sp.Expr
    guards: tuple = ()

    def at(self, substitutions):
        for expr in (self.value, *self.guards):
            if not real(expr.subs(substitutions, simultaneous=True)):
                raise EntradaInvalida('El punto indicado queda fuera del dominio real de la expresión.')
        return clean(self.value.subs(substitutions, simultaneous=True))

    def along(self, substitutions):
        return Expression(self.value.subs(substitutions, simultaneous=True),
                          tuple(q.subs(substitutions, simultaneous=True) for q in self.guards))


class Parser(EDOParser):
    def atom(self):
        if self.at('name') and self.tokens[self.i][1] == 'int':
            raise EntradaInvalida('Usa los campos del ejercicio para indicar el integrando y los límites.')
        return super().atom()


def parse(raw, variables=(), equation=False):
    if not isinstance(raw, str) or not raw.strip():
        raise EntradaInvalida('Completa este campo.')
    if len(raw) > 1000:
        raise EntradaInvalida('La expresión es demasiado larga.')
    raw = re.sub(r'[⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+', lambda m: '^(' + m[0].translate(SUPERSCRIPT) + ')', raw)
    raw = re.sub(r'\\(theta|rho|phi|varphi)\b', lambda m: ' ' + m[1].removeprefix('var') + ' ', raw)
    raw = raw.replace('θ', ' theta ').replace('ρ', ' rho ').replace('φ', ' phi ')
    raw = re.sub(r'√\s*([zrsvw]|\d+(?:\.\d+)?)', r'sqrt(\1)', raw)
    raw = re.sub(r'(?<=\d),(?=\d)', '.', raw)
    # Separar ecuaciones antes del conversor compartido, que omite el prefijo f(x)=.
    sides = raw.split('=')
    if len(sides) > 1 and (not equation or len(sides) != 2):
        raise EntradaInvalida('Escribe una expresión. Usa = solo en los campos de ecuaciones.')
    names = {str(q): q for q in variables} | {'pi': sp.pi, 'e': sp.E}
    parsed = []
    for side in sides:
        text = latex_a_texto(side, max_length=1000).strip().lower()
        # El conversor general conoce x, y, t, u. Completar argumentos
        # atómicos de MathLive para las otras variables admitidas.
        atom = r'(?:z|v|w|r|theta|rho|phi)'
        fun = r'(?:sin|sen|cos|tan|sec|csc|cot|tg|asin|acos|atan|log10|log|ln|exp)'
        power = r'(?:\s*\^\s*(?:\([+-]?\d+(?:\.\d+)?\)|[+-]?\d+(?:\.\d+)?))?'
        text = re.sub(rf'\b({fun})\s*\^\s*(\([2-9]\)|[2-9])\s*({atom}{power})(?![\w.]|\s*\^)', r'(\1(\3))^\2', text)
        text = re.sub(rf'\b({fun})\s*({atom}{power})(?![\w.]|\s*\^)', r'\1(\2)', text)

        def product(match):
            name = match[0]
            if name in names or name in FUNCTIONS or name == 'int':
                return name
            remaining = name
            parts = []
            for _ in name:
                prefix = next((q for q in sorted(names, key=len, reverse=True) if remaining.startswith(q)), None)
                if prefix is None:
                    return ' '.join(parts + [remaining]) if remaining in FUNCTIONS else name
                parts.append(prefix)
                remaining = remaining[len(prefix):]
                if not remaining:
                    return ' '.join(parts)
            return name

        text = re.sub(r'[a-z_][a-z_0-9]*', lambda m: product(m) if not (
            m.start() and text[m.start() - 1].isdigit() and re.fullmatch(r'e\d*', m[0])
        ) else m[0], text)
        parser = Parser(text, names)
        value = parser.parse()
        if value.has(*BAD) or value.is_real is False or value.count_ops() > 120:
            raise EntradaInvalida('Escribe una expresión real de complejidad moderada.')
        parsed.append(Expression(value, tuple(parser.restricciones)))
    first = parsed[0]
    if len(parsed) == 1:
        return first
    return Expression(first.value - parsed[1].value, first.guards + parsed[1].guards)


class Inputs:
    def __init__(self, data):
        self.data = data

    def expression(self, name, variables=(), equation=False):
        try:
            return parse(self.data.get(name), variables, equation)
        except EntradaInvalida as exc:
            raise EntradaInvalida(f'{name} · {exc}') from None

    def q(self, name, variables=(), equation=False):
        return self.expression(name, variables, equation).value

    def vector(self, name, axes='xyz', variables=()):
        return tuple(self.expression(f'{name}{axis}', variables) for axis in axes)

    def point(self, name, axes='xyz'):
        return sp.Matrix([real_required(q.value) for q in self.vector(name, axes)])

    def bounds(self, name, variables=(), ordered=True):
        a, b = (self.q(name + side, variables) for side in ('a', 'b'))
        if not (a.free_symbols or b.free_symbols):
            real_required(a)
            real_required(b)
            if ordered and not bool(a < b):
                raise EntradaInvalida(f'En {name}, el límite superior debe superar al inferior.')
        return a, b

    def choice(self, name, allowed):
        value = self.data.get(name)
        if value not in allowed:
            raise EntradaInvalida('Selecciona una opción válida.')
        return value

    def optional(self, name, variables=()):
        raw = self.data.get(name, '')
        return None if isinstance(raw,str) and not raw.strip() else self.q(name,variables)


def clean(value):
    return sp.simplify(value)


def zero(value):
    return clean(value).is_zero is True


def vzero(vec):
    return all(zero(q) for q in vec)


def norm(vec):
    return clean(sp.sqrt(vec.dot(vec)))


def nonzero(vec, label):
    if vzero(vec):
        raise EntradaInvalida(f'{label} debe ser distinto del vector cero.')
    return vec


def real(q):
    return q.is_real is True and q.is_finite is True


def real_required(q):
    if not real(q):
        raise EntradaInvalida('Se necesita un valor real y finito.')
    return q


def approx(q):
    try:
        n = float(q)
        return n if math.isfinite(n) else None
    except (ValueError, TypeError, OverflowError):
        return None


def formula(value):
    if isinstance(value, str):
        return {'text': value}
    if isinstance(value, sp.MatrixBase) and value.cols == 1:
        value = sp.Tuple(*value)
    try:
        markup = '<math xmlns="http://www.w3.org/1998/Math/MathML" display="block">' + mathml(value, printer='presentation') + '</math>'
    except (TypeError, ValueError, NotImplementedError):
        markup = None
    return {'text': str(value), 'mathml': markup}


def eq(lhs, rhs):
    return sp.Eq(lhs, rhs, evaluate=False)


@dataclass
class Result:
    title: str
    answers: list = field(default_factory=list)
    steps: list = field(default_factory=list)
    checks: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    table: dict = field(default_factory=dict)
    plot: dict = field(default_factory=dict)

    def answer(self, label, value):
        self.answers.append({'label': label, 'value': formula(value)})

    def step(self, title, text, *math):
        self.steps.append({'title': title, 'text': text, 'math': [formula(q) for q in math]})

    def check(self, title, text, *math):
        self.checks.append({'title': title, 'text': text, 'math': [formula(q) for q in math]})

    def grid(self, headers, rows):
        self.table = {'headers': headers, 'rows': [[formula(q) for q in row] for row in rows]}

    def data(self):
        return {'ok': True, **vars(self)}


def domain(expr, variable):
    domains = []
    for q in (expr.value, *expr.guards):
        q = clean(q)
        if q.has(*BAD) or q.is_real is False:
            return sp.S.EmptySet
        domains.append(continuous_domain(q,variable,sp.S.Reals))
    return sp.Intersection(*domains)


def domain_status(expr, variable, bounds):
    try:
        lo, hi = bounds
        return sp.Interval(sp.Min(lo, hi), sp.Max(lo, hi)).is_subset(domain(expr, variable))
    except (ValueError, NotImplementedError, TypeError):
        return None


def assert_boundary(expressions, substitutions, variable, bounds, allow_open_end=False):
    for q in expressions:
        expression = q.along(substitutions)
        continuous = domain_status(expression, variable, bounds)
        if continuous is False:
            if allow_open_end:
                try:
                    a, b = map(sp.sympify, bounds)
                    if sp.Interval.open(sp.Min(a, b), sp.Max(a, b)).is_subset(
                            domain(expression, variable)) is True:
                        continue
                except (ValueError, NotImplementedError, TypeError):
                    pass
            raise EntradaInvalida('Una expresión está fuera de su dominio o tiene una singularidad en el intervalo.')


def integral_steps(result, integrand, limits):
    value = integrand
    for variable, lo, hi in limits:
        before = sp.Integral(value, (variable, lo, hi))
        primitive = sp.integrate(value, variable)
        if primitive.has(sp.Integral):
            value = before.doit()
            result.step(f'Integrar respecto a {variable}', 'Evalúa la integral interior con las demás variables fijas.', eq(before, value))
        else:
            upper = primitive.subs(variable, hi)
            lower = primitive.subs(variable, lo)
            singular_terms = (value.has(sp.tan,sp.cot,sp.sec,sp.csc,sp.log)
                              or any(p.exp.is_negative is True and p.has(variable) for p in value.atoms(sp.Pow)))
            if singular_terms or any(q.has(*BAD) for q in (upper, lower)):
                value = before.doit()
            else:
                value = clean(upper - lower)
            result.step(f'Integrar respecto a {variable}', 'Halla una primitiva y evalúa la diferencia entre los límites (o el límite lateral si corresponde).',
                        eq(sp.Symbol('H'), primitive), eq(before, value))
        reject_divergence(value)
    return value


def reject_divergence(value):
    if value.has(*BAD) or value.is_finite is False or value.is_real is False:
        raise EntradaInvalida('La integral no produjo un valor real finito. Revisa el dominio y posibles singularidades.')


def finish_integral(result, label, value):
    reject_divergence(value)
    result.answer(label, value)
    if value.has(sp.Integral):
        result.notes.append('La expresión queda como integral exacta sin evaluar simbólicamente.')
    elif value.is_number and not value.is_Rational:
        n = approx(value)
        if n is not None:
            result.answer('Aproximación decimal', f'{n:.10g}')


@lru_cache(maxsize=3)
def nodes(size):
    xs, weights = np.polynomial.legendre.leggauss(size)
    return (xs + 1) / 2, weights / 2


def map_bounds(limits):
    """Representa el dominio iterado en el cubo [0,1]^n, interior primero."""
    params = sp.symbols('p0:' + str(len(limits)), real=True)
    mapping = {}
    jacobian = sp.S.One
    for param, (var, lo, hi) in reversed(list(zip(params, limits))):
        width = (hi - lo).subs(mapping, simultaneous=True)
        mapping[var] = lo.subs(mapping, simultaneous=True) + param * width
        jacobian *= width
    return params, mapping, jacobian


def numeric_grid(expr, variables, grids):
    try:
        with np.errstate(all='ignore'):
            data = np.asarray(sp.lambdify(variables, expr, modules='numpy', cse=True)(*grids))
            if np.iscomplexobj(data):
                data = np.where(data.imag == 0, data.real, np.nan)
            return np.broadcast_to(data.astype(float), grids[0].shape)
    except (NameError, ValueError, TypeError, ZeroDivisionError, OverflowError, NotImplementedError):
        return np.full(grids[0].shape, np.nan)


def numeric_check(result, integrand, limits, value):
    params, mapping, jacobian = map_bounds(limits)
    expr = integrand.subs(mapping, simultaneous=True) * jacobian
    estimates = []
    for size in (12, 24):
        points, weights = nodes(size)
        coordinates = np.meshgrid(*[points] * len(params), indexing='ij')
        weight = np.prod(np.meshgrid(*[weights] * len(params), indexing='ij'), axis=0)
        estimates.append(float(np.sum(weight * numeric_grid(expr, params, coordinates))))
    coarse, fine = estimates
    if not (math.isfinite(coarse) and math.isfinite(fine)):
        return
    exact = None if value.has(sp.Integral) else approx(value)
    rows = [('12 nodos por variable', f'{coarse:.10g}'), ('24 nodos por variable', f'{fine:.10g}')]
    if exact is not None:
        rows.append(('Diferencia con valor simbólico', f'{abs(fine - exact):.4g}'))
    result.grid(['Cuadratura de Gauss–Legendre', 'Valor'], rows)
    if abs(coarse - fine) <= 1e-5 * max(1, abs(fine)):
        result.check('Comparación numérica', 'Se integró el mismo dominio mediante cuadratura. La coincidencia numérica es aproximada y no certifica convergencia.')
        if value.has(sp.Integral):
            result.answer('Estimación por cuadratura', f'{fine:.10g}')
    else:
        result.check('Comparación numérica', 'Las dos resoluciones de cuadratura difieren. La aproximación requiere mayor análisis del integrando.')
