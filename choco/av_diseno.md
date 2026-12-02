# Análisis Vectorial en ChocoLab

Abre ChocoLab con **INICIAR_CHOCOLAB.bat** en Windows o con **python app.py** después de instalar las dependencias de **requirements.txt**. Entra en **Temas complementarios → Análisis Vectorial**. La cuarta tarjeta abre cinco bloques. En cada bloque puedes elegir el ejercicio, cargar un ejemplo del modo activo y revisar el desarrollo, la verificación, la tabla y la gráfica cuando correspondan.

## Cobertura del syllabus ANV0101

| Syllabus | Bloque y entradas principales | Resultados y comprobaciones |
| --- | --- | --- |
| Unidad I · 1.1 a 1.7 | Coordenadas de vectores y puntos. Rectas por dos puntos o director. Planos por tres puntos o normal. | Norma, unitarios, ángulo, proyección, trabajo, productos cruz y mixto, área, volumen y posiciones relativas. Se verifican ortogonalidad, incidencia o reconstrucción. |
| Unidad II · 2.1 a 2.4 | Componentes de R(t) y S(t). Parámetro de evaluación o intervalo según la operación. | Dominio común, límites laterales, continuidad, operaciones, derivadas, velocidad, aceleración, primitivas, longitud de arco, tangente unitaria, normal y curvatura. |
| Unidad III · 3.1 a 3.5 e IL 3.4 | Funciones de dos a cuatro variables. Punto, dirección, trayectorias o restricciones según el ejercicio. | Condiciones de dominio, límites por trayectorias, parciales, cadena, gradiente, plano tangente, recta normal, Hessiano y multiplicadores de Lagrange. |
| Unidad IV · 4.1 a 4.7 | Integrandos cartesianos y cotas ordenadas. Regiones dobles cartesianas o polares y sólidos triples cartesianos o cilíndricos. | Evaluación iterada, áreas y volúmenes. Cuadratura en dos resoluciones y comparación por cambio de orden para intervalos independientes cuando procede. |
| Unidad IV · 4.8 a 4.14 e IL 4.4 | Componentes de campos, curva o vértices, región, superficie o sólido. | Divergencia, rotacional, conservatividad, campo gravitatorio, masa lineal, trabajo, flujo, Green en ambas formas, integrales de superficie, Stokes y Gauss. Los ejercicios de teoremas comparan el resultado con integrales directas del borde o la frontera. |

## Decisiones de implementación

- **Navegación e interfaz.** Los archivos de catálogo, estilos y plantillas de Análisis Vectorial siguen el diseño de ChocoLab. Un formulario cambia los campos según el ejercicio y el modo. Cada componente y cada cota tiene su propia casilla. Resultados y pasos se presentan en MathML y las gráficas usan el Plotly incluido en el proyecto.
- **Entrada.** Se reutilizan el teclado JavaScript de Métodos Numéricos y su configuración de MathLive. El teclado aparece junto al campo activo. MathLive y sus fuentes se incluyen como recursos compartidos. Si el editor visual no carga, el formulario mantiene la entrada en texto y el teclado en pantalla. En los campos de integrando se escribe la expresión. Las cotas y componentes se escriben en sus campos respectivos.
- **Cálculo.** El archivo **av_api.py** recibe la solicitud y ejecuta **av_resolver.py** en un proceso con límite de tiempo. **av_nucleo.py** usa el lector de ChocoLab, conserva restricciones de la entrada y prepara datos exactos y numéricos. Los procedimientos están en **av_vectores.py**, **av_diferencial.py** y **av_integrales.py**. **av_graficas.py** prepara el muestreo y las series.
- **Hipótesis matemáticas.** La igualdad de algunos límites por trayectorias requiere un argumento general. El módulo certifica ciertos casos por continuidad o cotas uniformes y deja los demás como indeterminados. Los resultados de Hessiano y Lagrange señalan casos inconclusos y candidatos pendientes. La cuadratura es una estimación y el muestreo por sí solo carece de fuerza para certificar dominio, regularidad o convergencia. Las superficies paramétricas se ingresan por un rectángulo de parámetros. Divide en parches o regiones simples los ejercicios que requieran más de una descripción. Cuando hay solapamientos u orientación manual, revisa las hipótesis descritas junto al ejercicio.

## Pruebas

Desde la carpeta que contiene **app.py**, ejecuta estos comandos.

    python -m unittest discover -s tests
    python -m unittest discover -s tests -p "av_*.py"

## Referencias de contenido

Zill y Wright (2011), caps. 11–15, como texto base del syllabus. Stewart (2018), caps. 12–16, para curvas, cálculo multivariable e integrales vectoriales. Malakhaltsev y Arteaga Bejarano (2013), para geometría de curvas, gradiente y teoremas integrales. Marsden y Tromba (2004), para dominios iterados, parametrización y teoremas. Spiegel, Lipschutz y Spellman (2011), para álgebra vectorial, operadores diferenciales y verificación de los teoremas mediante integrales directas. Cada ejercicio cita las secciones correspondientes de las ediciones adjuntas.
