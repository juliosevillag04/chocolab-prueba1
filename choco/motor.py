"""Núcleo matemático independiente de la interfaz.

No utiliza rutinas de bibliotecas para resolver raíces; Bisección, Regla
Falsa, Newton-Raphson y la detección de intervalos están programados aquí.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
import sympy as sp

X = sp.Symbol('x', real=True)
ALLOWED_FUNCTIONS = {
    'sin': sp.sin, 'sen': sp.sin, 'cos': sp.cos, 'tan': sp.tan,
    'tg': sp.tan, 'asin': sp.asin, 'acos': sp.acos, 'atan': sp.atan,
    'sqrt': sp.sqrt, 'raiz': sp.sqrt, 'abs': sp.Abs,
    'ln': sp.log, 'log': sp.log, 'log10': lambda v: sp.log(v, 10),
    'exp': sp.exp,
}
CONSTANTS = {'x': X, 'pi': sp.pi, 'e': sp.E}
TOKEN_RE = re.compile(r'\s*(?:(\d+(?:\.\d*)?|\.\d+)(?:([eE][+-]?\d+))?|(log10(?![A-Za-z_0-9])|[A-Za-z_]+)|([+\-*/^(),]))')

class EntradaInvalida(ValueError):
    """Error claro para el usuario, sin mostrar trazas internas."""


def normalizar_notacion(raw: str) -> str:
    """Quita presentación de MathLive, conservando los operadores matemáticos."""
    raw = re.sub(r'\\(?:left|right|mleft|mright)\b', '', raw)
    raw = re.sub(r'\\(?:,|;|!|:| |quad\b|qquad\b|thinspace\b|enspace\b)', ' ', raw)
    raw = re.sub(r'\\(?:differentialD|diffD)\b\s*(?:\{\s*\})?', 'd', raw)
    raw = re.sub(r'\\(?:exponentialE)\b\s*(?:\{\s*\})?', 'e', raw)
    raw = raw.translate(str.maketrans({'ⅆ':'d','ⅇ':'e','⋅':'*','·':'*','−':'-','×':'*','÷':'/'}))
    # MathLive puede agrupar las letras de una diferencial en un átomo.
    for _ in range(8):
        new = re.sub(r'\\(?:mathrm|mathit|mathord|mathnormal|text|mathsf)\s*\{\s*([a-zA-Z]+|d\s+[xyut])\s*\}', lambda m: ''.join(m[1].split()), raw)
        if new == raw: break
        raw = new
    raw = re.sub(r'\\(?:tfrac)\b', r'\\frac', raw)
    raw = re.sub(r'\\(?:div)\b', '/', raw)
    raw = re.sub(r'\\(?:lvert|rvert|vert)\b', '|', raw)
    raw = re.sub(r'(\\(?:ln|log))\s*\|([^|]+)\|', r'\1(abs(\2))', raw)
    raw = re.sub(r'\|([^|]+)\|', r'abs(\1)', raw)
    raw = re.sub(r'\\(?:log)\s*_\s*(?:\{10\}|10)(?!\d)', ' log10 ', raw)
    raw = re.sub(r'\\(?:log)\s*_\s*\{\s*\}', r'\\log', raw)
    return raw


def latex_a_texto(raw: str, *, max_length: int = 320) -> str:
    """Convierte el subconjunto de LaTeX necesario para el teclado MathLive."""
    raw = str(raw or '').strip()
    if len(raw) > max_length:
        raise EntradaInvalida(f'La ecuación es demasiado larga (máximo {max_length} caracteres).')
    raw = re.sub(r'^\s*f\s*\(\s*x\s*\)\s*=\s*', '', raw, flags=re.I)
    raw = normalizar_notacion(raw)
    raw = re.sub(r'√\s*([xyut]|\d+(?:\.\d+)?)', r'sqrt(\1)', raw)
    raw = raw.replace('π', ' pi ').replace('√', 'sqrt')
    raw = re.sub(r'\\(?:cdot|times)\b', '*', raw)
    raw = re.sub(r'\\pi\b', ' pi ', raw)
    raw = raw.replace('\\operatorname{', '\\fn{')
    # El lector reconoce grupos anidados, sin ejecutar texto de la expresión.
    def group(s: str, start: int, opener='{', closer='}'):
        while start < len(s) and s[start].isspace(): start += 1
        if start >= len(s) or s[start] != opener:
            raise EntradaInvalida('Faltan llaves o paréntesis en la fórmula.')
        depth = 1
        for i in range(start + 1, len(s)):
            if s[i] == opener: depth += 1
            if s[i] == closer: depth -= 1
            if depth == 0: return s[start+1:i], i+1
        raise EntradaInvalida('Hay llaves o paréntesis sin cerrar.')
    def integral(s, start, depth):
        i = start
        limits = {}
        while True:
            while i < len(s) and s[i].isspace(): i += 1
            if i == len(s) or s[i] not in '_^': break
            kind = s[i]; i += 1
            while i < len(s) and s[i].isspace(): i += 1
            if i == len(s): raise EntradaInvalida('Completa los límites de la integral.')
            if s[i] == '{': val, i = group(s,i)
            else: val, i = s[i], i+1
            if kind in limits: raise EntradaInvalida('Hay límites de integración repetidos.')
            limits[kind] = val.strip()
        if not any(limits.values()): limits = {}
        if limits and (set(limits) != {'_', '^'} or not all(limits.values())):
            raise EntradaInvalida('Completa ambos límites de la integral o deja ambos vacíos.')
        # El diferencial debe cerrar la integral al nivel actual, no dentro de
        # una fracción o paréntesis del integrando.
        j, nesting = i, 0
        while j < len(s):
            c = s[j]
            if c in '{([': nesting += 1
            elif c in '})]':
                if not nesting: break
                nesting -= 1
            if not nesting:
                m = re.match(r'd\s*([xyut])(?![A-Za-z_])', s[j:])
                if m:
                    body = s[i:j].strip()
                    if not body: raise EntradaInvalida('Escribe el integrando antes del diferencial.')
                    args = [convert(body,depth+1), m[1]]
                    if limits: args.extend(convert(limits[k],depth+1) for k in ('_', '^'))
                    return 'int(' + ','.join(args) + ')', j + m.end()
                if c in '=;': break
                if s.startswith('\\int',j) or c == '∫':
                    raise EntradaInvalida('Para integrar varias veces, escribe cada integral por separado.')
            j += 1
        raise EntradaInvalida('Completa la integral con su diferencial (dx, dy, dt o du).')

    def convert(s: str, depth=0) -> str:
        if depth > 14: raise EntradaInvalida('La ecuación tiene demasiados niveles de anidamiento.')
        out, i = [], 0
        while i < len(s):
            if re.match(r'\\int(?![a-zA-Z])', s[i:]) or s[i]=='∫':
                result,i=integral(s,i+(4 if s[i]=='\\' else 1),depth)
                out.append(result)
            elif s.startswith('\\frac', i) or s.startswith('\\dfrac', i):
                i += 6 if s.startswith('\\dfrac', i) else 5
                a,i = group(s,i)
                b,i = group(s,i)
                out.append(f'(({convert(a, depth+1)})/({convert(b, depth+1)}))')
            elif s.startswith('\\sqrt',i):
                i += 5
                degree = None
                while i < len(s) and s[i].isspace(): i += 1
                if i < len(s) and s[i] == '[':
                    degree,i = group(s,i,'[',']')
                b,i = group(s,i)
                if degree is not None:
                    out.append(f'(({convert(b,depth+1)})^(1/({convert(degree,depth+1)})))')
                else: out.append(f'sqrt({convert(b,depth+1)})')
            elif s.startswith('\\fn',i):
                i += 3
                fun,i=group(s,i)
                out.append(' '+fun+' ')
            elif s[i] == '\\':
                match = re.match(r'\\([a-zA-Z]+)',s[i:])
                if not match: raise EntradaInvalida('Símbolo matemático no admitido.')
                name=match.group(1)
                names={'sin':'sin','cos':'cos','tan':'tan','ln':'ln','log':'log','arcsin':'asin','arccos':'acos','arctan':'atan','exp':'exp','sec':'sec','csc':'csc','cot':'cot','sen':'sen','tg':'tg','operatorname':'', 'cdot':'*','times':'*'}
                if name not in names: raise EntradaInvalida(f'El comando \\{name} no está admitido en Choco Lab.')
                val=names[name]
                out.append(' '+val+' ' if val.isalpha() else val);i+=len(match.group(0))
            elif s[i]=='{':
                inner,i=group(s,i)
                out.append('('+convert(inner,depth+1)+')')
            else:
                out.append(s[i]);i+=1
        return ''.join(out)
    result = convert(raw)
    # Funciones sin paréntesis: un argumento atómico (posiblemente una potencia).
    # sin^2 x significa (sin x)^2; sin x^2 significa sin(x^2).
    atom = r'(?:[xyut]|pi|e|\d+(?:\.\d+)?)'
    power = r'(?:\s*\^\s*(?:\([+-]?\d+(?:\.\d+)?\)|[+-]?\d+(?:\.\d+)?))?'
    funcs = r'(?:sin|sen|cos|tan|tg|ln|log10|log(?!10)|exp|sec|csc|cot|asin|acos|atan)'
    result = re.sub(r'(?<![A-Za-z_])(sin|sen|cos|tan|tg|sec|csc|cot)\s*\^\s*(\([2-9]\)|[2-9])\s*('+atom+power+r')(?![A-Za-z_\d.]|\s*\^)',
                    r'(\1(\3))^\2', result)
    result = re.sub(r'(?<![A-Za-z_])('+funcs+r')\s*('+atom+power+r')(?![A-Za-z_\d.]|\s*\^)',
                    r'\1(\2)', result)
    return result


class SafeParser:
    def __init__(self,text):
        if not text.strip(): raise EntradaInvalida('Escribe primero una función de x.')
        self.tokens=[]; idx=0
        while idx<len(text):
            if text[idx:].isspace(): break
            m=TOKEN_RE.match(text,idx)
            if not m: raise EntradaInvalida(f'Símbolo no admitido cerca de: {text[idx:idx+10]!r}.')
            num, exponent, name, op = m.groups()
            if num is not None:
                v = float(num + (exponent or ''))
                if not math.isfinite(v): raise EntradaInvalida('Constante numérica demasiado grande.')
                self.tokens.append(('number',sp.Float(v) if '.' in num or exponent else sp.Integer(num)))
            elif name: self.tokens.append(('name',name.lower()))
            else: self.tokens.append((op,op))
            idx=m.end()
            if len(self.tokens)>170: raise EntradaInvalida('La fórmula supera el límite de complejidad.')
        self.tokens.append(('EOF',''))
        self.i=0
        self.steps=0
        # Conservar las restricciones de la fórmula escrita aunque SymPy
        # simplifique factores (p. ej. x/x o tan(x)/tan(x)).
        self.restricciones=[]
    def at(self,t): return self.tokens[self.i][0]==t
    def pop(self,t=None):
        value=self.tokens[self.i]
        if t and value[0]!=t: raise EntradaInvalida(f'Se esperaba {t} en la ecuación.')
        self.i+=1
        self.steps+=1
        if self.steps>600: raise EntradaInvalida('La fórmula es demasiado compleja.')
        return value[1]
    def parse(self):
        result=self.sum()
        if not self.at('EOF'): raise EntradaInvalida('Hay elementos sin interpretar en la ecuación.')
        return result
    def sum(self):
        v=self.product()
        while self.at('+') or self.at('-'):
            op=self.pop(); w=self.product()
            v=v+w if op=='+' else v-w
        return v
    def product(self):
        v=self.unary()
        while True:
            if self.at('*') or self.at('/'):
                op=self.pop()
                w=self.unary()
                if op=='/':
                    self.restricciones.append(sp.Pow(w,-1,evaluate=False))
                v=v*w if op=='*' else v/w
            elif self.at('number') or self.at('name') or self.at('('):
                v=v*self.unary()  # multiplicación implícita: 2x y 2(x+1)
            else: break
        return v
    def unary(self):
        if self.at('+'): self.pop();return self.unary()
        if self.at('-'): self.pop();return -self.unary()
        return self.power()
    def power(self):
        base=self.atom()
        if self.at('^'):
            self.pop()
            exponent=self.unary()
            if exponent.is_number and exponent.is_real:
                try:
                    ev=float(exponent)
                    if abs(ev)>30: raise EntradaInvalida('Los exponentes deben tener magnitud menor o igual que 30.')
                except (ValueError,TypeError,OverflowError):
                    raise EntradaInvalida('Exponente inválido.')
            if exponent.is_integer is not True or exponent.is_nonnegative is not True:
                self.restricciones.append(sp.Pow(base,exponent,evaluate=False))
            base=base**exponent
        return base
    def integral(self):
        """Integrales elementales acotadas: no se ejecuta texto ni CAS arbitrario."""
        self.pop('(')
        mark = len(self.restricciones)
        expr = self.sum()
        guards = self.restricciones[mark:]
        del self.restricciones[mark:]
        self.pop(',')
        name = self.pop('name')
        variable = getattr(self, 'names', CONSTANTS).get(name)
        if not isinstance(variable, sp.Symbol) or name not in ('x','y','t','u'):
            raise EntradaInvalida('Indica una variable de integración válida.')
        bounds = None
        if self.at(','):
            self.pop(','); lower = self.sum(); self.pop(','); upper = self.sum()
            bounds = (lower, upper)
        self.pop(')')
        if expr.count_ops() > 50 or expr.has(sp.zoo,sp.nan,sp.oo,sp.I):
            raise EntradaInvalida('La integral debe ser elemental y de complejidad moderada.')
        def primitive(term):
            if not term.has(variable): return term*variable
            if term.is_Add: return sp.Add(*(primitive(a) for a in term.args))
            coef, part = term.as_independent(variable, as_Add=False)
            if coef != 1: return coef*primitive(part)
            if part == variable: return variable**2/2
            if part.is_Pow and part.exp.is_Rational and abs(part.exp)<=30:
                arg, power = part.args
                slope = sp.diff(arg, variable)
                if slope.is_number and slope.is_zero is False and slope.is_real is True:
                    if power == -1: return sp.log(sp.Abs(arg))/slope
                    return arg**(power+1)/(slope*(power+1))
            if part.func in (sp.exp,sp.sin,sp.cos,sp.tan,sp.log):
                arg = part.args[0]; slope = sp.diff(arg,variable)
                if slope.is_number and slope.is_zero is False and slope.is_real is True:
                    if part.func == sp.exp: return part/slope
                    if part.func == sp.sin: return -sp.cos(arg)/slope
                    if part.func == sp.cos: return sp.sin(arg)/slope
                    if part.func == sp.tan: return -sp.log(sp.Abs(sp.cos(arg)))/slope
                    if part.func == sp.log: return (arg*sp.log(arg)-arg)/slope
            if part.is_polynomial(variable):
                poly = sp.Poly(part,variable)
                if poly.degree() <= 30:
                    return sp.Add(*(c*variable**(n[0]+1)/(n[0]+1) for n,c in poly.terms()))
            raise EntradaInvalida('Esta integral no es elemental dentro de las formas admitidas. Escribe su resultado explícito.')
        result = primitive(expr)
        if bounds is None:
            self.restricciones.extend(guards)
            return result  # primitiva con C=0; el método EDO añade sus constantes.
        a,b = bounds
        if any(q.has(sp.zoo,sp.nan,sp.oo,sp.I) for q in bounds):
            raise EntradaInvalida('Los límites de integración deben ser reales y finitos.')
        if guards or expr.has(sp.tan,sp.log) or any(p.exp.is_nonnegative is not True or p.exp.is_integer is not True for p in expr.atoms(sp.Pow) if p.base.has(variable)):
            if not all(q.is_real is True and q.is_finite is True and q.is_number for q in bounds):
                raise EntradaInvalida('Para esta integral usa límites numéricos en un intervalo continuo.')
            try:
                from sympy.calculus.util import continuous_domain
                interval=sp.Interval(sp.Min(a,b),sp.Max(a,b))
                for item in (expr,*guards):
                    if interval.is_subset(continuous_domain(item,variable,sp.S.Reals)) is not True:
                        raise ValueError()
            except (NotImplementedError,ValueError,TypeError):
                raise EntradaInvalida('No se puede certificar la continuidad en los límites de integración.') from None
        value = result.subs(variable,b)-result.subs(variable,a)
        if value.has(sp.zoo,sp.nan,sp.oo,sp.I):
            raise EntradaInvalida('La integral no tiene un valor real finito.')
        return value

    def atom(self):
        if self.at('number'): return self.pop()
        if self.at('('):
            self.pop();out=self.sum();self.pop(')');return out
        if self.at('name'):
            name=self.pop()
            if name == 'int': return self.integral()
            if name in ALLOWED_FUNCTIONS:
                if not self.at('('):raise EntradaInvalida(f'Escribe {name}(...) con paréntesis.')
                self.pop('(');arg=self.sum();self.pop(')')
                resultado=ALLOWED_FUNCTIONS[name](arg)
                if name in ('tan','tg','ln','log','log10','asin','acos','sqrt','raiz'):
                    self.restricciones.append(resultado)
                return resultado
            if name not in CONSTANTS:
                raise EntradaInvalida(f'Variable o función desconocida: «{name}». Solo se admite x.')
            return CONSTANTS[name]
        raise EntradaInvalida('La ecuación contiene un operador o paréntesis fuera de lugar.')


@dataclass
class Funcion:
    texto: str
    expr: sp.Expr
    evaluador: object
    restricciones: tuple = ()
    evaluadores_dominio: tuple = ()
    def en(self, xx: float):
        try:
            with np.errstate(all='ignore'):
                punto=float(xx)
                # Comprobar restricciones de la expresión original, incluso
                # cuando una simplificación haya ocultado una división por cero.
                for tipo,evaluar in self.evaluadores_dominio:
                    dato=evaluar(punto)
                    if np.iscomplexobj(dato) or not math.isfinite(float(dato)):
                        return None
                    if tipo=='polo_tan' and abs(float(dato))<=4*np.finfo(float).eps:
                        return None
                v=self.evaluador(punto)
            if isinstance(v,complex):
                if abs(v.imag)>1e-10: return None
                v=v.real
            v=float(v)
            if not math.isfinite(v) or abs(v)>1e100: return None
            return v
        except (ValueError,OverflowError,ZeroDivisionError,TypeError, FloatingPointError):
            return None
    def estado_continuidad(self,a,b):
        """True: demostrado; False: exclusión demostrada; None: indeterminado.

        Se consulta el dominio directamente sobre el intervalo ACOTADO. En
        R completo, SymPy suele devolver ImageSet periódicos y no sabe si
        [a,b] es subconjunto (por ejemplo con 1/tan(x)). Nunca se considera
        que un muestreo de valores finitos demuestre continuidad.
        """
        return _estado_continuidad(self.expr,self.restricciones,float(a),float(b))

    def continuidad(self,a,b):
        # Mantener la interfaz booleana utilizada por la búsqueda automática.
        return self.estado_continuidad(a,b) is True


@lru_cache(maxsize=4096)
def _estado_continuidad(expr,restricciones,a,b):
    intervalo=sp.Interval(sp.Rational(a),sp.Rational(b))
    # Revisar también las operaciones internas: continuous_domain(1/tan(x))
    # puede omitir los polos de tan(x), donde la fórmula original no existe.
    operaciones=list(dict.fromkeys((expr,*restricciones,*(
        nodo for nodo in sp.preorder_traversal(expr) if nodo.func==sp.tan))))
    indeterminado=False
    for operacion in operaciones:
        try:
            if operacion.has(sp.zoo,sp.nan,sp.oo,-sp.oo,sp.I):
                return False
            dominio=sp.calculus.util.continuous_domain(operacion,X,intervalo)
            if dominio==intervalo:
                continue
            excluidos=intervalo-dominio
            if excluidos.is_empty is False:
                return False
            if excluidos.is_empty is True:
                continue
            pertenece=intervalo.is_subset(dominio)
            if pertenece is False:
                return False
            if pertenece is not True:
                indeterminado=True
        except Exception:
            indeterminado=True
    return None if indeterminado else True


def _validar_continuidad(f,a,b):
    estado=f.estado_continuidad(a,b)
    if estado is False:
        raise EntradaInvalida('La función no está definida o no es continua en todo [a, b]. El intervalo contiene una restricción del dominio. Selecciona otro intervalo.')
    if estado is None:
        raise EntradaInvalida('No se pudo certificar la continuidad de la función en [a, b]. Esto no significa necesariamente que sea discontinua. Prueba un intervalo más pequeño.')


@lru_cache(maxsize=256)
def crear_funcion(texto: str) -> Funcion:
    normal=latex_a_texto(texto)
    parser=SafeParser(normal)
    expression=parser.parse()
    if not expression.free_symbols.issubset({X}):
        raise EntradaInvalida('Solo puedes utilizar la variable x.')
    if expression.has(sp.zoo,sp.nan,sp.oo,-sp.oo,sp.I):
        raise EntradaInvalida('La función contiene valores no reales o indefinidos.')
    try:
        fn=sp.lambdify(X,expression,modules=[{'Abs':abs},'numpy'])
        restricciones=tuple(dict.fromkeys(parser.restricciones))
        evaluadores=[]
        for nodo in restricciones:
            evaluadores.append(('dominio',sp.lambdify(X,nodo,modules=[{'Abs':abs},'numpy'])))
            if nodo.func==sp.tan:
                evaluadores.append(('polo_tan',sp.lambdify(X,sp.cos(nodo.args[0]),'numpy')))
    except Exception:
        raise EntradaInvalida('No se puede evaluar esa expresión.')
    return Funcion(normal,expression,fn,restricciones,tuple(evaluadores))


def numero(v,nombre, lo=-1e5,hi=1e5):
    try: x=float(v)
    except (TypeError,ValueError):raise EntradaInvalida(f'«{nombre}» debe ser un número.')
    if not math.isfinite(x) or not lo<=x<=hi:
        raise EntradaInvalida(f'«{nombre}» debe estar entre {lo:g} y {hi:g}.')
    return x


def biseccion(f:Funcion,a,b,tol=0.0001,max_it=100):
    a=numero(a,'a');b=numero(b,'b')
    tol=numero(tol,'Precisión',1e-12,1.0)
    if a>=b: raise EntradaInvalida('El límite a debe ser menor que b.')
    fa=f.en(a);fb=f.en(b)
    if fa is None or fb is None:raise EntradaInvalida('La función no está definida en uno de los extremos.')
    _validar_continuidad(f,a,b)
    rows=[]
    if abs(fa)<1e-13: return {'raiz':a,'filas':rows,'iteraciones':0,'residuo':abs(fa),'cota':0.,'motivo':'El extremo a ya es una raíz.','a_inicial':a,'b_inicial':b}
    if abs(fb)<1e-13: return {'raiz':b,'filas':rows,'iteraciones':0,'residuo':abs(fb),'cota':0.,'motivo':'El extremo b ya es una raíz.','a_inicial':a,'b_inicial':b}
    if fa*fb>=0:
        raise EntradaInvalida('El intervalo no encierra un cambio de signo: f(a) y f(b) deben tener signos contrarios.')
    initial_a,initial_b=a,b
    for i in range(1,max_it+1):
        c=a+(b-a)/2
        fc=f.en(c)
        if fc is None: raise EntradaInvalida('La función dejó de estar definida dentro del intervalo.')
        # Igual que en el Excel del profesor: Error = |f(c)|.
        # La cota (b-a)/2 se conserva en la respuesta solo como dato auxiliar,
        # pero no determina cuándo finaliza el método.
        error=abs(fc)
        cota=(b-a)/2
        rows.append({'it':i,'a':a,'b':b,'c':c,'fa':fa,'fb':fb,'fc':fc,'error':error,
                     'decision':'Raíz encontrada' if abs(fc)<1e-13 else 'Precisión alcanzada' if error<=tol else 'b ← c' if fa*fc<0 else 'a ← c'})
        if abs(fc)<1e-13: motivo='Raíz exacta detectada (precisión numérica).';break
        if error<=tol:motivo='Residuo absoluto |f(c)| ≤ tolerancia.';break
        if fa*fc<0: b,fb=c,fc
        else: a,fa=c,fc
    else: motivo='Límite de iteraciones alcanzado.'
    return {'raiz':c,'filas':rows,'iteraciones':len(rows),'residuo':abs(fc),'cota':cota,
            'motivo':motivo,'a_inicial':initial_a,'b_inicial':initial_b}


def regla_falsa(f: Funcion, a, b, tol=0.0001, max_it=200):
    """Regula Falsi clásico: interpolación lineal con intervalo acotado.

    La tolerancia se aplica al residuo absoluto |f(Xr)|, igual que en
    bisección. Se conservan valores completos durante las iteraciones.
    """
    a = numero(a, 'a')
    b = numero(b, 'b')
    tol = numero(tol, 'Precisión', 1e-12, 1.0)
    if a >= b:
        raise EntradaInvalida('El límite a debe ser menor que b.')

    fa, fb = f.en(a), f.en(b)
    if fa is None or fb is None:
        raise EntradaInvalida('La función no está definida en uno de los extremos.')
    _validar_continuidad(f,a,b)

    inicio_a, inicio_b = a, b
    filas = []
    if abs(fa) < 1e-13:
        return {'raiz': a, 'filas': filas, 'iteraciones': 0, 'residuo': abs(fa),
                'motivo': 'El extremo a ya es una raíz.', 'a_inicial': a,
                'b_inicial': b, 'convergencia': True}
    if abs(fb) < 1e-13:
        return {'raiz': b, 'filas': filas, 'iteraciones': 0, 'residuo': abs(fb),
                'motivo': 'El extremo b ya es una raíz.', 'a_inicial': a,
                'b_inicial': b, 'convergencia': True}
    if (fa > 0) == (fb > 0):
        raise EntradaInvalida('El intervalo no encierra un cambio de signo: f(a) y f(b) deben tener signos contrarios.')

    converge = False
    xr, fxr = a, fa
    for i in range(1, max_it + 1):
        denominador = fb - fa
        if denominador == 0 or not math.isfinite(denominador):
            motivo = 'No se puede calcular la secante: diferencia entre f(a) y f(b) inválida.'
            break
        # Equivalente a Xr = b - f(b)*(a-b)/(f(a)-f(b)).
        xr = a - fa * ((b - a) / denominador)
        if not math.isfinite(xr) or not a <= xr <= b:
            motivo = 'La interpolación produjo un valor fuera del intervalo.'
            break
        # Con aritmética finita un extremo puede dejar de moverse.
        if xr == a or xr == b:
            fxr = f.en(xr)
            if fxr is None:
                motivo = 'La función no está definida en la nueva aproximación.'
            else:
                motivo = ('Precisión alcanzada.' if abs(fxr) <= tol else
                          'Estancamiento numérico: la aproximación coincide con un extremo y no se reduce el residuo.')
                converge = abs(fxr) <= tol
            break
        fxr = f.en(xr)
        if fxr is None:
            raise EntradaInvalida('La función dejó de estar definida dentro del intervalo.')

        error = abs(fxr)
        es_raiz = error < 1e-13
        converge = error <= tol
        decision = ('Raíz encontrada' if es_raiz else
                    'Precisión alcanzada' if converge else
                    'b ← Xr' if (fa > 0) != (fxr > 0) else 'a ← Xr')
        filas.append({'it': i, 'a': a, 'b': b, 'xr': xr,
                      'fa': fa, 'fb': fb, 'fxr': fxr,
                      'error': error, 'decision': decision})
        if es_raiz:
            motivo = 'Raíz exacta detectada (precisión numérica).'
            break
        if converge:
            motivo = 'Residuo absoluto |f(Xr)| ≤ tolerancia.'
            break
        if (fa > 0) != (fxr > 0):
            b, fb = xr, fxr
        else:
            a, fa = xr, fxr
    else:
        motivo = 'Límite de iteraciones alcanzado sin cumplir la tolerancia.'

    return {'raiz': xr, 'filas': filas, 'iteraciones': len(filas),
            'residuo': abs(fxr) if fxr is not None else None,
            'motivo': motivo, 'a_inicial': inicio_a, 'b_inicial': inicio_b,
            'convergencia': converge}




def _residuo_newton_preciso(f: Funcion, punto: float, valor_f: float) -> float:
    """Calcula el residuo sin ocultar cancelaciones de los float ordinarios.

    El paso de Newton continúa usando los mismos valores de doble precisión.
    Solo cuando |f(x)| es muy pequeño reevaluamos la expresión simbólica
    con 50 dígitos, tomando el valor binario REAL de x (sin inventar cifras
    ni redondear la aproximación que llegó al motor).

    Si la función es exactamente cero en ese punto, el resultado correcto
    sigue siendo 0. La interfaz presenta ese caso con texto descriptivo.
    """
    residuo = abs(valor_f)
    if residuo >= 1e-6:
        return residuo
    try:
        expresion_en_punto = f.expr.subs(X, sp.Rational(punto))
        # SymPy puede representar un cero exacto como 0.e-159 al usar
        # evalf; detectarlo ANTES evita fabricar un residuo positivo.
        if expresion_en_punto.is_zero is True:
            return 0.0
        evaluacion = expresion_en_punto.evalf(50)
        if evaluacion.is_real is True and evaluacion.is_finite is True:
            preciso = abs(float(evaluacion))
            if math.isfinite(preciso):
                return preciso
    except (ArithmeticError, TypeError, ValueError, OverflowError):
        pass
    return residuo


def validar_max_iteraciones(valor, limite=1000):
    """Máximo configurable para los métodos abiertos: entero entre 1 y 1000."""
    if isinstance(valor, bool):
        raise EntradaInvalida('El máximo de iteraciones debe ser un número entero.')
    try:
        n = int(str(valor).strip())
    except (ValueError, TypeError, OverflowError):
        raise EntradaInvalida('El máximo de iteraciones debe ser un número entero.')
    if n < 1 or n > limite:
        raise EntradaInvalida(f'El máximo de iteraciones debe estar entre 1 y {limite}.')
    return n


def newton_raphson(f: Funcion, x0, tol=0.0001, max_it=100):
    """Newton-Raphson clásico con criterios dobles de parada.

    El algoritmo está implementado directamente aquí; SymPy solo obtiene la
    derivada analítica. No se exige un intervalo ni se fuerza una raíz elegida.
    Se evalúan |f(x_{n+1})| y |x_{n+1}-x_n| sin redondear los cálculos.
    """
    x = numero(x0, 'Valor inicial x₀')
    tol = numero(tol, 'Precisión', 1e-12, 1.0)
    max_it = validar_max_iteraciones(max_it)
    expresion_derivada = sp.diff(f.expr, X)
    try:
        evaluador_derivada = sp.lambdify(X, expresion_derivada,
                                         modules=[{'Abs': abs}, 'numpy'])
    except Exception as exc:
        raise EntradaInvalida('No fue posible calcular la derivada de esta función.') from exc
    derivada = Funcion(str(expresion_derivada), expresion_derivada, evaluador_derivada)
    filas = []
    fx = f.en(x)
    if fx is None:
        raise EntradaInvalida('La función no está definida en el punto inicial x₀.')
    residuo = _residuo_newton_preciso(f, x, fx)
    if residuo <= 1e-13:
        return {'raiz': x, 'filas': [], 'iteraciones': 0, 'residuo': residuo,
                'cambio': 0.0, 'motivo': 'El punto inicial ya es una raíz (precisión numérica).',
                'convergencia': True, 'x0_inicial': x,
                'derivada': str(expresion_derivada),
                'derivada_latex': sp.latex(expresion_derivada)}

    convergencia = False
    cambio = None
    motivo = 'Límite de iteraciones alcanzado sin cumplir ambos criterios.'
    for i in range(1, max_it + 1):
        dfx = derivada.en(x)
        if dfx is None or abs(dfx) <= 1e-12:
            motivo = ('Derivada nula, muy pequeña o indefinida: Newton-Raphson '
                      'no puede continuar desde esta aproximación.')
            if not filas:
                raise EntradaInvalida(motivo + ' Prueba otro valor inicial x₀.')
            break
        siguiente = x - fx / dfx
        if not math.isfinite(siguiente) or abs(siguiente) > 1e5:
            motivo = 'Las iteraciones se alejaron del rango numérico permitido. Prueba otro x₀.'
            if not filas:
                raise EntradaInvalida(motivo)
            break
        fsiguiente = f.en(siguiente)
        if fsiguiente is None:
            motivo = 'La siguiente aproximación está fuera del dominio de la función.'
            if not filas:
                raise EntradaInvalida(motivo)
            break
        cambio = abs(siguiente - x)
        residuo = _residuo_newton_preciso(f, siguiente, fsiguiente)
        filas.append({'it': i, 'xn': x, 'fxn': fx, 'dfxn': dfx,
                      'xnext': siguiente, 'fxnext': fsiguiente,
                      'residuo': residuo, 'cambio': cambio})
        x, fx = siguiente, fsiguiente
        if residuo <= tol and cambio <= tol:
            convergencia = True
            motivo = 'Residuo |f(xₙ₊₁)| y cambio |xₙ₊₁ − xₙ| ≤ tolerancia.'
            break
        if cambio == 0:
            motivo = ('Estancamiento numérico: la aproximación no cambia, '
                      'pero el residuo todavía supera la precisión solicitada.')
            break
    return {'raiz': x, 'filas': filas, 'iteraciones': len(filas),
            'residuo': residuo, 'cambio': cambio,
            'motivo': motivo, 'convergencia': convergencia,
            'x0_inicial': numero(x0, 'Valor inicial x₀'),
            'derivada': str(expresion_derivada),
            'derivada_latex': sp.latex(expresion_derivada)}


def secante(f: Funcion, x0, x1, tol=0.0001, max_it=100):
    """Método abierto de la secante (sin intervalo obligatorio ni derivadas).

    Cada fila aplica una vez la fórmula usando x_(n-1), x_n y produce x_(n+1).
    Al igual que en Newton, converge solo cuando el residuo EN EL NUEVO PUNTO
    y el cambio entre las últimas aproximaciones cumplen la tolerancia.
    """
    anterior = numero(x0, 'Valor inicial x₀')
    actual = numero(x1, 'Valor inicial x₁')
    tol = numero(tol, 'Precisión', 1e-12, 1.0)
    max_it = validar_max_iteraciones(max_it)
    if anterior == actual:
        raise EntradaInvalida('Los dos valores iniciales deben ser distintos: x₀ ≠ x₁.')
    f_anterior, f_actual = f.en(anterior), f.en(actual)
    if f_anterior is None or f_actual is None:
        raise EntradaInvalida('La función no está definida en uno de los puntos iniciales.')

    # Si uno de los valores ingresados ya es una raíz, no se inventan pasos.
    for punto,valor in ((actual, f_actual), (anterior, f_anterior)):
        residuo_inicial = _residuo_newton_preciso(f, punto, valor)
        if residuo_inicial <= 1e-13:
            return {'raiz': punto, 'filas': [], 'iteraciones': 0,
                    'residuo': residuo_inicial, 'cambio': None,
                    'motivo': 'Uno de los puntos iniciales ya es una raíz (precisión numérica).',
                    'convergencia': True, 'x0_inicial': anterior, 'x1_inicial': actual}

    filas = []
    convergencia = False
    residuo = _residuo_newton_preciso(f, actual, f_actual)
    cambio = None
    motivo = 'Límite de iteraciones alcanzado sin cumplir ambos criterios.'
    for i in range(1, max_it + 1):
        denominador = f_actual - f_anterior
        if denominador == 0 or not math.isfinite(denominador):
            motivo = ('No se puede continuar: f(xₙ) y f(xₙ₋₁) son iguales '
                      'y la fórmula de la secante dividiría entre cero.')
            if not filas:
                raise EntradaInvalida(motivo + ' Prueba otros valores iniciales.')
            break
        # x_(n+1) = x_n - f(x_n)*(x_n-x_(n-1))/(f(x_n)-f(x_(n-1)))
        siguiente = actual - f_actual * ((actual - anterior) / denominador)
        if not math.isfinite(siguiente) or abs(siguiente) > 1e5:
            motivo = 'Las aproximaciones salieron del rango numérico permitido. Prueba otros puntos iniciales.'
            if not filas:
                raise EntradaInvalida(motivo)
            break
        f_siguiente = f.en(siguiente)
        if f_siguiente is None:
            motivo = 'La siguiente aproximación está fuera del dominio de la función.'
            if not filas:
                raise EntradaInvalida(motivo)
            break

        cambio = abs(siguiente - actual)
        residuo = _residuo_newton_preciso(f, siguiente, f_siguiente)
        filas.append({'it': i, 'xprev': anterior, 'xn': actual,
                      'fxprev': f_anterior, 'fxn': f_actual, 'xnext': siguiente,
                      'fxnext': f_siguiente, 'residuo': residuo, 'cambio': cambio})
        anterior, f_anterior = actual, f_actual
        actual, f_actual = siguiente, f_siguiente
        if residuo <= tol and cambio <= tol:
            convergencia = True
            motivo = 'Residuo |f(xₙ₊₁)| y cambio |xₙ₊₁ − xₙ| ≤ tolerancia.'
            break
        if cambio == 0:
            motivo = ('Estancamiento numérico: la aproximación no cambia, '
                      'pero el residuo todavía supera la precisión solicitada.')
            break
    return {'raiz': actual, 'filas': filas, 'iteraciones': len(filas),
            'residuo': residuo, 'cambio': cambio, 'motivo': motivo,
            'convergencia': convergencia, 'x0_inicial': numero(x0, 'x₀'),
            'x1_inicial': numero(x1, 'x₁')}


def datos_grafico(f:Funcion, minimo=-10,maximo=10,puntos=1400):
    minimo=numero(minimo,'Mínimo de X',-1e5,1e5)
    maximo=numero(maximo,'Máximo de X',-1e5,1e5)
    if minimo>=maximo:raise EntradaInvalida('El mínimo del rango debe ser menor que el máximo.')
    xs=np.linspace(minimo,maximo,puntos)
    ys=[]
    for x in xs:
        val=f.en(float(x));ys.append(val)
    # Ignoramos valores no finitos o enormemente grandes: no unir saltos por polos.
    finite=[abs(y) for y in ys if y is not None]
    if finite:
        scale=float(np.percentile(finite,90))
        cap=max(20.,scale*12)
    else: cap=20.
    ys=[None if y is None or abs(y)>cap else y for y in ys]
    return {'x':xs.tolist(),'y':ys,'min':minimo,'max':maximo}


def candidatos(f:Funcion, minimo=-10, maximo=10, muestras=2401, limite=70):
    inicio=numero(minimo,'Mínimo de X');final=numero(maximo,'Máximo de X')
    if inicio>=final:raise EntradaInvalida('El rango de búsqueda no es válido.')
    xs=np.linspace(inicio,final,muestras)
    ys=[f.en(float(v)) for v in xs]
    cand=[]
    def push(a,b,aprox,exact=False):
        if cand and abs(aprox-cand[-1]['estimado'])<abs(xs[1]-xs[0])*1.25:
            if exact: cand[-1]={'a':a,'b':b,'estimado':aprox,'exacta':True}
            return
        if len(cand)<limite:cand.append({'a':a,'b':b,'estimado':aprox,'exacta':exact})
    for i in range(len(xs)-1):
        x1,x2=float(xs[i]),float(xs[i+1]);y1,y2=ys[i],ys[i+1]
        if y1 is None or y2 is None:continue
        if abs(y1)<1e-10:
            push(x1,x1,x1,True)
            continue
        if y1*y2<0:
            # Prevenir falsos positivos por discontinuidades.
            if not f.continuidad(x1,x2): continue
            push(x1,x2,(x1+x2)/2)
    if ys[-1] is not None and abs(ys[-1])<1e-10:
        push(float(xs[-1]),float(xs[-1]),float(xs[-1]),True)
    def etiqueta(i):
        s='';i+=1
        while i:i,r=divmod(i-1,26);s=chr(65+r)+s
        return s
    for idx,r in enumerate(cand):
        r['etiqueta']=etiqueta(idx)
        # Proponer intervalos cómodos (~0.4) sin sobrepasar otras raíces vecinas.
        if not r['exacta']:
            nearest = min((abs(r['estimado']-other['estimado']) for j,other in enumerate(cand) if j!=idx),default=math.inf)
            if nearest > 0.48:
                aa=round(r['estimado']-0.2,1)
                bb=round(r['estimado']+0.2,1)
                if inicio<=aa<bb<=final:
                    fa=f.en(aa);fb=f.en(bb)
                    if fa is not None and fb is not None and (fa*fb<0 or abs(fa)<1e-13 or abs(fb)<1e-13) and f.continuidad(aa,bb):
                        r['a'],r['b']=aa,bb
    return cand
