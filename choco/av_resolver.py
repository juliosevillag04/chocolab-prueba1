"""Despacho de ejercicios de Análisis Vectorial para la API y las pruebas."""
import json
import sys

from av_diferencial import cadena, directional, higher_partials, lagrange, mult_limit, stationary, tangent
from av_integrales import gauss, gravity, green, line_integral, multiple, stokes, surface_integral, vector_field
from av_nucleo import EntradaInvalida, Inputs
from av_vectores import (
    arco, cruz, desplazamiento, plano, posicion, proyeccion, recta, vector_basico,
    vector_derivada, vector_integral, vector_limite, vector_operaciones,
)

OPERATIONS = {
    'vectores': vector_basico, 'desplazamiento': desplazamiento, 'proyeccion': proyeccion,
    'cruz': cruz, 'recta': recta, 'plano': plano, 'posicion': posicion,
    'vector_ops': vector_operaciones, 'vector_limite': vector_limite,
    'vector_derivada': vector_derivada, 'vector_integral': vector_integral, 'arco': arco,
    'mult_limite': mult_limit, 'parciales': higher_partials, 'cadena': cadena,
    'direccional': directional, 'tangente': tangent, 'criticos': stationary,
    'lagrange': lagrange, 'multiple': multiple,
    'campo': vector_field, 'gravedad': gravity, 'linea': line_integral, 'green': green,
    'superficie': surface_integral, 'stokes': stokes, 'gauss': gauss,
}


def resolver(data):
    operation = data.get('operation')
    if not isinstance(operation,str) or operation not in OPERATIONS:
        raise EntradaInvalida('Selecciona un ejercicio de Análisis Vectorial.')
    return OPERATIONS[operation](Inputs(data)).data()


if __name__ == '__main__':
    try:
        data = resolver(json.load(sys.stdin))
    except (EntradaInvalida, NotImplementedError, ValueError, TypeError, RecursionError) as exc:
        data = {'ok':False,'error': str(exc) if isinstance(exc,EntradaInvalida) else
                'No se pudo resolver simbólicamente con estas entradas. Revisa las variables, el dominio y los datos del ejercicio.'}
    sys.stdout.reconfigure(encoding='utf-8')
    print(json.dumps(data,ensure_ascii=False,allow_nan=False))
