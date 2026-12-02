'use strict';
(() => {
  const groups = {
    geometria: ['Álgebra vectorial', 'Vectores, rectas y planos en dos o tres dimensiones.', ['vectores','desplazamiento','proyeccion','cruz','recta','plano','posicion']],
    curvas: ['Funciones vectoriales', 'Trabaja con las componentes de una curva parametrizada.', ['vector_ops','vector_limite','vector_derivada','vector_integral','arco']],
    diferencial: ['Cálculo diferencial multivariable', 'Estudia superficies, derivadas y extremos.', ['mult_limite','parciales','cadena','direccional','tangente','criticos','lagrange']],
    multiple: ['Integrales múltiples', 'Elige el orden de integración, el sistema de coordenadas y la cantidad que buscas.', ['multiple']],
    campos: ['Campos e integrales vectoriales', 'Relaciona derivadas de campos con circulación, trabajo y flujo.', ['campo','gravedad','linea','green','superficie','stokes','gauss']]
  };
  const choice = (name,label,values,value=values[0][0]) => ({name,label,values,value});
  const scalar = (name,label,example='',optional=false) => ({name,label,example,optional});
  const grouped = (label,items) => ({label,items});
  const dim = (v='xyz') => choice('dim','Dimensión',[['xy','Dos dimensiones (x, y)'],['xyz','Tres dimensiones (x, y, z)']],v);
  const multDim = () => choice('dim','Variables',[['xy','Dos (x, y)'],['xyz','Tres (x, y, z)'],['xyzw','Cuatro (x, y, z, w)']]);
  const vector = (prefix,label,axes,examples) => grouped(label,[...axes].map((a,i)=>scalar(prefix+a,a,examples[i] ?? '0')));
  const bounds = (prefix,label,lo,hi) => grouped(label,[scalar(prefix+'a','Límite inferior',lo),scalar(prefix+'b','Límite superior',hi)]);
  const time = () => bounds('t','Intervalo de t','0','2*pi');
  const point = (axes,values=['1','1','1']) => vector('P','Punto P',axes,values);
  const functionField = (axes,example) => scalar('f','Función f('+[...axes].join(', ')+')',example);
  const field = (axes,values=['-y','x','z']) => vector('F','Campo F'+(axes==='xy'?' = (P, Q)':' = (P, Q, R)'),axes,values);
  const position = (axes,values=['cos(t)','sin(t)','t']) => vector('R','Trayectoria R(t)',axes,values);
  const sense = (label='Orientación de la normal') => choice('sense',label,[['positive','Positiva'],['negative','Invertida']]);
  const systems2 = [['xy','Cartesiano · dy dx'],['yx','Cartesiano · dx dy'],['polar','Polar · dr dθ']];
  const systems3 = [['xyz','Cartesiano · dz dy dx'],['xzy','Cartesiano · dy dz dx'],['yxz','Cartesiano · dz dx dy'],
    ['yzx','Cartesiano · dx dz dy'],['zxy','Cartesiano · dy dx dz'],['zyx','Cartesiano · dx dy dz'],['cyl','Cilíndrico · dz dr dθ']];
  const order = {xy:['y','x'],yx:['x','y'],polar:['r','θ'],xyz:['z','y','x'],xzy:['y','z','x'],yxz:['z','x','y'],
    yzx:['x','z','y'],zxy:['y','x','z'],zyx:['x','y','z'],cyl:['z','r','θ']};
  const integrations = system => order[system].map((q,i)=>bounds('IJK'[i],q+' · '+['interior','intermedio o exterior','exterior'][i],'0',
    q==='θ'?'2*pi':q==='r'?'2':system==='xy'&&i===0?'x^2':'1'));
  const geometry = mode => {
    const fields = [choice('surface','Representación de la superficie',[['graph','Gráfica z = h(x,y)'],['parametric','Paramétrica S(u,v)']])];
    fields.push(mode==='graph' ? scalar('h','Altura h(x,y)','x+y') : vector('S','Superficie S(u,v)','xyz',['u*cos(v)','u*sin(v)','u^2']));
    return [...fields,bounds('u',mode==='graph'?'Intervalo de x (u)':'Intervalo de u','0','1'),bounds('v',mode==='graph'?'Intervalo de y (v)':'Intervalo de v','0',mode==='graph'?'1':'2*pi')];
  };

  const operations = {
    vectores: ['Operaciones, norma, dirección y ángulo','Introduce las coordenadas de dos vectores y un escalar k.',
      'La norma mide longitud. El producto punto relaciona la magnitud y el coseno del ángulo. El 0 como vector tiene magnitud cero y carece de dirección.',
      ['A · B = Σ AᵢBᵢ','cos θ = (A · B)/(‖A‖‖B‖)'],'Zill y Wright §§11.2–11.3 · Stewart §§12.2–12.3 · Spiegel et al., caps. 1–2',
      ({dim:d='xyz'})=>[dim(),vector('A','Vector A',d,['2','1','-2']),vector('B','Vector B',d,['1','-2','0']),scalar('k','Escalar k','3')]],
    desplazamiento: ['Puntos, vectores de posición y desplazamiento','Introduce el punto inicial A y el punto final B.',
      'Un vector de posición une el origen con el punto. El desplazamiento se obtiene restando el punto inicial al punto final.',
      ['AB = B − A','d(A,B) = ‖AB‖'],'Zill y Wright §§11.1–11.2 · Stewart §§12.1–12.2 · Marsden y Tromba §1.1',
      ({dim:d='xyz'})=>[dim(),vector('A','Punto inicial A',d,['1','-1','2']),vector('B','Punto final B',d,['3','0','1'])]],
    proyeccion: ['Proyección escalar, vectorial y trabajo','A es el vector que proyectas. B fija la dirección y debe ser distinto de cero.',
      'La proyección escalar conserva el signo. Para fuerza A y desplazamiento B, el trabajo de una fuerza constante es su producto punto.',
      ['compᵦ A = (A · B)/‖B‖','proyᵦ A = [(A · B)/(B · B)] B'],'Zill y Wright §11.3 · Stewart §12.3 · Spiegel et al., cap. 2',
      ({dim:d='xyz'})=>[dim(),vector('A','A · vector o fuerza',d,['3','4','2']),vector('B','B · dirección o desplazamiento',d,['2','0','0'])]],
    cruz: ['Producto cruz, área y volumen','Usa tres vectores en ℝ³. A y B forman la base, y C aporta la tercera arista.',
      'La regla de la mano derecha fija la orientación de A × B. Su norma mide el área del paralelogramo. El producto mixto da el volumen con signo.',
      ['Área = ‖A × B‖','Volumen = |(A × B) · C|'],'Zill y Wright §11.4 · Stewart §12.4 · Spiegel et al., cap. 2',
      ()=>[vector('A','Vector A','xyz',['1','2','0']),vector('B','Vector B','xyz',['0','1','2']),vector('C','Vector C','xyz',['1','0','3'])]],
    recta: ['Ecuaciones de una recta en el espacio','Define la recta con dos puntos o con un punto y un director.',
      'Una recta se obtiene al desplazar P en todos los múltiplos reales de un vector director no nulo.',
      ['r(t) = P + tD'],'Zill y Wright §§11.5–11.6 · Stewart §12.5',
      ({mode='points'})=>[choice('mode','Datos de la recta',[['points','Dos puntos'],['direction','Punto y vector director']]),point('xyz',['1','-1','2']),
        vector('B',mode==='points'?'Segundo punto B':'Vector director D','xyz',mode==='points'?['3','-1','5']:['2','0','3'])]],
    plano: ['Ecuaciones de un plano','Define el plano con tres puntos no colineales o con un punto y una normal.',
      'La normal n es perpendicular a los desplazamientos dentro del plano. Dos direcciones independientes del plano permiten escribirlo en forma paramétrica.',
      ['n · (X − P) = 0','X(u,v) = P + uD₁ + vD₂'],'Zill y Wright §§11.5–11.6 · Stewart §12.5',
      ({mode='points'})=>[choice('mode','Datos del plano',[['points','Tres puntos'],['normal','Punto y normal']]),point('xyz',['0','0','1']),
        vector('B',mode==='points'?'Segundo punto B':'Normal n','xyz',mode==='points'?['1','0','2']:['-1','-1','1']),
        ...(mode==='points'?[vector('C','Tercer punto C','xyz',['0','1','2'])]:[])]],
    posicion: ['Posición relativa de rectas y planos','Da un punto y una dirección para cada recta, o un punto y una normal para cada plano.',
      'Los productos punto y cruz indican paralelismo u ortogonalidad. La incidencia también requiere comprobar si los puntos satisfacen ambas ecuaciones.',
      ['Direcciones paralelas: A × B = 0','Direcciones ortogonales: A · B = 0'],'Zill y Wright §§11.5–11.6 · Stewart §12.5',
      ({mode='lines'})=>[choice('mode','Objetos a comparar',[['lines','Dos rectas'],['planes','Dos planos'],['mixed','Una recta y un plano']]),
        vector('P','Punto del primer objeto P','xyz',['0','0','0']),vector('A',mode==='planes'?'Primera normal':'Primer director','xyz',['1','0','0']),
        vector('Q','Punto del segundo objeto Q','xyz',['1','1','0']),vector('B',mode==='lines'?'Segundo director':'Segunda normal','xyz',['0','1','0'])]],
    vector_ops: ['Operaciones entre funciones vectoriales','Escribe las componentes de R(t) y S(t), y el factor escalar k(t).',
      'Cada componente puede tener un dominio distinto. Las operaciones se evalúan donde están definidas todas las funciones que participan.',
      ['R(t) + S(t) = (R₁+S₁, R₂+S₂, …)'],'Malakhaltsev y Arteaga §2.1 · Spiegel et al., cap. 3 · Stewart §13.1',
      ({dim:d='xyz'})=>[dim(),position(d,['t','t^2','0']),vector('S','Función S(t)',d,['1','t','sin(t)']),scalar('k','Factor k(t)','2*t')]],
    vector_limite: ['Dominio, límite y continuidad','Para analizar un límite escribe las componentes de R(t) y el valor al que tiende t.',
      'El dominio vectorial es la intersección de dominios. La continuidad se estudia desde los lados pertenecientes al dominio común.',
      ['lim R(t) = (lim R₁(t), lim R₂(t), …)'],'Zill y Wright §12.1 · Stewart §13.1 · Malakhaltsev y Arteaga §2.1',
      ({dim:d='xyz'})=>[dim(),position(d,['sin(t)/t','t^2','cos(t)']),scalar('at','Valor t₀','0')]],
    vector_derivada: ['Derivadas, velocidad y aceleración','Escribe la posición. Puedes evaluar la derivada solicitada en un t₀ o dejarlo vacío.',
      'Derivar la posición da la velocidad. Derivar la velocidad da la aceleración y la norma de la velocidad da la rapidez.',
      ['V(t) = R′(t)','a(t) = R″(t)'],'Zill y Wright §12.2 · Stewart §§13.2, 13.4 · Spiegel et al., cap. 3',
      ({dim:d='xyz'})=>[dim(),position(d),scalar('order','Orden de derivación (1 a 6)','2'),scalar('at','Evaluar en t₀ (opcional)','0',true),grouped('Intervalo para la gráfica (opcional)',[scalar('ta','Límite inferior','0',true),scalar('tb','Límite superior','2*pi',true)])]],
    vector_integral: ['Integral de una función vectorial','Integra por componentes. Para una integral definida, indica ambos extremos.',
      'La primitiva vectorial tiene una constante independiente por coordenada. La integral definida aplica el teorema fundamental a cada componente.',
      ['∫ R(t) dt = (∫R₁ dt, ∫R₂ dt, …) + C'],'Zill y Wright §12.2 · Stewart §13.2 · Malakhaltsev y Arteaga §2.1',
      ({dim:d='xyz',mode='defined'})=>[dim(),choice('mode','Tipo de integral',[['defined','Definida'],['primitive','Indefinida']]),
        position(d,['t','cos(t)','t^2']),...(mode==='defined'?[bounds('t','Intervalo de integración','0','pi/2')]:[])]],
    arco: ['Longitud de arco, tangente, normal y curvatura','Indica el intervalo y el parámetro donde quieres evaluar la tangente, la normal y la curvatura.',
      'La longitud se obtiene integrando la rapidez. La normal principal señala la dirección en la que cambia la tangente unitaria.',
      ['L = ∫‖R′(t)‖ dt','T = R′/‖R′‖','κ = ‖T′‖/‖R′‖'],'Zill y Wright §§12.3–12.4 · Stewart §13.3 · Malakhaltsev y Arteaga §2.2',
      ({dim:d='xyz'})=>[dim(),position(d),time(),scalar('at','Parámetro t₀','pi/2')]],
    mult_limite: ['Dominio, límite y continuidad por trayectorias','Para un límite, indica el punto de llegada. Una trayectoria personalizada debe llegar a ese punto cuando t = 0.',
      'Con valores diferentes por dos trayectorias, el límite no existe. Para demostrar existencia se necesita un argumento válido en todos los acercamientos.',
      ['Si |f(X) − L| ≤ C‖X − P‖ᵅ con α > 0, entonces f(X) → L.'],'Zill y Wright §§13.1–13.2 · Stewart §§14.1–14.2 · Marsden y Tromba, cap. 2',
      ({dim:d='xy',mode='limit',path='default'})=>[multDim(),choice('mode','Análisis',[['limit','Dominio, límite y continuidad'],['domain','Solo dominio']]),
        functionField(d,'x^2*y/(x^2+y^2)'),...(mode==='limit'?[point(d,['0','0','0']),choice('path','Trayectorias',[['default','Rectas y parábolas automáticas'],['custom','Automáticas y una personalizada']]),
        ...(path==='custom'?[vector('S','Trayectoria X(t)',d,['t','t^3','0'])]:[])]:[])]],
    parciales: ['Derivadas parciales y de orden superior','Elige cuántas veces vas a derivar y luego selecciona la variable de cada paso. Se aplican en el orden en que aparecen.',
      'Al derivar respecto de una variable, las demás se consideran constantes. El Hessiano organiza las segundas parciales.',
      ['Hᵢⱼ = ∂²f / (∂xᵢ∂xⱼ)'],'Zill y Wright §§13.3–13.4 · Stewart §14.3',
      ({dim:d='xy',order='2'})=>[multDim(),functionField(d,'x^2*y+sin(y)'),
        choice('order','Número total de derivadas',Array.from({length:6},(_,i)=>[String(i+1),String(i+1)]),'2'),
        ...Array.from({length:Number(order)},(_,i)=>choice('derivative'+(i+1),'Paso '+(i+1)+' · derivar respecto a',
          [...d].map(q=>[q,q]),i===1?'y':'x'))]],
    cadena: ['Regla de la cadena','Escribe f y, por separado, las funciones que reemplazan a x, y y z.',
      'Para un parámetro se suma cada derivada parcial exterior multiplicada por la derivada de su función interior. Para varios parámetros se usa una columna del jacobiano por cada uno.',
      ['∂(f∘S)/∂p = ∑ (∂f/∂xᵢ)(S) · (∂Sᵢ/∂p)'],'Zill y Wright §13.5 · Stewart §14.5 · Marsden y Tromba, cap. 2',
      ({dim:d='xy',mode='curve'})=>[multDim(),choice('mode','Parámetros de la sustitución',[['curve','Un parámetro t'],['surface','Dos parámetros u, v']]),
        functionField(d,'x^2*y+sin(y)'),vector('S',mode==='curve'?'Sustituciones en t':'Sustituciones en u, v',d,mode==='curve'?['t^2','1+t','t']:['u+v','u*v','v'])]],
    direccional: ['Gradiente y derivada direccional','Escribe la función, el punto P y una dirección no nula. La calculadora la normaliza.',
      'La derivada direccional es la proyección del gradiente sobre la dirección unitaria. Su máximo es la magnitud del gradiente.',
      ['Dû f(P) = ∇f(P) · û','máx Dû f(P) = ‖∇f(P)‖'],'Zill y Wright §13.6 · Stewart §14.6 · Malakhaltsev y Arteaga, cap. 4',
      ({dim:d='xy'})=>[multDim(),functionField(d,'x^2+2*y^2'),point(d),vector('D','Dirección D',d,['3','4','0'])]],
    tangente: ['Plano tangente y recta normal','Para z = f(x,y) solo necesitas x e y del punto. Para una ecuación implícita, escribe también z.',
      'El gradiente no nulo de la función de nivel es normal a la superficie en el punto de tangencia.',
      ['∇F(P) · (X − P) = 0','X(t) = P + t∇F(P)'],'Zill y Wright §13.7 · Stewart §14.4 · Malakhaltsev y Arteaga, cap. 4',
      ({mode='explicit'})=>[choice('mode','Representación',[['explicit','Explícita: z = f(x,y)'],['implicit','Implícita: F(x,y,z) = 0']]),
        scalar('f',mode==='explicit'?'Altura f(x,y)':'Ecuación implícita',mode==='explicit'?'x^2+y^2':'x^2+y^2+z^2=9'),
        point(mode==='explicit'?'xy':'xyz',mode==='explicit'?['1','1']:['1','2','2'])]],
    criticos: ['Puntos críticos y criterio del Hessiano','Escribe una función de dos, tres o cuatro variables para buscar candidatos aislados interiores.',
      'En un punto estacionario, un Hessiano positivo definido indica mínimo local y uno negativo definido indica máximo local. Si es indefinido, hay un punto de silla.',
      ['∇f(P) = 0','Prueba de segundo orden: H(P)'],'Zill y Wright §13.8 · Stewart §14.7 · Marsden y Tromba, cap. 4',
      ({dim:d='xy'})=>[multDim(),functionField(d,d==='xy'?'x^3-3*x+y^2':'x^2+2*y^2+3*z^2')]],
    lagrange: ['Multiplicadores de Lagrange','Escribe la función objetivo y una o dos restricciones de igualdad. Dos restricciones requieren tres o cuatro variables.',
      'En un extremo regular restringido, el gradiente de la función objetivo pertenece al espacio generado por los gradientes de las restricciones.',
      ['∇f = λ∇g₁ (+ μ∇g₂)','g₁ = 0 y, si se indica, g₂ = 0'],'Zill y Wright §13.10 · Stewart §14.8',
      ({dim:d='xy',count='one'})=>[multDim(),choice('count','Restricciones',d==='xy'?[['one','Una igualdad']]:[['one','Una igualdad'],['two','Dos igualdades']]),
        functionField(d,d==='xy'?'x+2*y':'x+2*y+z'),scalar('g1','Primera restricción',d==='xy'?'x^2+y^2=1':'x^2+y^2+z^2=1'),
        ...(d!=='xy'&&count==='two'?[scalar('g2','Segunda restricción','z=0')]:[])]],
    multiple: ['Integral iterada, área o volumen','Los límites interiores pueden depender de las variables exteriores. En polares o cilíndricas escribe el integrando en x, y y z, y los límites con r y theta (θ).',
      'Se evalúa de dentro hacia fuera. Usar un integrando igual a 1 mide la región. En polares y cilíndricas, el cambio de coordenadas introduce el factor r.',
      ['∬ᴰ 1 dA = área(D)','∭ᴱ 1 dV = volumen(E)','dA = r dr dθ'],'Zill y Wright, cap. 14 · Stewart §§15.1–15.8 · Marsden y Tromba, caps. 5–6',
      ({kind='double',system,quantity='integral'})=>{
        const systems = kind==='double'?systems2:systems3;
        system = systems.some(p=>p[0]===system)?system:systems[0][0];
        const quantities = [['integral','Integral de una función'],...(kind==='double'?[['area','Área de una región'],['height','Volumen entre superficies']]:[['volume','Volumen de un sólido']])];
        return [choice('kind','Número de integraciones',[['double','Doble'],['triple','Triple']]),choice('system','Coordenadas y orden',systems),
          choice('quantity','Calcular',quantities),
          ...(quantity==='integral'?[scalar('f','Integrando cartesiano',kind==='double'?'x+y':'x+y+z')]:[]),
          ...(quantity==='height'?[scalar('f','Superficie superior','3-x-y'),scalar('g','Superficie inferior','0')]:[]),...integrations(system)];
      }],
    campo: ['Divergencia, rotacional y campo conservativo','Escribe las componentes de F. Puedes pedir los valores en un punto.',
      'La divergencia mide la tendencia local al flujo saliente. El rotacional mide la rotación local. Para deducir un potencial a partir de rotacional nulo importan las hipótesis sobre el dominio.',
      ['div F = Pₓ + Qᵧ (+ R_z)','Campo conservativo: F = ∇φ'],'Zill y Wright §§15.3, 15.7 · Stewart §§16.1, 16.3, 16.5 · Spiegel et al., cap. 4',
      ({dim:d='xy',evaluation='symbolic'})=>[dim('xy'),field(d,['2*x*y','x^2+2*y','2*z']),choice('evaluation','Evaluación',[['symbolic','Solo simbólica'],['point','Simbólica y en un punto']]),
        ...(evaluation==='point'?[vector('A','Punto de evaluación A',d,['1','2','1'])]:[])]],
    linea: ['Integral de línea, masa o trabajo','Parametriza un tramo con t o introduce vértices consecutivos. Con f y ds puedes calcular masa lineal. Con F y dR puedes calcular trabajo o circulación.',
      'La integral escalar usa la longitud de arco y no depende de la orientación. El trabajo usa el producto punto con el vector tangente orientado.',
      ['∫꜀ f ds = ∫ f(R(t))‖R′(t)‖ dt','∫꜀ F·dR = ∫ F(R(t))·R′(t) dt'],'Zill y Wright §§15.1–15.3 · Stewart §§16.2–16.3 · Marsden y Tromba, cap. 7',
      ({dim:d='xy',mode='work',path='parametric',count='3'})=>[dim('xy'),choice('mode','Tipo',[['work','Campo: trabajo o circulación'],['scalar','Escalar: ∫ f ds']]),
        choice('path','Recorrido',[['parametric','Curva parametrizada'],['polygon','Segmentos dados por vértices']]),
        ...(mode==='work'?[field(d)]:[functionField(d,'1+x^2')]),
        ...(path==='parametric'?[position(d),time()]:[choice('count','Cantidad de vértices',['2','3','4','5'].map(q=>[q,q]),'3'),
          choice('closed','Cierre del recorrido',[['open','Abierto'],['closed','Cerrar del último punto al primero']],'closed'),
          ...[['0','0','0'],['1','0','0'],['0','1','0'],['-1','1','1'],['-1','0','0']].slice(0,Number(count)).map((q,i)=>vector('V'+(i+1),'Vértice '+(i+1),d,q))])]],
    gravedad: ['Aplicación: campo gravitatorio','Escribe K = GMm para una fuerza o K = GM para g, y las posiciones inicial y final medidas desde el centro.',
      'La fuerza gravitatoria central sigue una ley inversa al cuadrado. El potencial matemático permite determinar el trabajo sin parametrizar el camino, si el recorrido evita el centro.',
      ['F = −K R/‖R‖³','φ = K/‖R‖','W = φ(B) − φ(A)'],'Syllabus §4.8.2 · Stewart §16.3 · Marsden y Tromba §8.5',
      ()=>[scalar('k','Constante de atracción K','12'),vector('A','Punto inicial A','xyz',['3','0','0']),vector('B','Punto final B','xyz',['0','2','0'])]],
    green: ['Green: circulación y flujo en el plano','Define una región simple mediante límites cartesianos o polares. Los límites interiores pueden depender de la coordenada exterior.',
      'La circulación positiva se mide en sentido antihorario. Con ese recorrido, la forma de flujo de Green usa la normal exterior y también se llama Gauss en el plano.',
      ['∮ (P dx + Q dy) = ∬ (Qₓ − Pᵧ) dA','∮ (P dy − Q dx) = ∬ (Pₓ + Qᵧ) dA'],'Zill y Wright §15.4 · Stewart §16.4 · Malakhaltsev y Arteaga, cap. 11',
      ({system='xy',mode='work'})=>[choice('mode','Forma del teorema',[['work','Circulación'],['flux','Flujo plano']]),choice('system','Coordenadas y orden',systems2),
        choice('sense','Orientación del borde',[['positive','Antihoraria · normal exterior'],['negative','Horaria · normal interior']]),
        field('xy',mode==='flux'?['x','y']:['-y','x']),...integrations(system)]],
    superficie: ['Área, integral escalar y flujo de superficie','Describe la superficie como gráfica o como parametrización. Los rangos de u y v son intervalos numéricos.',
      'La magnitud del producto cruz de las tangentes aporta el factor de área. Para calcular el flujo se usa el vector normal orientado completo.',
      ['dS = ‖Sᵤ × Sᵥ‖ du dv','Flujo = ∬ F(S) · (Sᵤ × Sᵥ) du dv'],'Zill y Wright §§15.5–15.6 · Stewart §§16.6–16.7 · Marsden y Tromba, cap. 7',
      ({surface='graph',mode='area'})=>[choice('mode','Calcular',[['area','Área de superficie'],['scalar','Integral de una función escalar'],['flux','Flujo de un campo']]),
        ...geometry(surface),...(mode==='scalar'?[functionField('xyz','z')]:mode==='flux'?[field('xyz',['0','0','1']),sense()]:[])]],
    stokes: ['Teorema de Stokes','Introduce la superficie y el campo. El borde se obtiene de los extremos del dominio de parámetros, con orientación acorde a la normal.',
      'La circulación de F sobre el borde equivale al flujo de su rotacional a través de la superficie. La regla de la mano derecha vincula ambas orientaciones.',
      ['∮∂S F · dR = ∬ₛ (∇ × F) · n dS'],'Zill y Wright §15.8 · Stewart §16.8 · Marsden y Tromba §8.2 · Malakhaltsev y Arteaga §13.1',
      ({surface='graph'})=>[...geometry(surface),field('xyz',['-y/2','x/2','0']),sense()]],
    gauss: ['Teorema de Gauss en el espacio','Para un sólido con cotas, usa el orden dx dy dz. También puedes dar el centro y el radio de una esfera.',
      'El flujo exterior sobre una superficie cerrada es la integral de la divergencia de F sobre el sólido. El campo debe ser regular en su interior y sobre la frontera.',
      ['∯∂E F · n dS = ∭ᴱ (∇ · F) dV'],'Zill y Wright §15.9 · Stewart §16.9 · Marsden y Tromba §8.4 · Malakhaltsev y Arteaga §13.2',
      ({solid='bounds'})=>[choice('solid','Sólido',[['bounds','Sólido dado por límites'],['sphere','Esfera']]),field('xyz',['x','y','z']),
        ...(solid==='sphere'?[point('xyz',['0','0','0']),scalar('radius','Radio','2')]:
          [bounds('I','x · interior','0','1-y-z'),bounds('J','y · intermedio','0','1-z'),bounds('K','z · exterior','0','1')])]]
  };

  window.ChocoLabAV = {groups,operations};
})();
