'use strict';
(() => {
  const $ = id => document.getElementById(id);
  const {groups, operations} = window.ChocoLabAV;
  const mathNS = 'http://www.w3.org/1998/Math/MathML';
  let fields = new Map();
  let visual = false;
  let active = null;
  let currentRequest = null;
  let currentPlot = null;

  function make(tag, text, className) {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = text;
    if (className) el.className = className;
    return el;
  }

  function formula(data) {
    if (!data.mathml) return make('span',data.text,'av-math-text');
    // SymPy may serialize a named mathematical entity such as &theta;.
    const holder = document.createElement('template');
    holder.innerHTML = data.mathml;
    const math = holder.content.firstElementChild;
    if (math?.namespaceURI === mathNS) return math;
    return make('span',data.text,'av-math-text');
  }

  function toLatex(text) {
    if (text.includes('\\')) return text;
    return text.replace(/(?<![A-Za-z])(?:pi|theta|rho|phi)(?![A-Za-z])/g, name=>'\\'+name+' ')
      .replace(/[πθρφ]/g, s=>({'π':'\\pi ','θ':'\\theta ','ρ':'\\rho ','φ':'\\phi '})[s])
      .replace(/(?:arcsin|arccos|arctan|log10|sqrt|exp|abs|sec|csc|cot|asin|acos|atan|sin|sen|cos|tan|ln|log)(?=\s*\()/g, name=>{
        if (['sqrt','exp','abs','log10','asin','acos','atan'].includes(name)) return '\\operatorname{'+name+'}';
        return '\\'+(name==='sen'?'sin':name)+' ';
      })
      .replace(/\^\(([^()]+)\)/g,'^{$1}').replace(/\^(\d{2,})/g,'^{$1}')
      .replace(/[⁰¹²³⁴⁵⁶⁷⁸⁹]+/g, s=>'^{'+[...s].map(q=>'⁰¹²³⁴⁵⁶⁷⁸⁹'.indexOf(q)).join('')+'}')
      .replace(/\*/g,'\\cdot ');
  }

  function plainInput(model, id) {
    const input = make('input',undefined,'formula-plain');
    input.id = id;
    input.type = 'text';
    input.autocomplete = 'off';
    input.autocapitalize = 'off';
    input.spellcheck = false;
    input.maxLength = 1000;
    input.placeholder = model.example || '';
    return input;
  }

  function upgrade(model) {
    if (model.math || model.element.tagName !== 'INPUT') return;
    const text = model.element;
    const editor = document.createElement('math-field');
    editor.id = text.id + '-math';
    editor.className = 'formula-math';
    editor.setAttribute('aria-label',model.accessible);
    editor.setAttribute('virtual-keyboard-mode','manual');
    editor.setAttribute('smart-fence','');
    if (model.optional) editor.setAttribute('aria-required','false');
    else editor.setAttribute('aria-required','true');
    text.before(editor);
    window.ChocoLabMathKeyboard.configure(editor);
    editor.value = toLatex(text.value);
    editor.addEventListener('paste',event=>{
      const pasted = event.clipboardData?.getData('text/plain');
      if (!pasted) return;
      event.preventDefault();
      editor.insert(toLatex(pasted),{format:'latex',selectionMode:'after'});
      clearResult();
    });
    const focused = document.activeElement === text;
    text.hidden = true;
    model.labelElement.htmlFor = editor.id;
    model.element = editor;
    model.math = true;
    bindEditor(model);
    if (focused) editor.focus({preventScroll:true});
  }

  function bindEditor(model) {
    model.element.addEventListener('focus',()=>setActive(model));
    model.element.addEventListener('input',clearResult);
  }

  function makeField(config, values, group) {
    const container = make('div',undefined,'av-field');
    const id = 'av-field-'+config.name;
    const label = make('label',config.label);
    label.htmlFor = id;
    container.append(label);
    const model = {...config, labelElement:label, accessible:group?group+' · '+config.label:config.label};
    fields.set(config.name,model);
    if (config.values) {
      const select = make('select');
      select.id = id;
      for (const [value,title] of config.values) {
        const option = make('option',title);
        option.value = value;
        select.append(option);
      }
      select.value = config.values.some(q=>q[0]===values[config.name]) ? values[config.name] : config.value;
      select.addEventListener('change',()=>{
        const next = readFields();
        if (config.name==='kind') {
          delete next.system;
          delete next.quantity;
          for (const key of ['Ia','Ib','Ja','Jb','Ka','Kb']) delete next[key];
        } else if (config.name==='system') {
          for (const key of ['Ia','Ib','Ja','Jb','Ka','Kb']) delete next[key];
        } else if (config.name==='mode' && ['plano','recta','cadena','tangente'].includes($('av-operation').value)) {
          for (const key of ['f','Bx','By','Bz','Sx','Sy','Sz','Pz']) delete next[key];
        }
        build(next);
        fields.get(config.name).element.focus({preventScroll:true});
      });
      container.append(select);
      model.element = select;
      return container;
    }
    const wrap = make('div',undefined,'math-input-wrap av-input');
    const editor = plainInput(model,id);
    editor.value = values[config.name] || '';
    editor.setAttribute('aria-label', model.accessible);
    if (!config.optional) editor.setAttribute('aria-required','true');
    const button = make('button','⌨','icon-btn');
    button.type = 'button';
    button.title = 'Teclado matemático';
    button.setAttribute('aria-label','Teclado de '+model.accessible);
    button.setAttribute('aria-controls','av-keyboard');
    button.setAttribute('aria-expanded','false');
    button.addEventListener('pointerdown',event=>event.preventDefault());
    button.addEventListener('click',()=>{
      const hide = active===model && !$('av-keyboard').hidden;
      setActive(model);
      $('av-keyboard').hidden = hide;
      if (!hide) placeKeyboard(model);
      updateKeyTarget();
      model.element.focus({preventScroll:true});
    });
    wrap.append(editor,button);
    container.append(wrap);
    model.element = editor;
    model.button = button;
    bindEditor(model);
    return container;
  }

  function readFields() {
    return Object.fromEntries([...fields].map(([key,m])=>[key,m.element.value]));
  }

  function build(values={}, example=false) {
    closeKeyboard();
    clearResult();
    fields = new Map();
    active = null;
    const [name,hint,theory,rules,source,layout] = operations[$('av-operation').value];
    $('av-input-hint').textContent = hint;
    $('av-theory-text').textContent = theory;
    $('av-theory-formula').replaceChildren(...rules.map(q=>make('p',q)));
    $('av-source').textContent = source;
    if (example) values = readChoices(values);
    const configs = layout(values);
    const fieldset = $('av-fields');
    fieldset.after($('av-keyboard'));
    fieldset.replaceChildren(...configs.map(group=>{
      if (!group.items) {
        const inputValues = example && !group.values ? {...values,[group.name]:group.example} : values;
        return makeField(group,inputValues);
      }
      const box = make('fieldset',undefined,'av-fieldset');
      const content = make('div',undefined,'av-components');
      box.append(make('legend',group.label),content);
      for (const item of group.items) {
        content.append(makeField(item,example?{[item.name]:item.example}:values,group.label));
      }
      return box;
    }));
    if (visual) for (const model of fields.values()) upgrade(model);
    $('av-operation').setAttribute('aria-label','Ejercicio de '+$('av-title').textContent);
    $('av-submit').title = name;
  }

  function readChoices(values) {
    const config = operations[$('av-operation').value][5](values);
    return Object.fromEntries(config.filter(q=>q.values).map(q=>[q.name,values[q.name] || q.value]));
  }

  function placeKeyboard(model) {
    const field = model.element.closest('.av-field');
    const row = field.closest('.av-fieldset') || field;
    if (row.nextElementSibling!==$('av-keyboard')) row.after($('av-keyboard'));
  }

  function setActive(model) {
    active = model;
    if (!$('av-keyboard').hidden) placeKeyboard(model);
    updateKeyTarget();
  }

  function updateKeyTarget() {
    $('av-keyboard-target').textContent = active ? 'Editando '+active.accessible : '';
    for (const model of fields.values()) {
      model.button?.setAttribute('aria-expanded',String(model===active && !$('av-keyboard').hidden));
    }
  }

  function closeKeyboard() {
    $('av-keyboard').hidden = true;
    updateKeyTarget();
  }

  const mathAdds = {'theta':'\\theta','rho':'\\rho','phi':'\\phi','sec(':'\\sec(#0)','csc(':'\\csc(#0)','cot(':'\\cot(#0)'};
  const sharedKeys = () => window.ChocoLabMathKeyboard;
  const extras = {
    basic:[['y','y'],['z','z'],['t','t'],['←','LEFT'],['→','RIGHT']],
    functions:[['sec','sec('],['csc','csc('],['cot','cot('],['←','LEFT'],['→','RIGHT']],
    letters:[['θ','theta'],['ρ','rho'],['φ','phi'],['←','LEFT'],['→','RIGHT'],['⌫','BACK']],
    symbols:[['θ','theta'],['ρ','rho'],['φ','phi'],['←','LEFT'],['→','RIGHT']]
  };

  function showKeys(tab) {
    document.querySelectorAll('[data-av-tab]').forEach(button=>{
      const selected = button.dataset.avTab === tab;
      button.classList.toggle('active',selected);
      button.setAttribute('aria-pressed',String(selected));
    });
    const keys = new Map([...sharedKeys().keys[tab].filter(([,value])=>!value.startsWith('INT')),...extras[tab]]);
    $('av-keys').replaceChildren(...[...keys].map(([label,value])=>{
      const button = make('button',label,'kbd-key');
      button.type = 'button';
      button.dataset.avKey = value;
      button.title = label==='⌫'?'Borrar carácter':'Insertar '+label;
      return button;
    }));
  }

  function insert(value) {
    if (!active) return;
    const editor = active.element;
    editor.focus({preventScroll:true});
    if (value==='CLEAR') editor.value = '';
    else if (active.math) {
      const commands = {BACK:'deleteBackward',LEFT:'moveToPreviousChar',RIGHT:'moveToNextChar'};
      if (commands[value]) editor.executeCommand(commands[value]);
      else editor.insert(mathAdds[value] || sharedKeys().latex[value] || toLatex(value),{format:'latex',selectionMode:'placeholder'});
    } else {
      const start = editor.selectionStart,end = editor.selectionEnd;
      if (value==='LEFT'||value==='RIGHT') {
        const cursor = value==='LEFT' ? Math.max(0,start-(start===end)) : Math.min(editor.value.length,end+(start===end));
        editor.setSelectionRange(cursor,cursor);
        return;
      }
      if (value==='BACK') editor.setRangeText('',start===end?Math.max(0,start-1):start,end,'end');
      else if (value.endsWith('(') || value==='^') {
        const prefix = value==='^'?'^(':value;
        const selection = editor.value.slice(start,end);
        editor.setRangeText(prefix+selection+')',start,end,'end');
        const cursor = start+prefix.length+selection.length;
        editor.setSelectionRange(cursor,cursor);
      } else editor.setRangeText(value,start,end,'end');
    }
    clearResult();
  }

  function showError(message='') {
    $('av-error').hidden = !message;
    $('av-error').textContent = message;
  }

  function clearResult() {
    currentRequest?.abort();
    currentRequest = null;
    currentPlot = null;
    $('av-submit').disabled = false;
    $('av-progress').textContent = '';
    $('av-results').hidden = true;
    showError();
  }

  function steps(id, entries) {
    $(id).replaceChildren(...entries.map(entry=>{
      const li = make('li');
      li.append(make('h3',entry.title),make('p',entry.text));
      for (const item of entry.math) li.append(formula(item));
      return li;
    }));
  }

  function render(result) {
    $('av-result-title').textContent = result.title;
    $('av-answers').replaceChildren(...result.answers.map(answer=>{
      const card = make('div',undefined,'av-answer');
      card.append(make('strong',answer.label),formula(answer.value));
      return card;
    }));
    $('av-notes').replaceChildren(...result.notes.map(note=>make('li',note)));
    $('av-notes').hidden = !result.notes.length;
    steps('av-steps',result.steps);
    steps('av-checks',result.checks);
    $('av-development').hidden = !result.steps.length;
    $('av-verification').hidden = !result.checks.length;
    $('av-table-panel').hidden = !result.table.headers;
    $('av-plot-panel').hidden = !result.plot.traces?.length;
    if (result.table.headers) {
      const head = make('thead'), labels = make('tr'), body = make('tbody');
      for (const label of result.table.headers) {
        const th = make('th',label);
        th.scope = 'col';
        labels.append(th);
      }
      head.append(labels);
      for (const row of result.table.rows) {
        const tr = make('tr');
        for (const cell of row) {
          const td = make('td');
          td.append(formula(cell));
          tr.append(td);
        }
        body.append(tr);
      }
      $('av-table').replaceChildren(head,body);
    }
    document.querySelectorAll('[data-av-jump]').forEach(button=>button.hidden=$(button.dataset.avJump).hidden);
    $('av-results').hidden = false;
    closeKeyboard();
    $('av-result-title').focus({preventScroll:true});
    $('av-result-title').scrollIntoView({block:'start',behavior:'smooth'});
    currentPlot = result.plot.traces?.length ? result.plot : null;
    if (currentPlot) requestAnimationFrame(drawPlot);
    else window.Plotly?.purge($('av-plot'));
  }

  function isometric(trace) {
    if (!trace.z) return trace;
    const points = [];
    const add = (a,b,c)=>points.push([a,b,c].every(Number.isFinite)?
      [(a-b)/Math.sqrt(2),(2*c-a-b)/Math.sqrt(6)]:[null,null]);
    if (trace.type==='surface') {
      const height = trace.z.length,width = trace.z[0].length;
      for (let i=0;i<height;i+=Math.max(1,Math.floor((height-1)/8))) {
        for (let j=0;j<width;j++) add(trace.x[i][j],trace.y[i][j],trace.z[i][j]);
        add(null,null,null);
      }
      for (let j=0;j<width;j+=Math.max(1,Math.floor((width-1)/8))) {
        for (let i=0;i<height;i++) add(trace.x[i][j],trace.y[i][j],trace.z[i][j]);
        add(null,null,null);
      }
    } else {
      trace.x.forEach((a,i)=>add(a,trace.y[i],trace.z[i]));
    }
    return {type:'scatter',mode:trace.mode || 'lines',name:trace.name,connectgaps:false,
      x:points.map(q=>q[0]),y:points.map(q=>q[1])};
  }

  async function drawPlot() {
    const plot = currentPlot;
    if (!plot || $('view-av-ejercicio').hidden) return;
    $('av-plot-title').textContent = plot.title;
    $('av-plot-status').textContent = '';
    const style = getComputedStyle(document.body);
    const color = key=>style.getPropertyValue(key).trim();
    const axes = name=>({title:{text:name},gridcolor:color('--grid'),zerolinecolor:color('--border')});
    const layout = {
      autosize:true, margin:{t:18,r:20,b:45,l:52}, paper_bgcolor:color('--surface'), plot_bgcolor:color('--surface'),
      font:{color:color('--ink')}, colorway:[color('--accent'),'#0b8583','#d18a32','#926ccb','#55813a','#5d86be'],
      legend:{orientation:'h',y:-.14}, xaxis:axes('x'), yaxis:{...axes('y'),scaleanchor:'x',scaleratio:1},
      scene:{xaxis:axes('x'),yaxis:axes('y'),zaxis:axes('z'),aspectmode:'data'}
    };
    const node = $('av-plot');
    const config = {responsive:true,displaylogo:false,scrollZoom:false};
    try {
      if (!window.Plotly) throw new Error();
      await window.Plotly.react(node,plot.traces,layout,config);
    } catch (error) {
      if (currentPlot!==plot) return;
      if (window.Plotly && plot.traces.some(trace=>trace.z)) {
        try {
          window.Plotly.purge(node);
          await window.Plotly.newPlot(node,plot.traces.map(isometric),{
            ...layout,xaxis:axes('Proyección horizontal'),yaxis:{...layout.yaxis,title:{text:'Proyección vertical'}}
          },config);
          if (currentPlot===plot) $('av-plot-status').textContent = 'Vista isométrica en 2D. La vista 3D necesita WebGL.';
          return;
        } catch (_) { /* Mostrar el estado si tampoco está disponible la vista plana. */ }
      }
      if (currentPlot===plot) $('av-plot-status').textContent = 'La gráfica no pudo mostrarse en este navegador.';
    }
  }

  async function submit(event) {
    event.preventDefault();
    clearResult();
    for (const model of fields.values()) {
      if (!model.optional && !model.element.value.trim()) {
        showError('Completa '+model.accessible+'.');
        model.element.focus();
        return;
      }
    }
    const data = {operation:$('av-operation').value,...readFields()};
    const controller = new AbortController();
    currentRequest = controller;
    $('av-submit').disabled = true;
    $('av-progress').textContent = 'Calculando…';
    try {
      const response = await fetch('/api/av/calcular',{
        method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data),signal:controller.signal
      });
      const result = await response.json();
      if (currentRequest!==controller) return;
      if (!result.ok) {
        const [key,detail] = result.error.split(' · ',2);
        throw new Error(fields.has(key)&&detail ? fields.get(key).accessible+' · '+detail : result.error);
      }
      render(result);
    } catch (error) {
      if (currentRequest!==controller) return;
      showError(error instanceof TypeError ? 'Comprueba que ChocoLab siga abierto y vuelve a intentar.' : error.message);
    } finally {
      if (currentRequest===controller) {
        currentRequest = null;
        $('av-submit').disabled = false;
        $('av-progress').textContent = '';
      }
    }
  }

  function openGroup(key) {
    const [name,description,choices] = groups[key];
    $('av-title').textContent = $('av-breadcrumb').textContent = name;
    $('av-group-description').textContent = description;
    $('av-operation').replaceChildren(...choices.map(id=>{
      const option = make('option',operations[id][0]);
      option.value = id;
      return option;
    }));
    build();
    $('av-title').focus({preventScroll:true});
  }

  document.addEventListener('DOMContentLoaded',()=>{
    const keyboard = $('av-keyboard');
    document.querySelectorAll('[data-av-group]').forEach(button=>{
      button.addEventListener('click',()=>openGroup(button.dataset.avGroup));
    });
    document.querySelectorAll('[data-view="av-catalogo"]').forEach(button=>{
      button.addEventListener('click',()=>{closeKeyboard();$('av-catalog-title').focus({preventScroll:true});});
    });
    $('av-operation').addEventListener('change',()=>build());
    $('av-example').addEventListener('click',()=>build(readFields(),true));
    $('av-clear').addEventListener('click',()=>{
      build(readChoices(readFields()));
      [...fields.values()].find(m=>m.button)?.element.focus();
    });
    $('av-form').addEventListener('submit',submit);
    showKeys('basic');
    keyboard.addEventListener('pointerdown',event=>{
      if (event.target.closest('button')) event.preventDefault();
    });
    keyboard.addEventListener('click',event=>{
      const button = event.target.closest('button');
      if (button?.dataset.avTab) showKeys(button.dataset.avTab);
      if (button?.dataset.avKey) insert(button.dataset.avKey);
    });
    $('av-keyboard-close').addEventListener('click',()=>{closeKeyboard();active?.element.focus({preventScroll:true});});
    $('av-form').addEventListener('keydown',event=>{if(event.key==='Escape'&&!keyboard.hidden){closeKeyboard();active?.element.focus({preventScroll:true});}});
    document.querySelectorAll('[data-av-jump]').forEach(button=>{
      button.addEventListener('click',()=>{
        const section = $(button.dataset.avJump);
        section.focus({preventScroll:true});
        section.scrollIntoView({block:'start',behavior:'smooth'});
      });
    });
    new MutationObserver(drawPlot).observe(document.body,{attributes:true,attributeFilter:['data-theme']});
    customElements.whenDefined('math-field').then(()=>{
      if (typeof customElements.get('math-field').prototype.insert !== 'function') return;
      visual = true;
      for (const model of fields.values()) upgrade(model);
    });
  });
})();
