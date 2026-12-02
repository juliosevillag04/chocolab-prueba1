"""Entrada de ChocoLab para el lanzador de Windows."""
from app import app


if __name__ == '__main__':
    from threading import Timer
    import webbrowser

    url = 'http://127.0.0.1:5000'
    print(f'\nCHOCOLAB | Abre {url} en tu navegador\n')
    Timer(1.5, lambda: webbrowser.open(url)).start()
    app.run(host='127.0.0.1', port=5000, debug=False)
