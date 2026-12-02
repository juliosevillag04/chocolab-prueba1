"""Punto de entrada HTTP. Cada ejercicio simbólico tiene un tiempo máximo."""
import json
from pathlib import Path
import subprocess
import sys

from flask import Blueprint, current_app, jsonify, request

av_api = Blueprint('av_api', __name__)
WORKER = Path(__file__).with_name('av_resolver.py')


@av_api.post('/api/av/calcular')
def calcular():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(ok=False, error='Envía los datos del ejercicio.'), 400
    try:
        completed = subprocess.run(
            [sys.executable, str(WORKER)], input=json.dumps(body), text=True,
            encoding='utf-8', capture_output=True, timeout=24, check=True,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
        data = json.loads(completed.stdout)
        return jsonify(data), 200 if data['ok'] else 400
    except subprocess.TimeoutExpired:
        return jsonify(ok=False, error='El cálculo excedió el tiempo disponible. Simplifica las expresiones o divide el ejercicio en partes.'), 422
    except (OSError, subprocess.CalledProcessError, ValueError) as exc:
        current_app.logger.error('Error en Análisis Vectorial: %s', getattr(exc, 'stderr', None) or exc)
        return jsonify(ok=False, error='Hubo un problema interno al calcular el ejercicio.'), 500
