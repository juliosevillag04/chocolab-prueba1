'use strict';

(() => {
  const $ = id => document.getElementById(id);
  const methods = {
    clasificar: {
      name: 'Clasificar y analizar un valor inicial',
      hint: 'Identifica el orden, el grado y la linealidad. Si incluyes un valor inicial, revisa las condiciones del teorema de existencia y unicidad.',
      equation: "(y')^2 + y = x", conditions: 'y(0)=1', action: 'Clasificar ecuación'
    },
    comprobar: {
      name: 'Comprobar una solución',
      hint: 'Escribe la ecuación y una función explícita o una relación implícita. Puedes añadir condiciones para comprobarlas también.',
      equation: "y'' - y = 0", known: 'y = exp(x)', action: 'Comprobar solución'
    },
    directa: {
      name: 'Integración directa',
      hint: 'Úsala si al despejar la derivada de mayor orden queda una función de la variable independiente.',
      equation: 'd^2y/dx^2 = 6x', conditions: "y(0)=1; y'(0)=2"
    },
    directa1: {
      key: 'directa', name: 'Integración directa',
      hint: 'Úsala si al despejar la primera derivada queda una función de la variable independiente.',
      equation: 'dy/dx = 6x²', conditions: 'y(0)=1'
    },
    auto: {
      name: 'Detectar método',
      hint: 'El laboratorio identifica una forma compatible. Si tu ejercicio exige un procedimiento específico, selecciónalo en la lista.',
      equation: 'du/dt = 3u', conditions: 'u(0)=2'
    },
    auto2: {
      key: 'auto', name: 'Detectar método',
      hint: 'Funciona con coeficientes constantes, casos Cauchy–Euler y ecuaciones que admitan una reducción a partir de una solución conocida.',
      equation: "y'' - 3y' + 2y = exp(3x)", conditions: "y(0)=0; y'(0)=1"
    },
    autoN: {
      key: 'auto', name: 'Detectar método',
      hint: 'Escribe una ecuación lineal de orden 3 a 8 con coeficientes constantes. La solución requiere raíces que se puedan determinar simbólicamente.',
      equation: "y''' + 2y'' - y' - 2y = 0"
    },
    separable: {
      name: 'Separación de variables',
      hint: 'Busca un producto de una función de x y una de y. El método revisa también los equilibrios que se podrían perder al dividir.',
      equation: "y' = xy²", conditions: 'y(0)=1'
    },
    lineal: {
      name: 'Lineal con factor integrante',
      hint: 'Identifica P(x) y Q(x) al llevar la ecuación a la forma y′ + P(x)y = Q(x).',
      equation: 'dy/dx + 2y = 4', conditions: 'y(0)=1'
    },
    exacta: {
      name: 'Ecuación exacta',
      hint: 'Puedes escribir M(x,y) dx + N(x,y) dy = 0. Se comparan las derivadas parciales y se construye el potencial.',
      equation: '(2xy+1)dx + (x²+2y)dy = 0', conditions: 'y(0)=1'
    },
    factor_especial: {
      name: 'Factor integrante especial',
      hint: 'Para una forma diferencial que se vuelve exacta al multiplicarla por un factor que depende solo de x o solo de y.',
      equation: '2y dx + x dy = 0', conditions: 'y(1)=3'
    },
    homogenea: {
      name: 'Homogénea por sustitución',
      hint: 'Úsala si la pendiente depende de la razón y/x. Busca v = y/x y resuelve la ecuación separable resultante.',
      equation: 'dy/dx = 1 + y/x', conditions: 'y(1)=2'
    },
    bernoulli: {
      name: 'Bernoulli',
      hint: 'Reconoce y′ + P(x)y = Q(x)yⁿ. Con z = y^(1−n), el ejercicio se vuelve lineal.',
      equation: "y' + y = xy²", conditions: 'y(0)=1'
    },
    afin: {
      name: 'Sustitución con coeficientes lineales',
      hint: 'Para una pendiente escrita como cociente de expresiones afines en x e y. Según sus coeficientes, se traslada el origen o se sustituye el denominador.',
      equation: "y' = (x+y+1)/(x-y+3)", conditions: 'y(0)=0'
    },
    clairaut: {
      name: 'Clairaut', hint: 'Para y = xy′ + g(y′). Explora la familia de rectas y la envolvente singular cuando existe.',
      equation: "y = xy' + (y')²"
    },
    lagrange: {
      name: 'Lagrange', hint: 'Para y = xf(y′) + g(y′). Se toma p = y′ y se obtiene la solución como una curva paramétrica.',
      equation: "y = 2xy' + (y')²"
    },
    caracteristica: {
      name: 'Ecuación homogénea de coeficientes constantes',
      hint: 'Forma el polinomio característico y usa sus raíces reales, repetidas o complejas para construir la base.',
      equation: "y'' + 4y = 0", conditions: "y(0)=1; y'(0)=0"
    },
    caracteristicaN: {
      key: 'caracteristica', name: 'Ecuación homogénea de coeficientes constantes',
      hint: 'Estudia la multiplicidad de cada raíz y sus modos independientes. Puedes fijar hasta una condición por orden de derivada.',
      equation: "y''' - 3y'' + 3y' - y = 0"
    },
    indeterminados: {
      name: 'Coeficientes indeterminados',
      hint: 'Úsalo con coeficientes constantes y un término independiente polinómico, exponencial o sinusoidal en las combinaciones admitidas. Detecta coincidencias con las raíces de la homogénea.',
      equation: "y'' + y = cos(x)", conditions: "y(0)=0; y'(0)=0"
    },
    indeterminadosN: {
      key: 'indeterminados', name: 'Coeficientes indeterminados',
      hint: 'Propón una solución particular y comprueba sus coeficientes por sustitución en la ecuación de orden superior.',
      equation: "y''' - y' = exp(x) + x"
    },
    variacion: {
      name: 'Variación de parámetros',
      hint: 'Construye la particular a partir del wronskiano. Para otros coeficientes variables, aporta una solución homogénea conocida.',
      equation: "y'' + y = sec(x)", conditions: "y(0)=0; y'(0)=0"
    },
    variacionN: {
      key: 'variacion', name: 'Variación de parámetros y wronskiano',
      hint: 'Construye la matriz wronskiana de los modos homogéneos y resuelve el sistema para los parámetros que varían.',
      equation: "y''' - y' = 1/x", conditions: "y(1)=0; y'(1)=0; y''(1)=0"
    },
    cualitativo: {
      name: 'Análisis cualitativo del valor inicial',
      hint: 'Aísla la aceleración, revisa las condiciones de existencia y localiza los equilibrios del caso autónomo.',
      equation: "y'' + sen(y) = 0", conditions: "y(0)=0; y'(0)=0", action: 'Analizar ecuación'
    },
    cauchy: {
      name: 'Cauchy–Euler',
      hint: 'Los coeficientes siguen la forma ax²y″ + bxy′ + cy. Trabaja en un intervalo a un lado del punto singular x = 0.',
      equation: "x²y'' - 3xy' + 4y = 0", conditions: "y(1)=1; y'(1)=0"
    },
    reduccion: {
      name: 'Reducción de orden con una solución conocida',
      hint: 'Introduce una solución de la homogénea. El método obtiene otra usando y₂ = vy₁ y verifica su independencia.',
      equation: "x²y'' - 2y = 0", known: 'y=x²'
    },
    anulador: {
      name: 'Método del anulador',
      hint: 'Construye un operador que elimine el forzamiento y compara el polinomio ampliado con el de la homogénea asociada.',
      equation: "y''' - y' = exp(x) + x", conditions: "y(0)=0; y'(0)=0; y''(0)=0"
    },
    exponencial: {
      name: 'Población exponencial', hint: 'La tasa k se expresa por unidad de tiempo. Una tasa negativa describe decrecimiento.',
      fields: [['n0','Población inicial N₀','100'], ['k','Tasa k (1/tiempo)','0.2']]
    },
    logistico: {
      name: 'Población logística', hint: 'Incluye una capacidad de carga. Usa la misma unidad de tiempo para la tasa y la gráfica.',
      fields: [['n0','Población inicial N₀','100'],['k','Tasa máxima k (1/tiempo)','0.3'],['capacity','Capacidad de carga K','500']]
    },
    enfriamiento: {
      name: 'Enfriamiento de Newton', hint: 'Usa una sola escala de temperatura y el tiempo transcurrido desde el inicio. La medición se usa para estimar k.',
      fields: [['ambient','Temperatura ambiente','20'],['initial','Temperatura inicial','90'],['time','Tiempo de la medición','10'],['measured','Temperatura medida','60']]
    },
    mezcla: {
      name: 'Mezcla en un tanque', hint: 'Usa unidades compatibles de volumen, masa y tiempo. El modelo toma una mezcla uniforme.',
      fields: [['vol','Volumen inicial','100'],['amount','Soluto inicial (masa)','20'],['cin','Concentración de entrada (masa/volumen)','0.5'],['rin','Caudal de entrada (volumen/tiempo)','3'],['rout','Caudal de salida (volumen/tiempo)','4']]
    },
    torricelli: {
      name: 'Vaciado de un tanque · Torricelli', hint: 'Usa un tanque de sección constante y un orificio pequeño. Escribe las áreas en m² y la altura en m.',
      fields: [['tank','Área transversal del tanque (m²)','2'],['outlet','Área del orificio (m²)','0.02'],['height','Altura inicial del agua (m)','3'],['gravity','Gravedad (m/s²)','9.81']]
    },
    interes: {
      name: 'Capitalización continua', hint: 'Ingresa la tasa como decimal por unidad de tiempo. El aporte constante puede ser positivo, cero o negativo.',
      fields: [['balance','Capital inicial','5000'],['rate','Tasa r (1/tiempo)','0.04'],['deposit','Aporte neto (capital/tiempo)','120'],['horizon','Tiempo a evaluar','3']]
    },
    circuito_rl: {
      name: 'Circuito RL en serie', hint: 'El voltaje de la fuente es constante. La incógnita es la corriente en el circuito.',
      fields: [['resistance','Resistencia (Ω)','8'],['inductance','Inductancia (H)','2'],['voltage','Voltaje constante (V)','12'],['current','Corriente inicial (A)','0']]
    },
    circuito_rlc: {
      name: 'Circuito RLC en serie', hint: 'El voltaje de la fuente es constante. La corriente inicial determina la primera derivada de la carga.',
      fields: [['resistance','Resistencia (Ω)','2'],['inductance','Inductancia (H)','1'],['capacitance','Capacitancia (F)','1/4'],['voltage','Voltaje constante (V)','12'],['charge','Carga inicial (C)','0'],['current','Corriente inicial (A)','0']]
    },
    resorte: {
      name: 'Sistema masa–resorte', hint: 'Modela una oscilación con fuerza F₀ cos(ωt). Escribe 0 como amplitud para una oscilación libre.',
      fields: [['mass','Masa (kg)','1'],['damping','Amortiguamiento (N·s/m)','0.4'],['stiffness','Rigidez (N/m)','4'],['initial','Desplazamiento inicial (m)','1'],['velocity','Velocidad inicial (m/s)','0'],['amplitude','Amplitud de fuerza F₀ (N)','0'],['frequency','Frecuencia angular ω (rad/s)','2']]
    }
  };

  const sections = {
    fundamentos: {title:'Fundamentos de EDO', hint:'Clasifica la ecuación y revisa qué significa que una función sea solución.', methods:['clasificar','comprobar','directa']},
    primer: {title:'Ecuaciones de primer orden', hint:'Elige el método por la forma de la ecuación o deja que ChocoLab lo detecte.', methods:['auto','directa1','separable','lineal','exacta','factor_especial','homogenea','bernoulli','afin','clairaut','lagrange']},
    segundo: {title:'Ecuaciones de segundo orden', hint:'Escribe y″ con dos primas o con d²y/dx². Para un problema de valor inicial, indica también la primera derivada si la conoces.', methods:['auto2','caracteristica','indeterminados','variacion','cauchy','reduccion','cualitativo']},
    superior: {title:'Ecuaciones de orden superior', hint:'Trabaja con ecuaciones lineales de orden 3 a 8 y coeficientes constantes.', methods:['autoN','caracteristicaN','indeterminadosN','anulador','variacionN']},
    modelos: {title:'Aplicaciones y modelos', hint:'Introduce las condiciones del problema y sigue el paso que las convierte en una ecuación diferencial.', methods:['exponencial','logistico','enfriamiento','mezcla','resorte','torricelli','circuito_rl','circuito_rlc','interes']}
  };
  let group = null, currentPlot = null, solvedInput = null, activeRequest = null;

  function make(tag, text, className) {
    const element = document.createElement(tag);
    if (text) element.textContent = text;
    if (className) element.className = className;
    return element;
  }

  // Un teclado compartido, tres campos independientes. MathLive es una mejora
  // progresiva: la escritura y el teclado propio siguen funcionando sin CDN.
  const editorNames = ['equation','conditions','known'];
  const editorLabels = {equation:'ecuación diferencial',conditions:'condiciones iniciales',known:'solución o función conocida'};
  let visualEditor = false, activeEditor = 'equation';
  const plainEditor = key => $('edo-' + key);
  const mathEditor = key => $('edo-' + key + '-math');
  const editor = key => visualEditor ? mathEditor(key) : plainEditor(key);
  const readEditor = key => editor(key).value.trim();
  const superDigits = {'⁰':'0','¹':'1','²':'2','³':'3','⁴':'4','⁵':'5','⁶':'6','⁷':'7','⁸':'8','⁹':'9','⁻':'-'};
  function toLatex(value) {
    // Los ejemplos y el pegado de texto del cuaderno conservan sus primas.
    // Las expresiones LaTeX ya elaboradas no se vuelven a convertir.
    if (value.includes('\\')) return value;
    let text = value.replace(/[′’″‴]/g, c=>({'′':"'",'’':"'",'″':"''",'‴':"'''"}[c]))
      .replace(/[⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+/g, m=>'^'+(m.length===1 ? m.split('').map(c=>superDigits[c]).join('') : '{'+m.split('').map(c=>superDigits[c]).join('')+'}'));
    text = text.replace(/d\s*(?:\^\{?(\d)\}?)?\s*([yu])\s*\/\s*d\s*([xt])(?:\^\{?(\d)\}?)?/g,
      (_,n,y,x,m)=>'\\frac{d'+(n?'^{'+n+'}':'')+y+'}{d'+x+(m?'^{'+m+'}':'')+'}');
    text = text.replace(/\b(sen|sin|cos|tan|tg|ln|log|exp|sec|csc|cot|asin|acos|atan)(?=\s*\()/g,
      (_,f)=>'\\'+({sen:'sin',tg:'tan',asin:'arcsin',acos:'arccos',atan:'arctan'}[f]||f)+' ');
    text = text.replace(/\bpi\b|π/g,'\\pi ').replace(/[×·*]/g,'\\cdot ').replace(/−/g,'-');
    // Reconoce raíces y potencias agrupadas de los ejemplos de texto.
    function groupPower(s) {
      let out='';
      for(let i=0;i<s.length;i++) {
        const root=s.startsWith('sqrt(',i), power=s.startsWith('^(',i);
        if(root||power) {
          const start=i+(root?5:2); let depth=1,j=start;
          for(;j<s.length&&depth;j++){if(s[j]==='(')depth++;else if(s[j]===')')depth--;}
          if(!depth){out+=(root?'\\sqrt{':'^{')+groupPower(s.slice(start,j-1))+'}';i=j-1;continue;}
        }
        out+=s[i];
      }
      return out;
    }
    text=text.replace(/∫/g,'\\int ');
    // En una integral la diferencial se conserva como dos letras, no como un nombre.
    text=text.replace(/\\int([^=;]*?)d([xyut])(?![a-z])/g,(_,body,v)=>'\\int'+body+'\\,\\mathrm{d}'+v);
    return groupPower(text).replace(/([yu])('+)/g,(_,v,primes)=>v+'^{'+ '\\prime'.repeat(primes.length)+'}');
  }
  function setEditor(key,value) {
    plainEditor(key).value=value;
    if(visualEditor) mathEditor(key).value=toLatex(value);
  }
  function resetEditors(){editorNames.forEach(key=>setEditor(key,''));}
  function focusEditor(key){editor(key).focus({preventScroll:true});}
  function syncRequired(){
    for(const key of ['equation','known']) {
      const required=key==='equation' ? group!=='modelos' : ['comprobar','reduccion'].includes($('edo-method').value);
      plainEditor(key).required=required&&!visualEditor;
      mathEditor(key).setAttribute('aria-required',String(required));
    }
  }
  function setActive(key){
    activeEditor=key;
    $('edo-keyboard-target').textContent='Editando: '+editorLabels[key];
    document.querySelectorAll('[data-edo-keyboard]').forEach(btn=>btn.setAttribute('aria-expanded',String(!$('edo-keyboard').hidden&&btn.dataset.edoKeyboard===key)));
  }
  function closeKeyboard(){ $('edo-keyboard').hidden=true; setActive(activeEditor); }
  function openKeyboard(key){
    if(!$('edo-keyboard').hidden&&activeEditor===key){closeKeyboard();focusEditor(key);return;}
    $('edo-keyboard').hidden=false;setActive(key);focusEditor(key);
  }
  const derivativeKeys=[['y′',"y'"],['y″',"y''"],['y‴',"y'''"],['′',"'"],['d y / d x','dy/dx'],['d²y / dx²','d^2y/dx^2'],['d³y / dx³','d^3y/dx^3'],['y⁽⁴⁾',"y''''"],['y⁽⁵⁾',"y'''''"],['y⁽⁶⁾',"y''''''"],['y⁽⁷⁾',"y'''''''"],['y⁽⁸⁾',"y''''''''"],['dx','dx'],['dy','dy'],['du / dt','du/dt'],['u′',"u'"],['t','t'],['x','x'],['y','y'],['y(0)','y(0)'],['y′(0)',"y'(0)"],['=','='],[';',';'],['←','LEFT'],['→','RIGHT'],['⌫','BACK'],['Limpiar','CLEAR']];
  function keysFor(tab){
    if(tab==='derivatives') return [...derivativeKeys,['∫','INT'],['∫ₐᵇ','INT_DEF']];
    const shared=window.ChocoLabMathKeyboard.keys[tab];
    const additions={basic:[['=','='],['′',"'"],[';',';']],functions:[['sec','sec('],['csc','csc('],['cot','cot(']],letters:[['C₁','C1'],['C₂','C2']],symbols:[['′',"'"],[';',';'],['←','LEFT'],['→','RIGHT']],integrals:[['dy','dy'],['dt','dt'],['du','du'],['y','y'],['t','t'],['u','u'],['←','LEFT'],['→','RIGHT']]};
    return [...shared,...(additions[tab]||[])];
  }
  function fillEdoKeys(tab='basic'){
    document.querySelectorAll('[data-edo-keys]').forEach(btn=>{const on=btn.dataset.edoKeys===tab;btn.classList.toggle('active',on);btn.setAttribute('aria-pressed',String(on));});
    $('edo-keyboard-grid').replaceChildren(...keysFor(tab).map(([label,value])=>{
      const btn=make('button',label,'kbd-key');btn.type='button';btn.title=label==='⌫'?'Borrar':`Insertar ${label}`;btn.dataset.edoKey=value;return btn;
    }));
  }
  function insertKey(key,value){
    const target=editor(key);
    setActive(key);
    const quick={'y′':"y'",'y″':"y''",'y‴':"y'''",'sqrt()':'sqrt(','exp()':'exp(','sen()':'sin(','cos()':'cos(','ln()':'ln('};
    value=quick[value]||value;
    focusEditor(key);
    if(value==='CLEAR'){setEditor(key,'');invalidate();return;}
    if(visualEditor){
      window.ChocoLabMathKeyboard.exitDerivative(target,value);
      if(value==='BACK')target.executeCommand('deleteBackward');
      else if(value==='/'&&window.ChocoLabMathKeyboard.derivativeFraction(target)){}
      else if(value==='LEFT'||value==='RIGHT')target.executeCommand(value==='LEFT'?'moveToPreviousChar':'moveToNextChar');
      else {
        const custom={'C1':'C_{1}','C2':'C_{2}','sec(':'\\sec(#0)','csc(':'\\csc(#0)','cot(':'\\cot(#0)'};
        const latex=custom[value]||window.ChocoLabMathKeyboard.latex[value]||toLatex(value);
        target.insert(latex,{format:value==="'"?'auto':'latex',selectionMode:'placeholder'});
      }
    } else {
      const a=target.selectionStart,b=target.selectionEnd;
      if(value==='LEFT'||value==='RIGHT'){
        const pos=value==='LEFT'?Math.max(0,a-(a===b?1:0)):Math.min(target.value.length,b+(a===b?1:0));target.setSelectionRange(pos,pos);return;
      }
      let text=value,start=a,end=b,offset;
      if(value==='BACK'){text='';start=a===b?Math.max(0,a-1):a;}
      else if(window.ChocoLabMathKeyboard.plainIntegral(value,target.value.slice(a,b))){
        const item=window.ChocoLabMathKeyboard.plainIntegral(value,target.value.slice(a,b));text=item.text;offset=item.offset;
      } else if(value.endsWith('(')){
        const selection=target.value.slice(a,b);text=value+selection+')';offset=value.length+selection.length;
      } else if(value==='^'){text='^()';offset=2;}
      else if(value==='/'){text='/';}
      if(target.value.length-(end-start)+text.length>target.maxLength)return;
      target.setRangeText(text,start,end,'end');
      if(offset!==undefined)target.setSelectionRange(start+offset,start+offset);
    }
    invalidate();
  }
  function initEdoEditors(){
    fillEdoKeys();
    editorNames.forEach(key=>{
      for(const el of [plainEditor(key),mathEditor(key)])el.addEventListener('focus',()=>setActive(key));
      // No corregir las primas del teclado físico: MathLive las convierte a LaTeX.
      mathEditor(key).addEventListener('input',()=>invalidate());
      mathEditor(key).addEventListener('paste',event=>{
        const text=event.clipboardData?.getData('text/plain');
        if(!text||text.includes('\\'))return;
        event.preventDefault();mathEditor(key).insert(toLatex(text),{format:'latex',selectionMode:'after'});invalidate();
      });
    });
    const keyboard=$('edo-keyboard');
    // No perder el cursor ni la selección al tocar una tecla del teclado virtual.
    $('edo-equation-fields').addEventListener('pointerdown',event=>{
      if(event.target.closest('[data-edo-key],[data-edo-insert],[data-edo-keys],[data-edo-keyboard],#edo-keyboard-close'))event.preventDefault();
    });
    keyboard.addEventListener('click',event=>{
      const tab=event.target.closest('[data-edo-keys]'),btn=event.target.closest('[data-edo-key]');
      if(tab){fillEdoKeys(tab.dataset.edoKeys);focusEditor(activeEditor);}
      if(btn)insertKey(activeEditor,btn.dataset.edoKey);
    });
    document.querySelectorAll('[data-edo-keyboard]').forEach(btn=>btn.addEventListener('click',()=>openKeyboard(btn.dataset.edoKeyboard)));
    $('edo-keyboard-close').addEventListener('click',()=>{closeKeyboard();focusEditor(activeEditor);});
    keyboard.addEventListener('keydown',event=>{if(event.key==='Escape'){closeKeyboard();focusEditor(activeEditor);}});
    // app.js ya carga MathLive una sola vez (local y luego CDN). No duplicarlo.
    customElements.whenDefined('math-field').then(()=>{
      if(typeof mathEditor('equation').insert!=='function')return;
      const focused=editorNames.find(key=>document.activeElement===plainEditor(key));
      for(const key of editorNames){
        const mf=mathEditor(key),plain=plainEditor(key);
        mf.setAttribute('virtual-keyboard-mode','manual');mf.mathVirtualKeyboardPolicy='manual';mf.setAttribute('smart-fence','');
        window.ChocoLabMathKeyboard.configure(mf,true);
        mf.value=toLatex(plain.value);
        mf.hidden=false;plain.hidden=true;
        document.querySelector(`label[for="edo-${key}"]`).htmlFor=mf.id;
      }
      visualEditor=true;syncRequired();
      if(focused&&!$('view-edo-ejercicio').hidden)focusEditor(focused);
    });
  }

  function formula(data) {
    const node = make('div', '', 'edo-math');
    // La API genera MathML a partir de símbolos y funciones admitidos por el analizador.
    const math = document.createElementNS('http://www.w3.org/1998/Math/MathML', 'math');
    math.innerHTML = data.mathml;
    node.append(math);
    node.title = data.text;
    return node;
  }

  function showError(id, message = '') {
    const element = $(id);
    element.textContent = message;
    element.hidden = !message;
  }

  function invalidate() {
    activeRequest?.abort();
    activeRequest = null;
    $('edo-submit').disabled = false;
    $('edo-resample').disabled = false;
    $('edo-progress').textContent = '';
    $('edo-results').hidden = true;
    showError('edo-error');
    solvedInput = currentPlot = null;
  }

  function changeMethod() {
    invalidate();
    const key = $('edo-method').value;
    const config = methods[key];
    const isModel = Boolean(config.fields);
    $('edo-method-hint').textContent = config.hint;
    $('edo-equation-fields').hidden = isModel;
    closeKeyboard(); setActive('equation');
    $('edo-equation').placeholder = config.equation ?? '';
    $('edo-model-fields').hidden = !isModel;
    $('edo-model-fields').replaceChildren();
    $('edo-submit').textContent = config.action ?? (isModel ? 'Resolver modelo' : 'Resolver ecuación');
    const known = key === 'comprobar' || key === 'reduccion' || key === 'variacion' || key === 'auto2';
    $('edo-known-wrap').hidden = !known;
    syncRequired();
    $('edo-known-label').textContent = key === 'comprobar' ? 'Función o relación propuesta' :
      'Solución homogénea conocida' + (['comprobar','reduccion'].includes(key) ? '' : ' (opcional)');
    $('edo-known-hint').textContent = key === 'comprobar' ? 'Ejemplo: y = exp(x), o x²+y²=4.' :
      'Escribe una función explícita de la variable independiente.';
    $('edo-known').placeholder = config.known ?? 'y = x²';
    for (const [name, label, sample] of config.fields ?? []) {
      const wrapper = make('div');
      const caption = make('label', label);
      const field = make('input');
      field.id = caption.htmlFor = 'edo-model-' + name;
      field.name = name;
      field.required = true;
      field.inputMode = 'text';
      field.maxLength = 60;
      field.placeholder = sample;
      field.autocomplete = 'off';
      wrapper.append(caption, field);
      $('edo-model-fields').append(wrapper);
    }
  }

  function openGroup(nextGroup) {
    const section = sections[nextGroup];
    if (group !== nextGroup) {
      group = nextGroup;
      $('edo-title').textContent = $('edo-crumb').textContent = section.title;
      $('edo-section-hint').textContent = section.hint;
      $('edo-method-label').textContent = group === 'modelos' ? 'Modelo' : 'Método';
      $('edo-method').replaceChildren(...section.methods.map(key => new Option(methods[key].name, key)));
      resetEditors();
      changeMethod();
    }
    $('edo-title').focus({preventScroll:true});
  }

  function example() {
    const config = methods[$('edo-method').value];
    invalidate();
    if (config.fields) {
      for (const [name, , value] of config.fields) $('edo-model-' + name).value = value;
      $('edo-model-' + config.fields[0][0]).focus();
    } else {
      setEditor('equation',config.equation);
      setEditor('conditions',config.conditions ?? '');
      setEditor('known',config.known ?? '');
      focusEditor('equation');
    }
  }

  function clearInput() {
    resetEditors();
    $('edo-model-fields').querySelectorAll('input').forEach(input => input.value = '');
    invalidate();
    const first = $('edo-model-fields').querySelector('input') ?? editor('equation');
    first.focus();
  }

  function payload() {
    const key = $('edo-method').value, config = methods[key];
    const data = {group, method:config.key ?? key};
    if (config.fields) {
      for (const [name] of config.fields) data[name] = $('edo-model-' + name).value;
    } else {
      data.equation = readEditor('equation');
      data.conditions = readEditor('conditions');
      data.known = $('edo-known-wrap').hidden ? '' : readEditor('known');
    }
    return data;
  }

  function stepList(id, steps) {
    const list = $(id);
    list.replaceChildren(...steps.map(step => {
      const row = make('li');
      const content = make('div');
      content.append(make('h3', step.title), make('p', step.detail), ...step.math.map(formula));
      row.append(content);
      return row;
    }));
  }

  function render(result) {
    $('edo-result-title').textContent = result.title;
    $('edo-original').replaceChildren(formula(result.equation));
    $('edo-facts').replaceChildren(...result.facts.map(([key,value]) => {
      const item = make('span');
      item.append(make('b', key), document.createTextNode(' · ' + value));
      return item;
    }));
    $('edo-solutions').replaceChildren(...result.solutions.map(entry => {
      const card = make('div', '', 'edo-answer');
      card.append(make('strong', entry.label), formula(entry.formula));
      return card;
    }));
    $('edo-notes').replaceChildren(...result.notes.map(note => make('p', note)));
    stepList('edo-steps', result.steps);
    stepList('edo-checks', result.checks);
    $('edo-verification').hidden = $('edo-go-check').hidden = !result.checks.length;
    $('edo-chart-panel').hidden = $('edo-go-plot').hidden = !result.plot;
    $('edo-field').checked = false;
    $('edo-source').textContent = result.source ? 'Material de referencia · ' + result.source : '';
    $('edo-results').hidden = false;
    if (result.plot) preparePlot(result.plot);
    $('edo-result-title').focus();
  }

  function preparePlot(plot) {
    currentPlot = plot;
    $('edo-range-a').value = plot.range[0];
    $('edo-range-b').value = plot.range[1];
    $('edo-field-toggle').hidden = !plot.field;
    $('edo-plot-hint').textContent = [
      plot.implicit ? 'La gráfica aproxima el nivel implícito. El dato inicial marca el punto de la rama local.' : '',
      plot.sample ? 'Los valores de las constantes muestran curvas de ejemplo de la familia.' : ''
    ].filter(Boolean).join(' ');
    drawPlot();
  }

  function drawPlot() {
    if (!currentPlot || $('view-edo-ejercicio').hidden) return;
    if (!window.Plotly) {
      showError('edo-plot-error', 'No se pudo cargar Plotly. Revisa que exista static/vendor/plotly.min.js.');
      return;
    }
    const theme = getComputedStyle(document.body);
    const css = name => theme.getPropertyValue(name).trim();
    const palette = [css('--accent'), '#3b8b84', '#9b69bf', '#517cb4', '#9b783f', '#b34d6a'];
    const traces = [];
    if ($('edo-field').checked && currentPlot.field) {
      const item = currentPlot.field;
      traces.push({type:'scatter', mode:'lines', x:item.x, y:item.y, name:item.name,
        line:{color:css('--ink-muted'), width:1}, opacity:.4, hoverinfo:'skip'});
    }
    const colors = new Map();
    for (const item of currentPlot.traces) {
      if (!colors.has(item.name)) colors.set(item.name, palette[colors.size % palette.length]);
      const color = colors.get(item.name);
      if (item.kind === 'contour') {
        traces.push({type:'contour', x:item.x, y:item.y, z:item.z, name:item.name, showlegend:item.legend,
          contours:{start:0,end:0,size:1,coloring:'none'}, line:{color,width:2}, showscale:false, hoverinfo:'skip'});
      } else if (item.kind === 'points') {
        traces.push({type:'scatter', mode:'markers', x:item.x, y:item.y, name:item.name,
          marker:{size:9,color:css('--ink'),line:{width:1,color:css('--surface')}}});
      } else {
        traces.push({type:'scatter', mode:'lines', x:item.x, y:item.y, name:item.name,
          line:{color,width:2.5}, legendgroup:item.name, showlegend:item.legend, connectgaps:false});
      }
    }
    const gridcolor = css('--border');
    const [x,y] = currentPlot.axes;
    Plotly.react($('edo-plot'), traces, {
      paper_bgcolor:'transparent', plot_bgcolor:'transparent', font:{color:css('--ink'),size:12},
      margin:{t:16,r:20,l:61,b:53}, xaxis:{title:{text:x},gridcolor},
      yaxis:{title:{text:y},gridcolor}, legend:{orientation:'h',y:-.21},
      hovermode:'closest'
    }, {responsive:true,displaylogo:false,scrollZoom:true}).catch(() => {
      showError('edo-plot-error', 'No se pudo dibujar la gráfica en este navegador.');
    });
  }

  async function calculate(event, resample = false) {
    event.preventDefault();
    if (resample && !solvedInput) return;
    if (!resample) {
      invalidate();
      if(group!=='modelos'&&!readEditor('equation')){showError('edo-error','Escribe la ecuación diferencial.');focusEditor('equation');return;}
      if(group!=='modelos'&&['comprobar','reduccion'].includes($('edo-method').value)&&!readEditor('known')){showError('edo-error','Escribe la función o solución conocida.');focusEditor('known');return;}
    }
    const errorId = resample ? 'edo-plot-error' : 'edo-error';
    showError(errorId);
    activeRequest?.abort();
    const request = new AbortController();
    activeRequest = request;
    const submit = $(resample ? 'edo-resample' : 'edo-submit');
    submit.disabled = true;
    if (!resample) $('edo-progress').textContent = 'Calculando…';
    const data = resample ? {...solvedInput, range:[$('edo-range-a').value, $('edo-range-b').value]} : payload();
    try {
      const response = await fetch('/api/edo/calcular', {method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify(data), signal:request.signal});
      const result = await response.json();
      if (request !== activeRequest) return;
      if (!response.ok || !result.ok) throw new Error(result.error ?? 'No se pudo calcular la ecuación.');
      if (resample) {
        if (result.plot) preparePlot(result.plot);
        else showError(errorId, 'No hay curvas que graficar en el intervalo indicado.');
      } else {
        solvedInput = data;
        render(result);
      }
    } catch (error) {
      if (request !== activeRequest || error.name === 'AbortError') return;
      showError(errorId, error instanceof TypeError ? 'No hay conexión con ChocoLab. Revisa que siga abierto.' : error.message);
    } finally {
      if (request === activeRequest) {
        submit.disabled = false;
        $('edo-progress').textContent = '';
        activeRequest = null;
      }
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    initEdoEditors();
    $('edo-method').addEventListener('change', changeMethod);
    $('edo-example').addEventListener('click', example);
    $('edo-clear').addEventListener('click', clearInput);
    $('edo-form').addEventListener('input', event => { if (event.target.id !== 'edo-method') invalidate(); });
    $('edo-form').addEventListener('submit', calculate);
    $('edo-plot-form').addEventListener('submit', event => calculate(event, true));
    $('edo-field').addEventListener('change', drawPlot);
    document.addEventListener('click', event => {
      const view = event.target.closest('[data-view]');
      if (view?.dataset.view.startsWith('edo-')) {
        $('nav-complementary').classList.add('is-current');
        $('nav-complementary').setAttribute('aria-current', 'page');
        if (view.dataset.edoGroup) {
          openGroup(view.dataset.edoGroup);
          requestAnimationFrame(drawPlot);
        } else $('edo-catalog-title').focus({preventScroll:true});
      }
      const button = event.target.closest('[data-edo-insert]');
      if (button) insertKey('equation',button.dataset.edoInsert);
      const jump = event.target.closest('[data-edo-jump]');
      if (jump) $(jump.dataset.edoJump).focus();
    });
    new MutationObserver(drawPlot).observe(document.body, {attributes:true, attributeFilter:['data-theme']});
  });
})();
