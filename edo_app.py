"""Entrada de ChocoLab con el módulo EDO para el paquete final(5)."""
from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys

from flask import jsonify, request
from jinja2 import BaseLoader

from app import app


class EDOTemplates(BaseLoader):
    """Incluye el módulo al renderizar las plantillas base de ChocoLab."""

    def __init__(self, loader):
        self.loader = loader

    def get_source(self, env, template):
        source, filename, uptodate = self.loader.get_source(env, template)
        if template == 'index.html':
            source = source.replace('</head>', "{% include 'edo_recursos.html' %}\n</head>", 1)
            source = source.replace('</main>', "{% include 'edo_secciones.html' %}\n</main>", 1)
            source = source.replace('Convierte sistemas numéricos, números romanos y resuelve operaciones.',
                                    'Explora ecuaciones diferenciales, conversiones y números romanos.')
        elif template == 'lab_secciones.html':
            # Añadir la tarjeta en el catálogo Temas complementarios.
            pattern = r'(<section\s+id="view-complementary"[^>]*>.*?)(</div>\s*</section>)'
            source, count = re.subn(pattern, r"\1{% include 'edo_tarjeta.html' %}\n\2",
                                    source, count=1, flags=re.S)
            if count != 1:
                raise RuntimeError('No se encontró el catálogo de Temas complementarios de ChocoLab.')
            source = source.replace('Conversión de bases y numeración romana clásica y extendida, con procedimientos explicados.',
                                    'Resuelve ecuaciones diferenciales, convierte bases y explora la numeración romana.')
        return source, filename, uptodate


# Usar la aplicación, sus rutas y los mismos recursos estáticos.
app.jinja_loader = EDOTemplates(app.jinja_loader)

WORKER = Path(__file__).with_name('edo_resolver.py')


@app.post('/api/edo/calcular')
def calcular_edo():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(ok=False, error='Envía los datos del ejercicio.'), 400
    # Las operaciones simbólicas se ejecutan con un límite de tiempo por solicitud.
    try:
        child = subprocess.run([sys.executable, str(WORKER)],
                               input=json.dumps(body), text=True, encoding='utf-8',
                               capture_output=True, timeout=24, check=True,
                               creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        data = json.loads(child.stdout)
        return jsonify(data), 200 if data.get('ok') else 400
    except subprocess.TimeoutExpired:
        return jsonify(ok=False, error='El cálculo simbólico tardó demasiado. Prueba con una expresión más sencilla o divide el ejercicio en etapas.'), 422
    except (OSError, subprocess.CalledProcessError, json.JSONDecodeError) as exc:
        app.logger.error('Error al calcular EDO: %s', getattr(exc, 'stderr', None) or exc)
        return jsonify(ok=False, error='Ocurrió un error al calcular la EDO.'), 500


if __name__ == '__main__':
    from threading import Timer
    import webbrowser

    url = 'http://127.0.0.1:5000'
    print(f'\nCHOCOLAB · EDO | Abre {url} en tu navegador\n')
    Timer(1.5, lambda: webbrowser.open(url)).start()
    app.run(host='127.0.0.1', port=5000, debug=False)
