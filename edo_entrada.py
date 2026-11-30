"""Lectura exacta de ecuaciones y condiciones en la notación de ChocoLab."""
from __future__ import annotations

import re
from dataclasses import dataclass

import sympy as sp

from motor import ALLOWED_FUNCTIONS, EntradaInvalida, SafeParser, TOKEN_RE, X, latex_a_texto, normalizar_notacion

Y = sp.Symbol('y', real=True)
D = (Y,) + tuple(sp.Symbol(f'edo{chr(97 + i)}', real=True) for i in range(1, 9))
DX, DY = sp.symbols('edodx edody', real=True)
C = sp.symbols('C_1:9', real=True)
PRIMES = {"′": "'", "’": "'", "″": "''", "‴": "'''"}
VARIABLES = {'x': X, 'y': Y, 'e': sp.E, 'pi': sp.pi}
FUNCTIONS = {**ALLOWED_FUNCTIONS, 'sec': sp.sec, 'csc': sp.csc, 'cot': sp.cot}
SUPERSCRIPTS = str.maketrans('⁰¹²³⁴⁵⁶⁷⁸⁹⁻', '0123456789-')
FUNCTION_RESTRICTIONS = {'tan', 'tg', 'ln', 'log', 'log10', 'asin', 'acos',
                         'sqrt', 'raiz', 'sec', 'csc', 'cot'}


def normalizar(raw):
    # MathLive añade comandos tipográficos a la misma expresión matemática.
    # El límite de transporte es mayor, pero se conserva el analizador seguro.
    if not isinstance(raw, str) or len(raw) > 1800:
        raise EntradaInvalida('Escribe una expresión de longitud moderada.')
    for old, new in PRIMES.items():
        raw = raw.replace(old, new)
    raw = normalizar_notacion(raw)
    raw = re.sub(r'\\(?:,|;|!| |:|quad\b|qquad\b|thinspace\b)', ' ', raw)
    raw = re.sub(r'[⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+',
                 lambda m: '^(' + m[0].translate(SUPERSCRIPTS) + ')', raw)
    # Las comas de int(f,x,a,b) separan argumentos, no decimales.
    if not re.search(r'\bint\s*\(', raw):
        raw = re.sub(r'(?<=\d),(?=\d)', '.', raw)
    raw = re.sub(r'\{\s*d\s*\}(?=\s*[xyut])', 'd', raw)
    # También es válida la notación de operador (d/dx)y.
    raw = re.sub(r'\\frac\s*\{\s*d\s*\}\s*\{\s*d\s*([xt])\s*\}\s*([yu])',
                 lambda m: m[2]+"'("+m[1]+')',raw)
    raw = re.sub(r'\\(?:dfrac|tfrac|frac)\s*\{\s*d(?:\s*\^\s*\{?(\d)\}?)?\s*([yu])\s*\}'
                 r'\s*\{\s*d\s*([xt])(?:\s*\^\s*\{?(\d)\}?)?\s*\}',
                 lambda m: _latex_derivative(m), raw)
    raw = re.sub(r'\\(?:doubleprime|dprime)\b', "''", raw)
    raw = re.sub(r'\\(?:tripleprime|trprime)\b', "'" * 3, raw)
    raw = re.sub(r'\\prime\b', "'", raw)
    raw = re.sub(r'([yu])\s*\^\s*\{\s*\(\s*([1-8])\s*\)\s*\}', lambda m:m[1]+"'"*int(m[2]),raw)
    # Primas de MathLive: y^{\prime\prime}, y' y y{}^{\prime}.
    raw = re.sub(r'\{\s*\}(?=\s*\^)', '', raw)
    raw = re.sub(r"\^\s*\{\s*((?:'\s*)+)\}", lambda m: m[1].replace(' ', '').strip(), raw)
    raw = re.sub(r"\^\s*('+)", r'\1', raw)
    raw = re.sub(r"(?<=')\s+(?=')", '', raw)
    raw = raw.replace('·', '*').replace('−', '-').replace('\\tfrac', '\\frac')
    raw = re.sub(r'√(?=\d|[xyut])([xyut]|\d+(?:\.\d+)?)', r'sqrt(\1)', raw)
    raw = re.sub(r'\|([^|]+)\|', r'abs(\1)', raw)
    return latex_a_texto(raw, max_length=1800).strip().lower()


def _latex_derivative(m):
    if (m[1] or '1') != (m[4] or '1'):
        raise EntradaInvalida('La derivada debe tener el mismo orden arriba y abajo.')
    order=int(m[1] or '1')
    if not 1 <= order <= 8: raise EntradaInvalida('El módulo admite derivadas de orden 1 a 8.')
    return m[2] + "'" * order + '(' + m[3] + ')'


class EDOParser(SafeParser):
    def __init__(self, text, names):
        # Separar productos compactos sin aceptar nombres ajenos al ejercicio.
        def split_name(match):
            name = match[0]
            if name in names or name in FUNCTIONS or name == 'int':
                return name
            parts = re.findall(r'edo[a-z]+|[xyut]|dx|dy|dt|du', name)
            if ''.join(parts) == name:
                if re.fullmatch(r'[xyut]+d[xyut]', name):
                    return ' '.join(name[:-2]) + ' ' + name[-2:]
                return ' '.join(parts)
            return re.sub(r'^([xyut]+)(sin|sen|cos|tan|exp|ln|log|sqrt)$',
                          lambda m: ' '.join(m[1]) + ' ' + m[2], name)

        text = re.sub(r'[a-z_]+', split_name, text)
        super().__init__(text)
        self.names = names
        exact = []
        for token in TOKEN_RE.finditer(text):
            num, exponent, _, _ = token.groups()
            if num is not None:
                if len(num) > 30 or exponent and abs(int(exponent[1:])) > 100:
                    raise EntradaInvalida('Número demasiado largo o exponente científico fuera de rango.')
                exact.append(sp.Rational(num + (exponent or '')))
        values = iter(exact)
        self.tokens = [(kind, next(values)) if kind == 'number' else (kind, value)
                       for kind, value in self.tokens]

    def atom(self):
        if not self.at('name'):
            return super().atom()
        name = self.pop()
        if name == 'int':
            return self.integral()
        if name in self.names:
            return self.names[name]
        if name not in FUNCTIONS:
            raise EntradaInvalida(f'No se reconoce «{name}». Revisa la notación y las variables.')
        if not self.at('('):
            raise EntradaInvalida(f'Escribe {name}(...) con paréntesis.')
        self.pop('(')
        argument = self.sum()
        self.pop(')')
        value = FUNCTIONS[name](argument)
        if name in FUNCTION_RESTRICTIONS:
            self.restricciones.append(value)
        return value


@dataclass
class Ecuacion:
    left: sp.Expr
    right: sp.Expr
    xname: str
    yname: str
    restrictions: tuple
    conditions: dict
    differential: bool

    @property
    def residual(self):
        return sp.expand(self.left - self.right)

    @property
    def order(self):
        # Incluso una derivada aislada en una restricción pertenece a la entrada.
        return max((i for i in range(1, len(D))
                    if any(expr.has(D[i]) for expr in (self.left, self.right, *self.restrictions))),
                   default=0)

    @property
    def names(self):
        return {self.xname: X, self.yname: Y, 'e': sp.E, 'pi': sp.pi}


def _sides(text):
    if text.count('=') != 1:
        raise EntradaInvalida('Escribe ambos lados de la ecuación con un signo igual.')
    return text.split('=')


def _parse(text, names):
    parser = EDOParser(text.strip(), names)
    expr = parser.parse()
    if expr.has(sp.zoo, sp.nan, sp.oo, -sp.oo, sp.I) or expr.count_ops() > 110:
        raise EntradaInvalida('La expresión debe ser real, finita y de complejidad moderada.')
    if any(r.has(sp.zoo, sp.nan, sp.oo, -sp.oo, sp.I) for r in parser.restricciones):
        raise EntradaInvalida('Revisa las divisiones y las funciones fuera del dominio real.')
    return expr, tuple(parser.restricciones)


def _split_conditions(text):
    return re.split(r'[;\n]+|,\s*(?=[yu]\s*\'*\s*\()', text.strip())


def leer_ecuacion(raw, extra=''):
    if not isinstance(raw, str) or not isinstance(extra, str):
        raise EntradaInvalida('Escribe la ecuación y las condiciones como texto.')
    if len(raw) > 1800 or len(extra) > 1800:
        raise EntradaInvalida('La ecuación o las condiciones son demasiado largas.')
    normalized, normalized_extra = normalizar(raw), normalizar(extra)
    equation, *inline = _split_conditions(normalized)
    eq = re.sub(r'(?<=d)\^\((\d)\)', r'^\1', equation)
    eq = re.sub(r'(d\s*[xt])\^\((\d)\)', r'\1^\2', eq)
    if len(equation) > 420 or len(normalized_extra) > 420:
        raise EntradaInvalida('La ecuación o las condiciones son demasiado largas.')
    match = re.search(r'd(?:\s*\^\s*\d)?\s*([yu])'
                      r'(?:\s*\^\s*\d)?\s*/\s*d\s*([xt])', eq)
    func = re.search(r'([yu])\s*\'*\s*\(\s*([xt])\s*\)', eq)
    if match or func:
        yname, xname = (match or func).groups()
    else:
        symbols = re.sub(r'[a-z_]{2,}', lambda m: m[0] if re.fullmatch(r'[dxyut]+', m[0]) else ' ', eq)
        xname = 't' if 't' in symbols and 'x' not in symbols else 'x'
        yname = 'u' if 'u' in symbols and 'y' not in symbols else 'y'

    x, y = xname, yname
    names = {x: X, y: Y, 'e': sp.E, 'pi': sp.pi, 'edodx': DX, 'edody': DY}
    names.update({str(d): d for d in D[1:]})

    def fraction(m):
        a, c = m.groups()
        if a != c or int(a) >= len(D) or a == '0':
            raise EntradaInvalida('El orden de la derivada debe ser de 1 a 8 y coincidir arriba y abajo.')
        return ' ' + str(D[int(a)]) + ' '

    eq = re.sub(
        rf'd\s*\^\s*(\d)\s*{y}\s*/\s*d\s*{x}\s*\^\s*(\d)', fraction, eq)
    eq = re.sub(rf'd\s*{y}\s*/\s*d\s*{x}', ' ' + str(D[1]) + ' ', eq)
    eq = re.sub(rf'{y}\s*\^\s*\(\s*(\d)\s*\)\s*\(\s*{x}\s*\)',
                lambda m: y + "'" * int(m[1]), eq)

    def prime(m):
        n = len(m[1])
        if n >= len(D):
            raise EntradaInvalida('El módulo admite derivadas hasta orden 8.')
        return ' ' + str(D[n]) + ' '

    eq = re.sub(rf'{y}\s*(\'+)(?:\s*\(\s*{x}\s*\))?', prime, eq)
    eq = re.sub(rf'{y}\s*\(\s*{x}\s*\)', y, eq)
    # Reconocer dx y dy como diferenciales, también en 2xydx.
    eq = re.sub(rf'd\s*([{x}{y}])(?![a-z_])',
                lambda m: ' edodx ' if m[1] == x else ' edody ', eq)
    left_raw, right_raw = _sides(eq)
    left, lrest = _parse(left_raw, names)
    right, rrest = _parse(right_raw, names)
    restrictions = lrest + rrest
    differential = any(item.has(DX, DY) for item in (left, right, *restrictions))
    if differential:
        if any(item.has(*D[1:]) or item.has(DX, DY) for item in restrictions):
            raise EntradaInvalida('Usa la forma diferencial M dx + N dy = 0, sin diferenciales en divisores.')
        for side in (left, right):
            try:
                poly = side.as_poly(DX, DY)
                valid = poly is not None and all(sum(powers) == 1 for powers, _ in poly.terms())
                if side != 0 and (not valid or side.has(*D[1:])):
                    raise EntradaInvalida('Escribe la forma diferencial como M dx + N dy = 0.')
            except sp.PolynomialError as exc:
                raise EntradaInvalida('Escribe la forma diferencial como M dx + N dy = 0.') from exc
        left, right = [side.subs({DX: 1, DY: D[1]}, simultaneous=True) for side in (left, right)]
    result = Ecuacion(left, right, x, y, restrictions, {}, differential)
    if not result.order:
        raise EntradaInvalida(f'Incluye una derivada, por ejemplo {y}′ o d{y}/d{x}.')
    for item in (*inline, *_split_conditions(normalized_extra)):
        if not item.strip():
            continue
        label, value = _sides(item)
        token = re.fullmatch(rf'{y}\s*(\'*)\s*\((.*)\)', label.strip())
        if not token:
            raise EntradaInvalida(f'Escribe las condiciones como {y}(0)=1, {y}′(0)=2.')
        n = len(token[1])
        if n >= result.order:
            raise EntradaInvalida(f'En una EDO de orden {result.order}, indica condiciones de órdenes menores.')
        point = numero(token[2])
        target = numero(value)
        if (n, point) in result.conditions and result.conditions[n, point] != target:
            raise EntradaInvalida('Hay dos valores diferentes para la misma condición.')
        result.conditions[n, point] = target
        if len(result.conditions) > result.order:
            raise EntradaInvalida('Hay más condiciones que el orden de la ecuación.')
    return result


def numero(text):
    if isinstance(text, (int, float)) and not isinstance(text, bool):
        text = str(text)
    expr, _ = _parse(normalizar(text), {'e': sp.E, 'pi': sp.pi})
    if not expr.is_number or expr.is_real is not True or expr.is_finite is not True:
        raise EntradaInvalida('Introduce un número real finito, como 2, -1/3 o pi/2.')
    if abs(float(expr)) > 1e12:
        raise EntradaInvalida('El valor numérico debe tener magnitud menor o igual que 10¹².')
    return expr


def leer_funcion(raw, equation):
    if not isinstance(raw, str):
        raise EntradaInvalida('Escribe la función que deseas comprobar.')
    raw = re.sub(rf'^\s*{equation.yname}\s*\(\s*{equation.xname}\s*\)\s*=',
                 f'{equation.yname}=', raw)
    candidate = normalizar(raw)
    candidate = re.sub(rf'^\s*{equation.yname}\s*\(\s*{equation.xname}\s*\)\s*=', f'{equation.yname}=', candidate)
    candidate = re.sub(r'\bc_\(([1-8])\)', r'c_\1', candidate)
    candidate = re.sub(r'\bc_?([1-8])\b', lambda m: 'edoct' + chr(96+int(m[1])), candidate)
    names = {**equation.names, 'c': C[0]}
    names.update({'edoct' + chr(97+i): c for i, c in enumerate(C)})
    if '=' not in candidate:
        expr, guards = _parse(candidate, names)
        if expr.has(Y):
            raise EntradaInvalida('Para una solución implícita, incluye ambos lados del signo igual.')
        return expr, False, guards
    left, right = _sides(candidate)
    left, left_guards = _parse(left, names)
    right, right_guards = _parse(right, names)
    guards = left_guards + right_guards
    if left == Y and not right.has(Y):
        return right, False, guards
    if right == Y and not left.has(Y):
        return left, False, guards
    implicit = left - right
    if not implicit.has(Y):
        raise EntradaInvalida(f'Una solución implícita debe relacionar {equation.xname} y {equation.yname}.')
    return implicit, True, guards
