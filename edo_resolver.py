"""Enruta el ejercicio y convierte el procedimiento a datos para la interfaz."""
from __future__ import annotations

import json
import sys

import sympy as sp
from sympy.printing.mathml import MathMLPresentationPrinter

from edo_entrada import C, D, X, Y, EntradaInvalida, leer_ecuacion, numero
from edo_grafica import graph
from edo_modelos import MODELS
from edo_no_lineales import solve_slope_form
from edo_nucleo import Report, classify, eq, verify, record_solutions
from edo_orden_superior import higher_order, qualitative
from edo_primer_orden import direct, first_order

INTRO = 'Guía 1 de EDO, Marvin Herrera Vivas · Matemáticas 5, Joel Ibarra'
FIRST = 'Matemáticas 5, Joel Ibarra · Ecuaciones Diferenciales, Ramírez'
HIGHER = 'EDO de orden Superior, cap. 4 · Ecuaciones Diferenciales, Ramírez'
NONLINEAR = 'EDOS no Lineal de Ricatti -Clairaut · apartados de Lagrange y Clairaut'
COEFF = 'EDO de segundo orden — coeficientes indeterminados · EDO de orden Superior, cap. 4'
METHODS = {
    'directa': ('Integración directa', INTRO),
    'separable': ('Separación de variables', FIRST),
    'lineal': ('Ecuación lineal · factor integrante', FIRST),
    'exacta': ('Ecuación exacta', FIRST),
    'factor_especial': ('Factor integrante especial', FIRST),
    'homogenea': ('Sustitución homogénea', FIRST),
    'bernoulli': ('Ecuación de Bernoulli', FIRST),
    'afin': ('Sustitución para coeficientes lineales', FIRST),
    'clairaut': ('Ecuación de Clairaut', NONLINEAR),
    'lagrange': ('Ecuación de Lagrange', NONLINEAR),
    'caracteristica': ('Raíces del polinomio característico', HIGHER),
    'indeterminados': ('Coeficientes indeterminados', COEFF),
    'variacion': ('Variación de parámetros', HIGHER),
    'cauchy': ('Ecuación de Cauchy–Euler', HIGHER),
    'reduccion': ('Reducción de orden', HIGHER),
    'anulador': ('Método del anulador', HIGHER),
}
GROUPS = {
    'fundamentos': {'clasificar', 'comprobar', 'directa'},
    'primer': {'auto', 'directa', 'separable', 'lineal', 'exacta', 'factor_especial',
               'homogenea', 'bernoulli', 'afin', 'clairaut', 'lagrange'},
    'segundo': {'auto', 'caracteristica', 'indeterminados', 'variacion', 'cauchy', 'reduccion', 'cualitativo'},
    'superior': {'auto', 'caracteristica', 'indeterminados', 'anulador', 'variacion'},
}


def exercise(body):
    group, method = body.get('group'), body.get('method')
    if not isinstance(group, str) or not isinstance(method, str):
        raise EntradaInvalida('Selecciona una sección y un método de EDO.')
    if group == 'modelos':
        if method not in MODELS:
            raise EntradaInvalida('Selecciona un modelo de la lista.')
        return MODELS[method](body)
    if method not in GROUPS.get(group, ()):
        raise EntradaInvalida('Selecciona un método disponible para esta sección.')
    e = leer_ecuacion(body.get('equation', ''), body.get('conditions', ''))
    if (group == 'primer' and e.order != 1 or group == 'segundo' and e.order != 2
            or group == 'superior' and e.order < 3):
        orders = {'primer': 'de orden 1', 'segundo': 'de orden 2', 'superior': 'de orden 3 a 8'}
        raise EntradaInvalida(f'Esta sección admite ecuaciones {orders[group]}. La ecuación ingresada es de orden {e.order}.')
    report = Report(e, 'Clasificación de una EDO', INTRO)
    classify(e, report, include_existence=method != 'cualitativo')
    if method == 'clasificar':
        return report
    if method == 'comprobar':
        report.title = 'Comprobación de una solución'
        verify(e, report, body.get('known', ''))
        return report
    if method == 'cualitativo':
        report.title, report.source = 'Análisis cualitativo de segundo orden', HIGHER
        qualitative(e, report)
        return report
    if method == 'directa':
        solved = (method, direct(e, report))
    elif group == 'primer':
        if method in ('clairaut', 'lagrange'):
            solved = method, solve_slope_form(e, report, method)
        else:
            solved = first_order(e, report, method)
            if method == 'auto' and solved is None:
                for option in ('clairaut', 'lagrange'):
                    solution = solve_slope_form(e, report, option)
                    if solution is not None:
                        solved = option, solution
                        break
    else:
        solved = higher_order(e, report, method, body.get('known', ''))
    if solved is None or solved[1] is None:
        report.title = 'Análisis de la ecuación'
        report.supported = False
        if method == 'auto':
            report.notes.append('La ecuación no coincide con las formas que resuelve esta sección. Usa la clasificación para revisar su forma o aporta una solución homogénea conocida cuando corresponda.')
        else:
            report.notes.append(f'La forma de la ecuación no permite aplicar {METHODS[method][0].lower()} con los datos ingresados.')
    else:
        key, curves = solved
        report.title, report.source = METHODS[key]
        record_solutions(report, curves)
    return report


class _EDOMathML(MathMLPresentationPrinter):
    def _print_AppliedUndef(self, expression):
        row = self.dom.createElement('mrow')
        name = self.dom.createElement('mi')
        name.appendChild(self.dom.createTextNode(expression.func.__name__))
        row.appendChild(name)
        row.appendChild(self._paren_comma_separated(*expression.args))
        return row


def _rename(expression, replacements):
    if isinstance(expression, sp.Equality):
        return eq(expression.lhs.xreplace(replacements), expression.rhs.xreplace(replacements))
    if isinstance(expression, sp.Tuple):
        return sp.Tuple(*(_rename(item, replacements) for item in expression.args))
    return expression.xreplace(replacements)


def display(expression, e):
    # Reponer la notación del ejercicio después de operar con símbolos internos.
    x = sp.Symbol(e.xname, real=True)
    y = sp.Symbol(e.yname, real=True)
    function = sp.Function(e.yname)(x)
    base_function = sp.Function('y')(X)
    replacements = {X: x, Y: y, base_function: function,
                    sp.Symbol('dx'): sp.Symbol('d'+e.xname),
                    sp.Symbol('dy'): sp.Symbol('d'+e.yname)}
    replacements.update({D[n]: sp.Derivative(function, (x, n)) for n in range(1, len(D))})
    better = _rename(expression, replacements)
    return {
        'text': sp.sstr(better),
        'mathml': _EDOMathML({'ln_notation': True}).doprint(better),
    }


def step_json(step, equation):
    return {'title': step.title, 'detail': step.detail,
            'math': [display(item, equation) for item in step.math]}


def response(body):
    report = exercise(body)
    e = report.equation
    ranges = body.get('range')
    if ranges is not None:
        if not isinstance(ranges, list) or len(ranges) != 2:
            raise EntradaInvalida('Escribe los dos extremos del intervalo de la gráfica.')
        ranges = tuple(float(numero(v)) for v in ranges)
        if ranges[0] >= ranges[1]:
            raise EntradaInvalida('El extremo inicial de la gráfica debe ser menor que el final.')
    if e.differential:
        dx, dy = sp.symbols('dx dy')
        form = [sp.diff(expr, D[1])*dy+expr.subs(D[1], 0)*dx for expr in (e.left, e.right)]
        original = eq(*form)
    else:
        original = eq(e.left, e.right)
    notes = list(dict.fromkeys(report.notes))
    if any(curve.expr.has(sp.Integral) for curve in report.curves):
        notes.append('La solución conserva una integral definida formalmente por su integrando. La comprobación usa el teorema fundamental del cálculo.')
    if e.restrictions:
        notes.append('Se conservaron las restricciones de la ecuación escrita, incluso si la simplificación canceló algún término.')
    solutions = [
        {'label': c.label, 'formula': display(eq(c.expr, 0) if c.implicit else eq(Y, c.expr), e)}
        for c in report.curves]
    solutions.extend({'label': c.label,
                      'formula': display(sp.Tuple(eq(X, c.x), eq(Y, c.y)), e)}
                     for c in report.parametric)
    return {
        'ok': True, 'title': report.title, 'source': report.source,
        'equation': display(original, e),
        'facts': report.facts, 'notes': notes, 'supported': report.supported,
        'steps': [step_json(step, e) for step in report.steps],
        'checks': [step_json(step, e) for step in report.checks],
        'solutions': solutions,
        'plot': graph(report, ranges)
    }


def run():
    try:
        body = json.load(sys.stdin)
        if not isinstance(body, dict):
            raise EntradaInvalida('Envía los datos del ejercicio.')
        result = response(body)
    except (EntradaInvalida, RecursionError) as error:
        result = {'ok': False, 'error': str(error) if isinstance(error, EntradaInvalida) else
                  'La expresión tiene un nivel de anidamiento demasiado alto.'}
    except (NotImplementedError, sp.PolynomialError, ZeroDivisionError, OverflowError) as error:
        result = {'ok': False, 'error': 'No se pudo completar el cálculo simbólico. Revisa el dominio y el método seleccionado.'}
        print(type(error).__name__, file=sys.stderr)
    json.dump(result, sys.stdout, ensure_ascii=True, allow_nan=False)


if __name__ == '__main__':
    run()
