"""Modelos paramétricos con sus unidades, balances y restricciones físicas."""
from __future__ import annotations

import sympy as sp

from edo_entrada import Ecuacion, numero
from edo_nucleo import C, D, X, Y, Curve, EntradaInvalida, Report, eq, clean, record_solutions
from edo_orden_superior import higher_order, oscillator_checks
from edo_primer_orden import factor_lineal


SOURCE = 'Aplicaciones y modelos de EDOS · guía de Marvin Herrera Vivas'
SECOND_SOURCE = 'Ecuaciones Diferenciales, Ramírez · aplicaciones mecánicas de orden superior'


def data(payload, key, label, *, positive=False, nonnegative=False):
    try:
        val = numero(payload.get(key, ''))
    except EntradaInvalida as error:
        raise EntradaInvalida(f'{label}. {error}') from error
    if (positive and val.is_positive is not True) or (nonnegative and val.is_nonnegative is not True):
        limit = 'mayor que cero' if positive else 'mayor o igual que cero'
        raise EntradaInvalida(f'El valor de {label.lower()} debe ser {limit}.')
    return val


def model(left, right, yname, initial, label, source=SOURCE):
    equation = Ecuacion(left, right, 't', yname, (),
                        {(i, sp.S.Zero): val for i, val in enumerate(initial)}, False)
    report = Report(equation, label, source, interval=(0, None), axes=('Tiempo t', label))
    return equation, report


def population(payload, logistic):
    n0 = data(payload, 'n0', 'Población inicial', nonnegative=True)
    k = data(payload, 'k', 'Tasa por unidad de tiempo', positive=logistic)
    capacity = data(payload, 'capacity', 'Capacidad de carga', positive=True) if logistic else None
    f = k*Y*(1-Y/capacity) if logistic else k*Y
    _, report = model(D[1], f, 'N', [n0],
                      'Crecimiento logístico' if logistic else 'Crecimiento o decrecimiento exponencial')
    report.axes = ('Tiempo t', 'Población N(t)')
    report.step('Plantear el modelo poblacional',
                'La población cambia a una tasa proporcional a su tamaño y a la fracción de capacidad disponible.' if logistic
                else 'La rapidez de cambio es proporcional a la población presente, con tasa constante.',
                eq(D[1], f), eq(sp.Symbol('N₀'), n0))
    if logistic and n0 in (0, capacity):
        report.step('Identificar el equilibrio', 'La tasa de cambio se anula para la población inicial. La población permanece constante.',
                    eq(Y, n0))
        curve = Curve(n0)
    elif logistic:
        report.step('Separar y descomponer en fracciones parciales', 'Aísla los términos con N e integra sus dos fracciones simples.',
                    eq(1/(Y*(1-Y/capacity)), 1/Y+1/(capacity-Y)),
                    eq(sp.log(sp.Abs(Y/(capacity-Y))), k*X+sp.Symbol('K')))
        report.step('Despejar el modelo general',
                    'Absorbe el signo de la relación en una constante y despeja la población.',
                    eq(Y, capacity/(1+C[0]*sp.exp(-k*X))))
        curve = Curve(capacity/(1+C[0]*sp.exp(-k*X)), label='Población')
    else:
        report.step('Integrar el modelo', 'El factor integrante o la separación de variables dan el modelo exponencial. La fórmula también incluye el equilibrio cero.',
                    eq(Y, C[0]*sp.exp(k*X)))
        curve = Curve(C[0]*sp.exp(k*X), label='Población')
    report.span = (0, min(100.0, 5/abs(float(k))) if k else 10)
    record_solutions(report, [curve])
    return report


def cooling(payload):
    ambient = data(payload, 'ambient', 'Temperatura ambiente')
    initial = data(payload, 'initial', 'Temperatura inicial')
    time = data(payload, 'time', 'Tiempo de la medición', positive=True)
    measured = data(payload, 'measured', 'Temperatura medida')
    difference = initial-ambient
    if difference == 0:
        if measured != ambient:
            raise EntradaInvalida('Con temperatura inicial igual a la ambiente, el modelo exige que la medición sea igual a la ambiente.')
        _, report = model(D[1], -sp.Symbol('k', positive=True)*(Y-ambient), 'T', [initial],
                          'Ley de enfriamiento de Newton')
        report.step('Identificar el equilibrio térmico', 'La temperatura inicia en la del ambiente y permanece allí. En este caso no se puede estimar k.',
                    eq(Y, ambient))
        report.span = (0, float(time)*2)
        record_solutions(report, [Curve(ambient)])
    else:
        ratio = clean((measured-ambient)/difference)
        if not 0 < ratio < 1:
            raise EntradaInvalida('La medición debe estar estrictamente entre la temperatura inicial y la del ambiente.')
        k = -sp.log(ratio)/time
        _, report = model(D[1], -k*(Y-ambient), 'T', [initial], 'Ley de enfriamiento de Newton')
        report.step('Modelar la diferencia de temperatura', 'Con ambiente constante, la diferencia de temperatura decae a una tasa proporcional a sí misma.',
                    eq(D[1], -sp.Symbol('k')*(Y-ambient)), eq(Y, ambient+C[0]*sp.exp(-sp.Symbol('k')*X)))
        report.step('Calibrar k con la medición', 'La condición de t = 0 da la diferencia inicial. Divide la diferencia medida entre ella y toma el logaritmo para hallar k.',
                    eq(sp.Symbol('k'), -sp.log(ratio)/time), k.evalf(8))
        report.span = (0, float(time)*2)
        record_solutions(report, [Curve(ambient+C[0]*sp.exp(-k*X))])
        actual = clean((ambient+difference*sp.exp(-k*X)).subs(X, time))
        report.check('Comprobar la medición', 'La temperatura calculada coincide con la medida en el tiempo indicado.',
                     eq(sp.Symbol(f'T({time})'), actual), eq(actual-measured, 0))
    report.axes = ('Tiempo t', 'Temperatura T(t)')
    return report


def mixing(payload):
    vol0 = data(payload, 'vol', 'Volumen inicial', positive=True)
    q0 = data(payload, 'amount', 'Cantidad inicial de soluto', nonnegative=True)
    cin = data(payload, 'cin', 'Concentración de entrada', nonnegative=True)
    rin = data(payload, 'rin', 'Caudal de entrada', nonnegative=True)
    rout = data(payload, 'rout', 'Caudal de salida', nonnegative=True)
    volume = vol0+(rin-rout)*X
    supply = rin*cin
    eqn, report = model(D[1]+(rout/volume)*Y, supply, 'Q', [q0], 'Mezcla en un tanque')
    report.axes = ('Tiempo t', 'Cantidad de soluto Q(t)')
    stop = vol0/(rout-rin) if rout > rin else None
    report.interval = 0, stop
    timescale = float(vol0 / max(rin, rout)) if max(rin, rout) else 10
    report.span = (0, float(stop) if stop is not None else 4*timescale)
    report.step('Calcular el volumen y las tasas de soluto',
                'Supón que la mezcla es uniforme. La entrada lleva su propia concentración y la concentración de salida coincide con la del tanque.',
                eq(sp.Symbol('V'), volume), eq(sp.Symbol('entrada'), supply),
                eq(sp.Symbol('salida'), rout*Y/volume))
    report.step('Plantear el balance de materia', 'La rapidez de acumulación es entrada menos salida.',
                eq(D[1], supply-rout*Y/volume))
    if stop is not None:
        report.notes.append(f'El tanque se vacía en t = {stop}. El modelo se usa antes de ese instante.')
    elif rin > rout:
        report.notes.append('Con volumen creciente, la curva es válida mientras el tanque no se desborde.')
    record_solutions(report, factor_lineal(eqn, report))
    return report


def oscillator(payload):
    mass = data(payload, 'mass', 'Masa', positive=True)
    damping = data(payload, 'damping', 'Amortiguamiento', nonnegative=True)
    stiffness = data(payload, 'stiffness', 'Rigidez', positive=True)
    initial = data(payload, 'initial', 'Desplazamiento inicial')
    velocity = data(payload, 'velocity', 'Velocidad inicial')
    amplitude = data(payload, 'amplitude', 'Amplitud de fuerza')
    frequency = data(payload, 'frequency', 'Frecuencia angular', nonnegative=True)
    force = amplitude*sp.cos(frequency*X)
    e, report = model(mass*D[2]+damping*D[1]+stiffness*Y, force, 'y', [initial, velocity],
                      'Sistema masa–resorte', SECOND_SOURCE)
    report.axes = ('Tiempo t (s)', 'Desplazamiento (m)')
    oscillator_checks(report, mass, damping, stiffness, force)
    method = 'caracteristica' if force == 0 else 'indeterminados'
    _, curves = higher_order(e, report, method, '')
    record_solutions(report, curves)
    report.span = (0, min(100.0, float(6*sp.pi/sp.sqrt(stiffness/mass))))
    return report


def torricelli(payload):
    tank = data(payload, 'tank', 'Área transversal del tanque', positive=True)
    outlet = data(payload, 'outlet', 'Área del orificio', positive=True)
    h0 = data(payload, 'height', 'Altura inicial del agua', positive=True)
    gravity = data(payload, 'gravity', 'Gravedad', positive=True)
    if outlet >= tank:
        raise EntradaInvalida('El área del orificio debe ser menor que el área del tanque.')
    rate = outlet*sp.sqrt(2*gravity)/tank
    stop = clean(2*sp.sqrt(h0)/rate)
    _, report = model(D[1], -rate*sp.sqrt(Y), 'h', [h0], 'Vaciado ideal · ley de Torricelli',
                      'Aplicaciones de EDOS · guía de Marvin Herrera Vivas')
    report.axes = ('Tiempo t (s)', 'Altura del agua h(t) (m)')
    report.interval = 0, stop
    report.span = 0, float(stop)
    report.facts.append(('Tiempo de vaciado', f'{float(stop):.5g} s'))
    report.step('Relacionar la altura con el caudal',
                'Para un tanque de sección constante, el volumen cambia a razón de su área transversal por la derivada de la altura. El caudal de salida es el área del orificio por la velocidad ideal.',
                eq(sp.Symbol('v'), sp.sqrt(2*gravity*Y)), eq(tank*D[1], -outlet*sp.sqrt(2*gravity*Y)))
    level = sp.sqrt(h0)-rate*X/2
    report.step('Separar e integrar mientras haya agua',
                'Con una altura positiva, separa los términos con h y t. Fija la constante con la altura inicial y mantén la raíz no negativa al elevar al cuadrado.',
                eq(2*sp.sqrt(Y), -rate*X+2*sp.sqrt(h0)), eq(Y, level**2))
    report.step('Calcular el instante de vaciado', 'La raíz de la altura calculada se anula en este tiempo.',
                eq(sp.Symbol('t_v'), stop))
    report.notes.append('La curva del modelo de descarga se muestra desde la apertura del orificio hasta el vaciado.')
    record_solutions(report, [Curve(level**2, guards=(level >= 0,))])
    return report


def interest(payload):
    initial = data(payload, 'balance', 'Capital inicial', nonnegative=True)
    rate = data(payload, 'rate', 'Tasa de interés por unidad de tiempo', nonnegative=True)
    deposit = data(payload, 'deposit', 'Aporte neto por unidad de tiempo')
    horizon = data(payload, 'horizon', 'Tiempo a evaluar', positive=True)
    e, report = model(D[1]-rate*Y, deposit, 'A', [initial], 'Capitalización continua',
                      'Aplicaciones de EDOS · guía de Marvin Herrera Vivas')
    report.axes = ('Tiempo t', 'Saldo A(t)')
    report.span = 0, float(horizon)
    report.step('Plantear la variación del saldo', 'El interés instantáneo es proporcional al saldo. Un flujo de aportes o pagos constante se suma con su signo.',
                eq(D[1], rate*Y+deposit), eq(sp.Symbol('A₀'), initial))
    record_solutions(report, factor_lineal(e, report))
    if report.curves:
        value = clean(report.curves[0].expr.subs(X, horizon))
        report.check('Evaluar el saldo al tiempo indicado',
                     'Sustituye el tiempo en la solución obtenida con el capital inicial y el flujo neto.',
                     eq(sp.Symbol(f'A({horizon})'), value), value.evalf(8))
    return report


def circuit(payload, second=False):
    resistance = data(payload, 'resistance', 'Resistencia', nonnegative=True)
    inductance = data(payload, 'inductance', 'Inductancia', positive=True)
    voltage = data(payload, 'voltage', 'Voltaje constante')
    current0 = data(payload, 'current', 'Corriente inicial')
    if second:
        capacity = data(payload, 'capacitance', 'Capacitancia', positive=True)
        charge0 = data(payload, 'charge', 'Carga inicial')
        e, report = model(inductance*D[2]+resistance*D[1]+Y/capacity, voltage, 'q',
                          [charge0, current0], 'Circuito RLC en serie', SECOND_SOURCE.replace('mecánicas de orden superior', 'de orden superior'))
        report.axes = ('Tiempo t (s)', 'Carga q(t) (C)')
        report.step('Aplicar la ley de voltajes de Kirchhoff',
                    'La corriente es la derivada de la carga. Expresa en términos de q las caídas de voltaje del inductor, el resistor y el capacitor.',
                    eq(sp.Symbol('I'), D[1]), eq(e.left, e.right))
        _, curves = higher_order(e, report, 'indeterminados' if voltage else 'caracteristica', '')
        report.span = 0, min(100.0, float(6*sp.pi*sp.sqrt(inductance*capacity)))
    else:
        e, report = model(inductance*D[1]+resistance*Y, voltage, 'I', [current0], 'Circuito RL en serie')
        report.axes = ('Tiempo t (s)', 'Corriente I(t) (A)')
        report.step('Aplicar la ley de voltajes de Kirchhoff',
                    'Suma la caída en el resistor y la caída en el inductor e iguala al voltaje de la fuente.',
                    eq(e.left, e.right))
        report.span = 0, min(100.0, float(5*inductance/resistance)) if resistance else 10
        curves = factor_lineal(e, report)
    record_solutions(report, curves)
    return report


MODELS = {
    'exponencial': lambda data: population(data, False),
    'logistico': lambda data: population(data, True),
    'enfriamiento': cooling,
    'mezcla': mixing,
    'resorte': oscillator,
    'torricelli': torricelli,
    'interes': interest,
    'circuito_rl': circuit,
    'circuito_rlc': lambda data: circuit(data, second=True),
}
