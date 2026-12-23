'use strict';
const $=id=>document.getElementById(id);
const esc=v=>String(v??'').replace(/[<>&"']/g,c=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;',"'":'&#39;'}[c]));
const fr=(n,d=0)=>Number(n).toLocaleString('fr-FR',{minimumFractionDigits:d,maximumFractionDigits:d});
const pct=(x,d=1)=>x==null?'—':fr(x/100,d)+' %';
const fmt=n=>n==null?'—':fr(n);
const delta=(x,d=1)=>x==null?'—':`${x>0?'+':''}${fr(x/100,d)} pt${Math.abs(x)>100?'s':''}`;
const duration=ms=>{
    if(ms==null)return '—';
    let s=Math.floor(ms/1000),m=Math.floor(s/60),h=Math.floor(m/60),d=Math.floor(h/24);
    return d?`${d} j ${h%24} h ${m%60} min`:h?`${h} h ${String(m%60).padStart(2,'0')} min`:`${m} min ${String(s%60).padStart(2,'0')} s`;
};
const date=(t,long=false)=>t?new Date(t*1000).toLocaleString('fr-FR',{timeZone:'Europe/Paris',day:'2-digit',month:'short',...(long?{year:'numeric'}:{}),hour:'2-digit',minute:'2-digit',second:'2-digit'}):'—';
const hour=t=>new Date(t*1000).toLocaleTimeString('fr-FR',{timeZone:'Europe/Paris'});
const dataSize=n=>n>=1048576?fr(n/1048576,1)+' Mio':fr(n/1024,1)+' Kio';
const avg=arr=>arr.length?arr.reduce((s,n)=>s+n,0)/arr.length:null;
const last=arr=>arr?.[arr.length-1];
const NAMES=['Logique','Mémoire','Prédiction','Adaptation','Itinéraire','Analogie','Défi variable','Généraliste'];
const TASKS=[
    "Sélectionner la bonne parité parmi deux paires de bits selon le cinquième signal.",
    "Mémoriser deux valeurs à des adresses distinctes et les restituer après des distractions. Seules les lectures sont notées.",
    "Prédire le prochain bit d’une suite en combinant le bit courant, le précédent et un signal de contrôle.",
    "Identifier une polarité cachée qui peut s’inverser. L’étiquette du pas précédent est révélée après la décision.",
    "Retenir deux gains futurs et choisir une route selon le coût immédiat et un éventuel échange des branches. Les égalités sont exclues.",
    "Transférer la relation d’égalité ou de différence entre deux paires à partir d’une étiquette de référence.",
    "Apprendre une nouvelle composition de fonctions booléennes par cycle. Huit configurations sur 32 sont réservées au test.",
    "Un seul programme résout les sept épreuves. Chaque épreuve pèse le même poids dans la moyenne."
];
const FAMILIES=['Combinatoire','Automate','Seuils','Hybride'];
const BIRTH=['Fondateur','Immigration','Reconnexion','Opérateur','Ajout de porte','Retrait de porte','Sortie ou mémoire','Changement de famille','Greffe','Mutations multiples','Induction','Rappel de structure','Assemblage','Écriture conditionnelle'];
const COLORS=['#f5f5f5','#969696','#dedede','#757575'];
const DIAGRAM=['#a6e2ae','#93bbfa','#efbe83','#cca6ed'];
const SECTIONS=[['overview','Vue d’ensemble','grid'],['experiments','Expériences','chart'],['architectures','Architectures','circuit'],['lineage','Lignées','branch'],['archive','Archives','archive'],['system','Système','chip']];
const D={
speaker:'M3 9h4l5-4v14l-5-4H3z M16 8a6 6 0 0 1 0 8 M19 5a10 10 0 0 1 0 14',
mute:'M3 9h4l5-4v14l-5-4H3z M16 9l6 6M22 9l-6 6',
grid:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
chart:'M3 3v18h18M6 15l4-6 4 3 6-7',
circuit:'M3 4h5v5H3z M16 9h5v6h-5z M3 15h5v5H3z M8 6.5h2.5q1.5 0 1.5 1.5v8q0 1.5-1.5 1.5H8M12 12h4',
branch:'M6 8a2.5 2.5 0 1 1 0-5 2.5 2.5 0 1 1 0 5z M6 21a2.5 2.5 0 1 1 0-5 2.5 2.5 0 1 1 0 5z M18 8a2.5 2.5 0 1 1 0-5 2.5 2.5 0 1 1 0 5z M6 8v8M6 15c0-5 12 0 12-7',
archive:'M3 4h18v5H3z M5 9v11h14V9M10 13h4',
chip:'M5 5h14v14H5z M9 9h6v6H9z M9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3',
book:'M12 6C8 3 6 3 2 4v14c4-1 6-1 10 2 4-3 6-3 10-2V4c-4-1-6-1-10 2v14',
save:'M5 3h12l4 4v13H3V3z M7 3v6h9V3 M7 20v-7h10v7',
pause:'M8 5v14M16 5v14',
play:'M6 4l13 8-13 8z',
menu:'M3 6h18M3 12h18M3 18h18',
next:'M9 5l7 7-7 7',
arrow:'M3 12h17M14 5l7 7-7 7',
back:'M21 12H4M10 5l-7 7 7 7',
lock:'M5 10h14v11H5z M8 10V7a4 4 0 1 1 8 0v3 M12 14v3',
layers:'M12 3l10 5-10 5L2 8z M2 12l10 5 10-5M2 16l10 5 10-5',
pulse:'M2 12h5l3-9 4 18 3-9h5',
clock:'M12 3a9 9 0 1 0 .01 0M12 7v5l4 2',
speed:'M4 19a10 10 0 1 1 16 0M12 14l5-6M10 16a2 2 0 1 0 4 0 2 2 0 1 0-4 0',
download:'M12 3v12M7 10l5 5 5-5M4 16v4h16v-4',
refresh:'M20 5v6h-6M4 19v-6h6M5 8a8 8 0 0 1 15 3M4 13a8 8 0 0 0 15 3',
check:'M4 12l5 5L20 6',
target:'M12 3a9 9 0 1 0 .01 0M12 7a5 5 0 1 0 .01 0M12 11v2',
disk:'M4 4h16v16H4z M4 14h16m-12 3h1m3 0h1'
};
const icon=name=>`<svg class="icon" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><path d="${D[name]||D.grid}"/></svg>`;
const progress=(n,c='a')=>`<svg class="progress ${c}" viewBox="0 0 100 5" preserveAspectRatio="none" aria-hidden="true"><rect width="${Math.min(100,Math.max(0,n))}" height="5" rx="1"/></svg>`;
const metric=(name,value,meta,i)=>`<article class="metric"><div class="metricHead">${name}${icon(i)}</div><div class="metricValue">${value}</div><div class="metricMeta">${meta}</div></article>`;
const row=(label,value)=>`<div class="statRow"><span>${label}</span><span>${value}</span></div>`;
const title=(name,sub,extra='')=>`<div class="title"><div><h1>${name}</h1><p>${sub}</p></div><div class="filter">${extra}</div></div>`;
const heading=(name,sub='',extra='')=>`<div class="cardHeader"><div><h2>${name}</h2>${sub?`<p>${sub}</p>`:''}</div>${extra}</div>`;
const btn=(action,text,sym='',css='button')=>`<button class="${css}" data-action="${action}">${sym?icon(sym):''}${text}</button>`;
const link=(page,text)=>`<button class="textBtn" data-page="${page}">${text}${icon('arrow')}</button>`;
const select=(id,label,pairs,value)=>`<select id="${id}" aria-label="${label}">${pairs.map(([v,name])=>`<option value="${v}" ${String(v)===String(value)?'selected':''}>${name}</option>`).join('')}</select>`;
const cumulative=()=>state.info?.status?.version===131072;
const names=()=>cumulative()?['A · V2 cumulative','B · V1 héritage']:['A · Héritage','B · Témoin'];
const armSelector=()=>`<div class="segment" aria-label="Branche">${names().map((t,i)=>`<button class="arm${i}" data-arm="${i}" aria-pressed="${state.arm===i}">${t}</button>`).join('')}</div>`;
const taskSelector=()=>select('focus','Programme à examiner',[7,0,1,2,3,4,5,6].map(i=>[i,NAMES[i]]),state.focus);
const legend=(a=names()[0],b=names()[1])=>`<div class="legend"><span><i class="a"></i>${a}</span><span><i class="b dash"></i>${b}</span></div>`;
const state={page:'overview',arm:0,focus:7,window:50,signal:'ood',info:null,latest:null,series:[],picked:null,pinned:null,gate:null,history:null,mode:'milestones',phase:'all',since:null,extra:{},busy:false};
const armName=()=>names()[state.arm];
const active=()=>state.picked||state.inspection||state.latest;
const completedTransfers=()=>(state.extra.transfer||[]).filter(s=>s.epoch>=2&&s.epoch<Math.floor(state.info.status.gen/32768)&&s.epoch<1024);
const branch=()=>active()?.arms[state.arm];
const selected=()=>state.pinned?.leader||branch()?.leaders[state.focus];
const generation=()=>state.pinned?.gen??branch()?.gen;
const epochAt=g=>Math.max(0,Math.floor((g-1)/32768));
const trimId=id=>`#${id}`;
const tokenKey='darwin-auth';
let token=(location.hash.match(/^#([A-Za-z0-9_-]{43})$/)?.[1])||sessionStorage.getItem(tokenKey);
if (location.hash) history.replaceState(null,'',location.pathname);
let pollTimer,toastTimer,renderId=0,polling=false;
function toast(message,error=false){
    $('toast').hidden=false;
    $('toast').className=error?'bad':'';
    $('toast').textContent=message;
    clearTimeout(toastTimer);
    toastTimer=setTimeout(()=>{$('toast').hidden=true},5000);
}
function lock(message=''){
    token=null;
    clearTimeout(pollTimer);
    sessionStorage.removeItem(tokenKey);
    $('authError').textContent=message;
    $('login').hidden=false;
    $('shell').hidden=true;
    $('key').value='';
    $('modal').close();
    $('key').focus();
}
async function api(endpoint,method='GET',binary=false){
    const res=await fetch('/api/'+endpoint,{method,headers:{'Authorization':'Bearer '+token},cache:'no-store',signal:AbortSignal.timeout(18000)});
    if(res.status===401){lock('Clé absente ou incorrecte.');throw Error('Accès refusé')}
    if(!res.ok){
        let e=await res.json().catch(()=>({}));
        throw Error(({cooldown:'Une écriture vient de se terminer. Réessayez dans 30 secondes.',offline:'Le Pico est déconnecté.',hardware:'Vérifiez le circuit et la connexion du Pico.',alert:'Un signal est en cours. Arrêtez-le avant de continuer.',flash:'Échec de la sauvegarde en flash.',missing:'Ce relevé n’est plus disponible.'})[e.error]||'Réponse indisponible.');
    }
    return binary?res.arrayBuffer():res.json();
}
function download(name,data,type='application/json'){
    const url=URL.createObjectURL(new Blob([data],{type})),a=document.createElement('a');
    a.href=url;a.download=name;document.body.appendChild(a);a.click();a.remove();
    setTimeout(()=>URL.revokeObjectURL(url),5000);
}

function plot(data,key,showPct=true,unit='cycle'){
    const box=$('plot');
    if(!box)return;
    const hint=$('chartHint');
    const w=Math.max(254,Math.floor(box.getBoundingClientRect().width)), h=w<460?214:246;
    const points=data.map((p,i)=>({x:i,y:[p['a_'+key],p['b_'+key]],label:unit==='cycle'?p.epoch:p.phase,serial:p.serial}));
    if(!points.length){box.innerHTML='<div class="waiting">Premier cycle en cours…</div>';return}
    const padL=showPct?42:31,padR=13,padT=13,padB=32,max=showPct?10000:100;
    const min=showPct&&Math.min(...points.flatMap(d=>d.y))>=4000?4000:0;
    const X=i=>padL+(w-padR-padL)*(points.length>1?i/(points.length-1):.5);
    const Y=y=>padT+(h-padT-padB)*(max-y)/(max-min);
    const fmtV=y=>showPct?pct(y):fmt(y);
    let lines='',dots='',axis='';
    for(let i=0;i<5;i++){
        const v=min+(max-min)*i/4,y=Y(v);
        axis+=`<line class="back" x1="${padL}" y1="${y}" x2="${w-padR}" y2="${y}"/><text x="${padL-8}" y="${y+4}" text-anchor="end">${showPct?pct(v,0):fr(v)}</text>`;
    }
    const tickN=Math.max(2,Math.floor((w-padL)/69));
    const ticks=new Set(Array.from({length:tickN},(_,i)=>Math.round(i*(points.length-1)/(tickN-1))));
    for(let i of ticks){
        axis+=`<text x="${X(i)}" y="${h-7}" text-anchor="${points.length===1?'middle':i===0?'start':i===points.length-1?'end':'middle'}">${fmt(points[i].label)}</text>`;
    }
    for(let side of [1,0]){
        let d=points.map((p,i)=>`${i?'L':'M'}${X(i).toFixed(2)},${Y(p.y[side]).toFixed(2)}`).join(' ');
        lines+=`<path class="line" stroke="${COLORS[side]}" ${side?'stroke-dasharray="5 5"':''} d="${d}"/>`;
        for(let i=0;i<points.length;i++){
            if(points.length<=12||i===points.length-1)dots+=`<circle cx="${X(i)}" cy="${Y(points[i].y[side])}" r="${i===points.length-1?4:2.6}" fill="${COLORS[side]}" stroke="#000000" stroke-width="1.3"/>`;
        }
    }
    box.innerHTML=`<svg viewBox="0 0 ${w} ${h}" aria-label="Comparaison des deux branches par ${unit}">${axis}${lines}${dots}<g id="cursor"></g><rect x="0" y="0" width="${w}" height="${h}" fill="transparent" class="hit"/></svg>`;
    let cur=points.length-1;
    const show=(i,mark=true)=>{
        cur=Math.max(0,Math.min(points.length-1,i));
        const p=points[cur],x=X(cur);
        $('cursor').innerHTML=mark?`<line class="hoverLine" x1="${x}" x2="${x}" y1="${padT}" y2="${Y(min)}"/>`+p.y.map((y,j)=>`<circle cx="${x}" cy="${Y(y)}" r="4.5" stroke="${COLORS[j]}" stroke-width="2" fill="#000000"/>`).join(''):'';
        hint.innerHTML=`<span>${unit==='cycle'?'Cycle':'Génération'} ${fmt(p.label)} · relevé ${fmt(p.serial)}</span><span class="chartKey"><b class="a">A ${fmtV(p.y[0])}</b> &nbsp; <b class="b">B ${fmtV(p.y[1])}</b></span>`;
    };
    const point=e=>Math.round((e.clientX-box.getBoundingClientRect().left-padL)*(points.length-1)/(w-padL-padR));
    box.onpointermove=e=>show(point(e));
    box.onpointerleave=()=>show(points.length-1,false);
    box.onclick=e=>{show(point(e));openSerial(points[cur].serial).catch(fail)};
    box.onkeydown=e=>{
        if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();show(cur+(e.key==='ArrowRight'?1:-1))}
        if(e.key==='Enter')openSerial(points[cur].serial).catch(fail);
    };
    show(cur,false);
}
function ring(a){
    let segments='';
    for(let i=0;i<96;i++){
        const j=Math.floor(i/24),r=i%24,angle=(i*3.75+1.875)*Math.PI/180;
        const x=Math.sin(angle),y=-Math.cos(angle),high=r<a.families[j];
        const radius=r===0||r===23?94:99;
        segments+=`<line x1="${108+78*x}" x2="${108+radius*x}" y1="${108+78*y}" y2="${108+radius*y}" stroke="${high?COLORS[j]:'#252525'}" stroke-linecap="round" stroke-width="3.1"/>`;
    }
    return `<div class="ringWrap"><svg viewBox="0 0 216 216" role="img" aria-label="${a.unique} signatures, ${a.filled} niches occupées sur 96">${segments}<circle cx="108" cy="108" r="71" fill="none" stroke="#222222"/><text x="108" y="110" text-anchor="middle" class="center">${a.unique}</text><text x="108" y="129" text-anchor="middle" class="caption">SIGNATURES</text></svg><div class="ringGrid">${FAMILIES.map((name,j)=>`<span><svg width="8" height="8" aria-hidden="true"><circle cx="4" cy="4" r="3.5" fill="${COLORS[j]}"/></svg>${name}<b>${a.families[j]}</b></span>`).join('')}</div></div>`;
}
function profile(q){
    return `<div class="profile"><div class="skill skillH"><span>Épreuve</span><span>Apprentissage / Test</span><span>Test</span><span></span></div>`+NAMES.slice(0,7).map((name,i)=>{
        const test=q.ood[i],train=q.cell.train[i];
        return `<button class="skill" title="${TASKS[i]} Apprentissage ${pct(train)}. Ouvrir le spécialiste." data-focus="${i}"><span>${name}</span><svg viewBox="0 0 200 16" preserveAspectRatio="none" height="16" aria-hidden="true"><rect x="0" y="5" width="200" height="6" rx="3" fill="#222"/><rect x="0" y="5" width="${test/50}" height="6" rx="3" fill="${COLORS[state.arm]}"/><line x1="${Math.min(199,train/50)}" y1="1" x2="${Math.min(199,train/50)}" y2="15" stroke="#999" stroke-width="2"/></svg><span class="mono">${pct(test)}</span>${icon('next')}</button>`;
    }).join('')+'</div>';
}
function counters(){
    const s=state.info.status, total=s.arms.reduce((n,a)=>n+a.evals,0), births=s.arms.reduce((n,a)=>n+a.births,0);
    return metric('Générations',fmt(s.gen),`Cycle ${fmt(epochAt(s.gen))} · ${fmt(s.gen-epochAt(s.gen)*s.period)} / ${fmt(s.period)}`,'layers')+
        metric('Évaluations',fmt(total),`${fmt(births)} candidats soumis`,'target')+
        metric('Débit',`<span class="a">${state.info.online?fmt(state.info.rate):'—'}</span><small>éval./s</small>`,'Deux cœurs cumulés','pulse')+
        metric('Fonctionnement',duration(s.uptime_ms),`Démarrage actuel · ${duration(s.boot_ms)}`,'clock');
}
function chartHtml(){
    return `<section class="card chartCard">${heading("Évolution des scores","Généralistes · fins de cycle",select('window','Cycles affichés',[10,30,50,100].map(n=>[n,n+' cycles']),state.window))}
        <div class="spread">${legend()}${select('signal','Mesure affichée',[['ood','Test réservé'],['iid','Même régime'],['train','Entraînement'],['unique','Diversité']],state.signal)}</div>
        <div class="chart" id="plot" tabindex="0" aria-label="Parcourir les cycles avec les flèches et ouvrir avec Entrée"></div><div class="chartHint" id="chartHint"></div></section>`;
}
function renderPlot(){
    if(!$('plot'))return;
    if(state.page==='experiments'){
        plot(completedTransfers().slice(-80),'novel');
    }else{
        const data=state.series.filter(r=>r.phase===32768).slice(-state.window);
        plot(data,state.signal,state.signal!=='unique');
    }
}
function overview(){
    const a=state.latest.arms[state.arm],q=a.leaders[7],g=decode(q.cell.g);
    return `${title('Vue d’ensemble',`Relevé n° ${fmt(state.latest.serial)} · génération ${fmt(a.gen)}`,armSelector())}
      <div class="stack"><div id="metrics" class="metrics">${counters()}</div>
      <div class="grid">${chartHtml()}<section class="card ringPanel">${heading('Diversité',`${a.filled} niches occupées sur 96`,link('lineage','Lignées'))}${ring(a)}</section></div>
      <div class="grid"><section class="card">${heading('Profil du généraliste',`Trait du test et repère d’entraînement.`,`<span class="tag">${armName()}</span>`)}
         ${profile(q)}<p class="note">Chaque ligne ouvre le programme spécialiste de l’épreuve.</p></section>
         <section class="card champion">${heading('Programme généraliste',`${FAMILIES[g.family]} · ${trimId(q.cell.id)}`,`<span class="status ${state.arm?'b':'a'} mono">${pct(q.ood[7])}</span>`)}
         <div class="smallGraph">${graph(g,true)}</div>
         ${row('Portes actives',q.cell.used+' / '+g.n)}${row('Bits de mémoire',bitCount(q.cell.reg)+' / 4')}${row('Sans mémoire',pct(q.no_memory))}
         <div class="stackGap"></div>${btn('leader','Examiner le programme','circuit')}</section>
      </div></div>`;
}

const bitCount=n=>n.toString(2).split('1').length-1;
const OPS={136:'ET',238:'OU',102:'XOR',85:'NON',153:'XNOR',34:'ET ¬',119:'NAND',17:'NOR',216:'MUX',232:'MAJ',212:'MAJ ¬A',178:'MAJ ¬B',142:'MAJ ¬C'};
const nameGate=q=>OPS[q[0]]||`LUT ${q[0].toString(16).padStart(2,'0').toUpperCase()}`;
const inputs=q=>q.slice(1).filter((_,j)=>((q[0]^(q[0]>>(1<<j)))&[85,51,15][j])!==0);
const inputName=i=>i<5?`X${i}`:i<8?`T${i-5}`:i<10?`${i-8}`:i<14?`M${i-10}`:`P${i-14}`;
function decode(hex){
    const raw=hex.match(/../g).map(x=>parseInt(x,16));
    let g={family:raw[0],n:raw[1],out:raw[2],next:raw.slice(3,7),nodes:[]};
    for(let i=0;i<g.n;i++)g.nodes.push(raw.slice(7+4*i,11+4*i));
    const need=new Set(),depth=new Map();
    function visit(i){
        if(need.has(i))return depth.get(i)||0;
        need.add(i);
        const d=i<14?0:1+Math.max(0,...inputs(g.nodes[i-14]).map(visit));
        depth.set(i,d);
        return d;
    }
    visit(g.out);
    if(g.family)for(let pass=0;pass<4;pass++)for(let r=0;r<4;r++)if(need.has(10+r)) visit(g.next[r]);
    return {...g,need,depth};
}
function graph(g,mini=false){
    const layers=Array.from({length:Math.max(...g.depth.values())+2},()=>[]);
    for(let i of [...g.need].sort((a,b)=>a-b)) layers[g.depth.get(i)].push(i);
    const outs=new Map([[100,g.out]]);
    if(g.family)g.next.forEach((v,i)=>{if(g.need.has(10+i))outs.set(101+i,v)});
    for(let i of outs.keys()) last(layers).push(i);
    const height=mini?Math.max(110,Math.max(...layers.map(l=>l.length))*15):Math.max(216,Math.max(...layers.map(l=>l.length))*53+20);
    const width=mini?Math.max(200,layers.length*32):Math.max(400,(layers.length-1)*142+120);
    const offset=mini?18:56,step=(width-2*offset)/(layers.length-1);
    const pos=new Map();
    const deps=i=>i>=100?[outs.get(i)]:i<14?[]:inputs(g.nodes[i-14]);
    layers.forEach((l,k)=>{
        if(k>0&&k<layers.length-1){
            const mean=i=>avg(deps(i).map(j=>pos.get(j)?.y??height/2))||height/2;
            l.sort((a,b)=>mean(a)-mean(b));
        }
        l.forEach((i,j)=>pos.set(i,{x:offset+k*step,y:(height/l.length)*(j+.5)}));
    });
    let wires='',nodes='',selectedWires='';
    const chosen=state.gate==null?g.out:state.gate;
    for(let [i,p] of pos){
        for(let k of new Set(deps(i))){
            const a=pos.get(k);
            if(!a)continue;
            let x0=a.x+(mini?0:41),x1=p.x-(mini?0:41),dx=(x1-x0)*.48;
            let sel=!mini&&(chosen===i||chosen===k);
            const d=`M${x0} ${a.y} C${x0+dx} ${a.y} ${x1-dx} ${p.y} ${x1} ${p.y}`;
            let path=`<path d="${d}" class="wire ${sel?'selectedWire':''}"/>`;
            if(sel)selectedWires+=path;else wires+=path;
        }
        const col=i>=100?DIAGRAM[0]:i<10?DIAGRAM[1]:i<14?DIAGRAM[2]:DIAGRAM[g.family];
        if(mini){
            nodes+=`<circle cx="${p.x}" cy="${p.y}" r="${i>=100?5:3.7}" fill="${col}" stroke="#000000" stroke-width="1"/>`;
            continue;
        }
        const text=i===100?'Sortie':i>=101?`M${i-101}′`:i<14?inputName(i):nameGate(g.nodes[i-14]);
        nodes+=`<g transform="translate(${p.x},${p.y})" class="node" role="button" aria-label="Examiner ${text}" tabindex="0" data-gate="${i}">
        <rect x="-41" y="-17" width="82" height="34" rx="8" fill="${chosen===i?'#202020':'#000000'}" stroke="${chosen===i?'#b9f486':col}" stroke-opacity="${chosen===i?1:.52}" stroke-width="${chosen===i?2:1}"/>
        <text x="0" y="4" text-anchor="middle" fill="${col}">${text}</text>${i>=14&&i<100?`<text x="-38" y="-21">${inputName(i)}</text>`:''}</g>`;
    }
    return `<svg class="graph" width="${width}" height="${height}" viewBox="0 -6 ${width} ${height+12}" aria-label="Graphe des dépendances actives">${wires+selectedWires+nodes}</svg>`;
}
function gateInfo(g){
    let id=state.gate??g.out;
    if(id===100||id>100){
        let t=id===100?g.out:g.next[id-101];
        return `<h3>${id===100?'Sortie binaire':`Valeur suivante du registre M${id-101}`}</h3><p>Le signal ${inputName(t)} ${id===100?'constitue la réponse du programme.':'est copié en fin de pas. Les registres sont mis à jour simultanément.'}</p>`;
    }
    if(id<14){
        const txt=id<5?'Observation fournie par l’épreuve. Sa signification dépend de la tâche.':id<8?'Bit du numéro de tâche. T0 est le bit de poids faible.':id<10?'Valeur constante.':g.family?`Bit d’état remis à zéro au début de l’épisode. Sa prochaine valeur vient de ${inputName(g.next[id-10])}.`:'Registre inactif, toujours à zéro pour les programmes combinatoires.';
        return `<h3>Entrée ${inputName(id)}</h3><p>${txt}</p>`;
    }
    const q=g.nodes[id-14];
    let truth='';
    for(let j=0;j<8;j++){
        const a=j&1,b=(j>>1)&1,c=(j>>2)&1,y=(q[0]>>j)&1;
        truth+=`<span class="${y?'good':''}">${a}${b}${c} → ${y}</span>`;
    }
    return `<h3>${inputName(id)} · ${nameGate(q)}</h3>
        <p>Entrées A, B, C dans l’ordre ${q.slice(1).map(inputName).join(', ')}. Les fils sans effet sont masqués. Chaque triplet donne une sortie binaire.</p>
        <div class="truth">${truth}</div>`;
}
function headerSelection(name){
    const g=generation(),marker=state.pinned?'Record archivé':state.picked?(state.picked.serial?'Relevé archivé':'Lecture ponctuelle'):'Relevé n° '+fmt(active().serial);
    return title(name,`${marker} · cycle ${fmt(epochAt(g))} · génération ${fmt(g)}`,armSelector()+taskSelector())+
        `<div class="filter moreSelection">${state.picked||state.pinned||state.inspection?btn('latest','Dernier relevé','back'):''}${btn('live','Lire le Pico','refresh','textBtn')}</div>`;
}

function localStep(g,task,inputs,old){
    const v=[...inputs,task&1,(task>>1)&1,(task>>2)&1,0,1,...(g.family?old:[0,0,0,0])];
    for(const [op,a,b,c] of g.nodes)v.push(op>>(v[a]+2*v[b]+4*v[c])&1);
    return {answer:v[g.out],next:g.family?g.next.map(i=>v[i]):[0,0,0,0]};
}
function labBench(g){
    let task=state.focus===7?0:state.focus, input=[0,0,0,0,0], memory=[0,0,0,0],steps=[],count=0;
    const bench=$('bench');
    bench.innerHTML=`<summary>Essayer ce programme dans le navigateur</summary>
      <p class="note">Ce banc local utilise le génome affiché. Modifiez les cinq entrées, puis appliquez un pas pour voir la réponse et la mémoire suivante. Aucun signal n’est envoyé au Pico.</p>
      <div class="filter">${select('localTask','Contexte de tâche',NAMES.slice(0,7).map((n,i)=>[i,n]),task)}<span class="mini" id="taskCode"></span></div>
      <div id="benchButtons" class="benchButtons">${input.map((v,i)=>`<button class="bit" aria-pressed="false" data-bit="${i}">X${i} ${v}</button>`).join('')}</div>
      <div id="benchResult" class="benchResult" aria-live="polite"></div>
      <div class="actions"><button id="step" class="primary">Appliquer un pas ${icon('arrow')}</button>
      <button class="button" id="clear">Réinitialiser la trace</button></div><div class="tableArea" id="localLog"></div>`;
    function show(){
        const r=localStep(g,task,input,memory);
        $('taskCode').textContent='T0 T1 T2 · '+[task&1,(task>>1)&1,(task>>2)&1].join(' ');
        $('benchResult').innerHTML=`<span>Réponse <b>${r.answer}</b></span><span>M0…M3 ${memory.join('')} → <b>${r.next.join('')}</b></span><span>Pas ${count+1}</span>`;
        $('localLog').innerHTML=steps.length?`<table><thead><tr><th>Pas</th><th>X0…X4</th><th>Avant</th><th>Réponse</th><th>Après</th></tr></thead><tbody>${steps.map(s=>`<tr><td>${s.n}</td><td>${s.x}</td><td>${s.from}</td><td class="a">${s.out}</td><td>${s.to}</td></tr>`).join('')}</tbody></table>`:'';
    }
    function reset(){
        memory=[0,0,0,0];steps=[];count=0;
        show();
    }
    $('benchButtons').onclick=e=>{
        const el=e.target.closest('[data-bit]');
        if(!el)return;
        const i=+el.dataset.bit;input[i]^=1;
        el.textContent=`X${i} ${input[i]}`;
        el.setAttribute('aria-pressed',String(input[i]===1));show();
    };
    $('clear').onclick=reset;
    $('localTask').onchange=e=>{task=+e.target.value;reset()};
    $('step').onclick=()=>{
        const r=localStep(g,task,input,memory);
        steps.unshift({n:++count,x:input.join(''),from:memory.join(''),out:r.answer,to:r.next.join('')});
        steps.length=Math.min(32,steps.length);
        memory=r.next;show();
    };
    show();
}

function architectures(){
    const q=selected(),c=q.cell,g=decode(c.g),f=state.focus;
    const rows=NAMES.map((name,i)=>`<tr><td>${name}</td><td>${pct(c.train[i])}</td><td>${pct(q.iid[i])}</td><td class="${state.arm?'b':'a'}">${pct(q.ood[i])}</td><td>${delta(q.ood[i]-c.train[i])}</td></tr>`).join('');
    return headerSelection('Architectures')+`<div class="stack">
        <section class="card">
          <div class="cardHeader"><div><div class="archTitle"><h2>${trimId(c.id)} · ${FAMILIES[g.family]}</h2><span class="tag">${BIRTH[c.birth]}</span></div><p>${c.used} portes actives sur ${g.n} · ${bitCount(c.reg)} bits d’état · coût ${c.cost}</p></div>
          <div class="actions">${link('lineage','Lignée')}${btn('exportGenome','Exporter en JSON','download')}</div></div>
          <div class="legend"><span><i class="portIn"></i>Entrées</span><span><i class="portState"></i>État</span><span><i class="portOut"></i>Sorties</span><span>Sélectionnez une porte pour lire sa table</span></div>
          <div class="spread graphTools"><small id="graphGuide">Vue complète · de gauche à droite</small><button class="textBtn" data-action="zoom" id="zoom">Agrandir le graphe</button></div>
          <div id="graph" class="scroll fit"><div class="graphWide">${graph(g)}</div></div>
          <div id="gateInfo" class="nodeInfo">${gateInfo(g)}</div>
        </section>
        <details id="bench" class="card benchView"></details>
        <div class="grid">
         <section class="card">${heading('Évaluation du programme','Sept épreuves, même génome, sans nouvelle sélection')}
          <div class="tableArea"><table><thead><tr><th>Épreuve</th><th>Entraîn.</th><th>Même régime</th><th>Test</th><th>Écart</th></tr></thead><tbody>${rows}</tbody></table></div>
         </section>
         <section class="card">${heading(NAMES[f],armName())}
           <p class="note">${TASKS[f]}</p><div class="stackGap"></div>
           ${row('Test réservé',pct(q.ood[f]))}${row('Mémoire neutralisée',pct(q.no_memory))}${row('Effet observé',delta(q.ood[f]-q.no_memory))}
           <div class="codeBox"><code>${c.g}</code></div><p class="note">Génome hexadécimal compact. Le fichier JSON contient aussi les connexions décodées.</p>
         </section>
        </div></div>`;
}
function tree(c){
    const ids=[c.id,...c.trail.filter(Boolean)].reverse();
    const width=890,h=184,step=(width-142)/Math.max(1,ids.length-1),y=66;
    let edges='',nodes='';
    for(let i=0;i<ids.length;i++){
        let x=ids.length===1?width/2:71+i*step;
        if(i)edges+=`<path d="M${x-step+59} ${y}H${x-59}" stroke="#68826a" stroke-width="2"/><path d="M${x-66} ${y-4}l6 4-6 4" stroke="${COLORS[state.arm]}" fill="none"/>`;
        const chosen=i===ids.length-1;
        nodes+=`<rect x="${x-59}" y="${y-22}" width="118" height="44" rx="10" stroke="${chosen?COLORS[state.arm]:'#444444'}" fill="${chosen?'#141414':'#000000'}"/><text x="${x}" y="${y+4}" text-anchor="middle">${trimId(ids[i])}</text>
        <text x="${x}" y="${y-34}" text-anchor="middle">${chosen?'Individu':ids[i]===c.root?'Racine':'Parent −'+(ids.length-1-i)}</text>`;
    }
    if(c.donor){
        edges+=`<path d="M${width-150} 140 Q${width-71} 140 ${width-71} 88" stroke="#ffbf7c" fill="none" stroke-width="1.8"/>`;
        nodes+=`<rect x="${width-375}" y="119" width="225" height="42" rx="9" stroke="#ffbf7c" fill="#181818"/><text x="${width-262}" y="144" text-anchor="middle">Donneur ${trimId(c.donor)}</text>`;
    }
    if(!ids.includes(c.root))nodes+=`<text x="14" y="144">Racine ${trimId(c.root)} · intermédiaires non conservés</text>`;
    return `<svg class="tree" viewBox="0 0 ${width} ${h}" role="img" aria-label="Ascendance vérifiée">${edges+nodes}</svg>`;
}
function lineage(){
    const q=selected(),c=q.cell,a=branch();
    const related=state.latest.arms[state.arm].leaders.map((v,j)=>({...v.cell,j})).filter(v=>v.root===c.root);
    return headerSelection('Lignées')+`<div class="stack">
    <section class="card">${heading('Ascendance du programme',`${NAMES[state.focus]} · ${armName()}`,link('architectures','Voir le graphe'))}
      <div class="scroll">${tree(c)}</div><p class="note">Les cinq parents directs les plus récents sont conservés avec chaque programme. Une greffe indique aussi le donneur immédiat. La racine ne remplace pas les parents manquants.</p>
    </section>
    <div class="pair"><section class="card">${heading('Héritage',`Individu ${trimId(c.id)}`)}
        ${row('Racine',trimId(c.root))}${row('Génération de naissance',fmt(Math.floor((c.id-1)/128)))}${row('Variation',BIRTH[c.birth])}${row('Porteur du fragment',c.donor?trimId(c.donor):'Aucun donneur immédiat')}
        ${row('Parents conservés',c.trail.filter(Boolean).length+' / 5')}${row('Coût',`${c.used} portes + ${bitCount(c.reg)} bits`)}
       </section>
       <section class="card">${heading('Même racine','Parmi les huit programmes du dernier relevé')}
        ${related.map(v=>`<div class="statRow"><span>${NAMES[v.j]}</span><button class="textBtn" data-focus="${v.j}">${trimId(v.id)}${icon('next')}</button></div>`).join('')||'<p class="note">Cette racine n’est plus représentée parmi les derniers programmes de tête.</p>'}
        <div class="stackGap"></div><p class="note">Les identifiants désignent des naissances. Un programme peut occuper plusieurs niches. Le partage d’une racine ne prouve pas l’équivalence de deux programmes.</p>
       </section></div>
    ${!state.pinned?`<section class="card">${heading('Sélection et renouvellement','Indicateurs cumulés de la branche au relevé sélectionné')}
       <div class="pair"><div>${row('Admissions',fmt(a.promotions))}${row('Greffes admises',fmt(a.grafts))}</div><div>${row('Relances locales',fmt(a.restarts))}${row('Niches héritées cumulées',fmt(a.inherited))}</div></div>
       ${row('Générations depuis le record du généraliste dans ce cycle',fmt(a.stale))}
    </section>`:''}</div>`;
}

function library(a){
    const e=a.evidence;
    if(!cumulative()||!e)return '';
    const n=e.source.filter(Boolean).length;
    return `<div class="pair"><section class="card">${heading('Bibliothèque du Pico','Branche A · depuis le démarrage de l’expérience')}
        ${row('Consolidations temporelles',fmt(e.writes))}${row('Contrôles sur séquences fixes',fmt(e.checks))}
        ${row('Parents tirés de la réserve',fmt(e.visits))}${row('Classes spectrales',fmt(e.classes)+' / 48')}
        ${row('Défis guidés par la bibliothèque',fmt(e.guided))}</section>
        <section class="card">${heading('Assemblage des compétences','Un programme de 28 portes au maximum')}
        ${row('Assemblages évalués',fmt(e.links))}${row('Modules intégrés au total',fmt(e.imports))}
        ${row('Sources directes du généraliste',n?fmt(n):'Aucun assemblage direct')}
        <p class="note">${n?e.source.map((id,i)=>id?NAMES[i]+' n° '+fmt(id):'').filter(Boolean).join(' · '):'Un descendant peut conserver des fragments de ses ancêtres.'}</p>
        </section></div>`;
}
function experiments(){
    const a=state.latest.arms[0],b=state.latest.arms[1];
    const transfer=completedTransfers();
    const diff=transfer.map(t=>t.a_novel-t.b_novel);
    const gains=diff.filter(x=>x>0).length,losses=diff.filter(x=>x<0).length;
    const rows=NAMES.map((name,i)=>{
        const x=a.leaders[i],y=b.leaders[i];
        return `<tr><td>${name}</td><td class="a">${pct(x.ood[i])}</td><td class="b">${pct(y.ood[i])}</td><td>${delta(x.ood[i]-y.ood[i])}</td><td>${delta(x.ood[i]-x.no_memory)}</td><td>${delta(y.ood[i]-y.no_memory)}</td><td><button class="textBtn" data-focus="${i}">Examiner ${icon('next')}</button></td></tr>`;
    }).join('');
    return title('Expériences','Transfert au début de chaque nouveau problème',btn('exportSeries','Exporter en CSV','download'))+
      `<div class="stack"><div class="grid">
      <section class="card chartCard">${heading('Apprentissage du défi variable','Spécialistes · 128 générations après le changement')}
       ${legend()}<div class="chart" id="plot" tabindex="0" aria-label="Scores de transfert par cycle"></div><div class="chartHint" id="chartHint"></div></section>
      <section class="card">${heading('Différence appariée',cumulative()?'V2 moins V1':'Héritage moins témoin')}
       <div class="big ${avg(diff)>0?'a':''}">${delta(avg(diff))}</div><p class="note">Moyenne des ${diff.length} derniers cycles terminés retenus.</p>
       <div class="stackGap"></div>${row('Avantage A',fmt(gains))}${row('Égalité',fmt(diff.length-gains-losses))}${row('Avantage B',fmt(losses))}
       <p class="note">Fenêtre descriptive de 512 relevés au plus, entre les cycles 2 et 1 023. Une table peut réapparaître. Le rapport traite à part les premières rencontres.</p>
      </section></div>
      ${library(a)}
      <section class="card">${heading('Effet de la mémoire',`Dernier relevé · génération ${fmt(a.gen)} · une sélection par ligne`,btn('exportRecord','Relevé JSON','download','textBtn'))}
       <div class="tableArea"><table><thead><tr><th>Programme</th><th>Test A</th><th>Test B</th><th>A − B</th><th>Mémoire A</th><th>Mémoire B</th><th></th></tr></thead><tbody>${rows}</tbody></table></div>
       <p class="note">Chaque spécialiste est évalué sur son épreuve. La dernière ligne est la moyenne des sept scores d’un programme unique. Les colonnes mémoire comparent le programme à lui-même, registres bloqués à zéro. Un écart négatif est possible.</p>
      </section>
      <div class="pair"><section class="card">${heading('Budget de recherche','A et B reçoivent autant de nouvelles propositions.')}
       ${[a,b].map((arm,k)=>row((k?'B':'A')+' · évaluations, réexamens inclus',fmt(arm.evals))).join('')}
       ${row('Fondateurs par branche et par cycle','32')}${row('Nouveaux candidats par génération','8 par branche')}${row('Durée d’un cycle','32 768 générations')}</section>
       <section class="card">${heading('Interprétation')}${`<p class="note">Le test comporte huit configurations masquées du défi, soit des pas de 12,5 points. Les écarts d’un seul cycle sont peu précis. Les épreuves temporelles portent sur des séquences plus longues, avec des changements de contexte. Les scores ne mesurent pas une capacité générale hors de ces tâches.</p>`}<div class="stackGap"></div>${link('protocol','Consulter le protocole')}</section>
      </div></div>`;
}
function archive(){
    const tabs=[['milestones','Relevés'],['discoveries','Découvertes'],['best','Records'],['backups','Sauvegardes']];
    const modes=`<div class="segment">${tabs.map(([k,n])=>`<button data-mode="${k}" aria-pressed="${k===state.mode}">${n}</button>`).join('')}</div>`;
    let body='',exportButton='';
    if(state.mode==='milestones'){
        const data=(state.history||state.series).slice(-100).reverse();
        const raw=state.info.archive.first_raw||0;
        const buttons=select('phase','Étape du cycle',[['all','Toutes les étapes'],[1,'Début'],[128,'Génération 128'],[1024,'Génération 1 024'],[8192,'Génération 8 192'],[32768,'Fin du cycle']],state.phase);
        body=`${heading('Historique des expériences','Heure de collecte à Paris · scores de test des généralistes',buttons)}
        <div class="tableArea"><table><thead><tr><th>Relevé</th><th>Date</th><th>Cycle</th><th>Génération</th><th>Test A</th><th>Test B</th><th>Écart</th><th>Individus</th></tr></thead><tbody>
        ${data.map(r=>`<tr><td>${fmt(r.serial)}</td><td>${date(r.utc)}</td><td>${fmt(r.epoch)}</td><td>${fmt(r.gen)}</td><td class="a">${pct(r.a_ood)}</td><td class="b">${pct(r.b_ood)}</td><td>${delta(r.a_ood-r.b_ood)}</td><td>${(r.serial>=raw||(r.phase===32768&&state.info.archive.first_final&&r.serial>=state.info.archive.first_final))?`<button data-serial="${r.serial}" class="textBtn">Ouvrir ${icon('next')}</button>`:'Résumé'}</td></tr>`).join('')}
        </tbody></table>${data.length?'':'<p class="waiting">Aucun relevé dans cette fenêtre.</p>'}</div>
        <div class="spread more">${state.since?btn('recent','Plus récents','back','textBtn'):'<span></span>'}${data.length>=100&&last(data).serial>state.info.archive.first_summary?btn('older','Plus anciens','arrow','textBtn'):''}</div>`;
        exportButton=btn('exportHistory','Tableau CSV','download');
    }else if(state.mode==='discoveries'){
        body=discoveriesPanel();
    }else if(state.mode==='best'){
        const entries=state.extra.archive||[];
        body=heading('Programmes retenus','Record de sélection par famille et par spécialité. Les tests réservés ne servent pas au classement.',armSelector())+
        `<div class="tableArea"><table><thead><tr><th>Programme</th><th>Objectif</th><th>Famille</th><th>Génération</th><th>Entraîn.</th><th>Test</th><th>Coût</th><th></th></tr></thead><tbody>${entries.map((v,i)=>v.side===state.arm?`<tr><td>${trimId(v.leader.cell.id)}</td><td>${NAMES[v.focus]}</td><td>${FAMILIES[v.family]}</td><td>${fmt(v.gen)}</td><td>${pct(v.leader.cell.train[v.focus])}</td><td>${pct(v.leader.ood[v.focus])}</td><td>${v.cost}</td><td><button class="textBtn" data-best="${i}">Examiner ${icon('next')}</button></td></tr>`:'').join('')}</tbody></table></div>
        <p class="note">Ces programmes sont des pistes à reproduire. Le défi variable change de fonction à chaque cycle, les scores de différents cycles ne sont donc pas directement interchangeables.</p>`;
        exportButton=btn('exportArchive','Programmes JSON','download');
    }else{
        const backups=state.extra.backups||[];
        body=heading('Images de reprise','Copies intégrales du moteur et de ses archives vérifiées par CRC-32 et SHA-256')+
        `<div class="tableArea"><table><thead><tr><th>Numéro</th><th>Copie sur le Pi</th><th>Génération</th><th>Taille</th><th>SHA-256</th><th></th></tr></thead><tbody>${backups.map((m,i)=>`<tr><td>${fmt(m.seq)}</td><td>${date(m.utc,true)}</td><td>${fmt(m.gen)}</td><td>${dataSize(m.bytes)}</td><td title="${esc(m.sha256)}">${esc(m.sha256.slice(0,14))}…</td><td><button class="textBtn" data-backup="${i}">${icon('download')}Télécharger</button></td></tr>`).join('')}</tbody></table></div>
        <p class="note">Sauvegarde automatique toutes les 30 minutes pendant l’évolution, ainsi qu’à chaque changement de pause. La restauration reste une opération locale d’administration.</p>`;
    }
    return title('Archives','Résultats enregistrés sur le Raspberry Pi',exportButton)+`<div class="stack"><div class="filter">${modes}${btn('update','Actualiser','refresh','textBtn')}</div><section class="card">${body}</section></div>`;
}

const SIGNALS={complete:'Terminé',playing:'En cours',stopped:'Interrompu',muted:'Muet',pending:'En attente',uncertain:'Non confirmé',rejected:'Refusé'};
const REVIEW={threshold:'Seuil non atteint',plateau:'Gain insuffisant',reference:'Référence',duplicate:'Déjà retenu',gain:'Progression',simpler:'Simplification'};
function soundPanel(){
    const settings=state.info.sound||{},audio=state.info.status.audio||{};
    const ready=settings.commissioned&&!audio.errors, enabled=!!settings.enabled, busy=audio.busy;
    const modes=[[40,'Discret'],[60,'Normal'],[80,'Fort']];
    const cfg=(mode,button,active,disabled=false)=>`<button data-sound="${mode}" aria-pressed="${active}" ${disabled?'disabled':''}>${button}</button>`;
    return `<section id="soundPanel" class="card soundPanel">
      ${heading('Signal des découvertes',ready?'GP18 · 2 700 Hz · 11 bips sur 10 secondes':'Circuit non validé ou erreur de lecture',`<div class="segment">${cfg('off','Muet',!enabled)}${cfg('on','Activé',enabled,!ready)}</div>`)}
      <div class="spread filter"><div class="segment">${modes.map(([ms,name],i)=>cfg(['quiet','standard','strong'][i],name,ms===settings.ms)).join('')}</div>
      <span class="mini">${settings.ms||80} ms par bip · commande à ${settings.ms===80?50:25} %</span>
      <button class="textBtn" data-sound="stop">Arrêter la séquence</button></div>
      <p class="note">${busy?`Signal en cours, ${audio.tones} sur 11. `:''}Un signal accompagne une nouvelle découverte après vérification de sa copie sur le Pi. Les sauvegardes et les simples mutations restent silencieuses.</p>
    </section>`;
}
function discoveriesPanel(){
    const items=state.extra.discoveries||[],reviews=state.extra.reviews||[];
    return `${heading('Découvertes confirmées','Généralistes évalués sur six épreuves fixes, après la fin du cycle')}
     ${items.length?`<div class="tableArea"><table><thead><tr><th>Programme</th><th>Cycle</th><th>Branche</th><th>Critère</th><th>Test de contrôle</th><th>Signal</th><th></th><th></th></tr></thead><tbody>${items.map((d,i)=>`<tr><td>${trimId(d.leader.cell.id)}</td><td>${fmt(d.epoch)}</td><td>${d.side?'B':'A'}</td><td>${REVIEW[d.reason]}</td><td>${pct(d.score,2)}</td><td>${SIGNALS[d.signal]||'—'}</td><td><button class="textBtn" data-discovery="${i}">Examiner</button></td><td><button class="textBtn" data-export-discovery="${i}">${icon('download')} JSON</button></td></tr>`).join('')}</tbody></table></div>`:'<p class="note">Aucune découverte confirmée pour le moment.</p>'}
     <p class="note more">Après la première référence, il faut un gain d’au moins un point ou une réduction du coût d’au moins trois unités à score égal ou supérieur. Une structure ou une signature déjà retenue ne déclenche pas de second signal.</p>
     <div class="stackGap"></div>
     ${heading('Contrôles de fin de cycle','Dernières vérifications, y compris les résultats non retenus')}
     <div class="tableArea"><table><thead><tr><th>Relevé</th><th>Collecte</th><th>Branche</th><th>Moyenne</th><th>Coût</th><th>Décision</th></tr></thead><tbody>${reviews.map(v=>`<tr><td>${fmt(v.serial)}</td><td>${date(v.utc)}</td><td>${v.side?'B':'A'}</td><td>${pct(v.score,2)}</td><td>${fmt(v.cost)}</td><td>${REVIEW[v.outcome]||'—'}</td></tr>`).join('')}</tbody></table></div>`;
}
async function setAudio(choice){
    if(state.busy)return;
    state.busy=true;
    try{
        const result=await api('sound-'+choice,'POST');
        if(!result.ok)throw Error('Réglage refusé.');
        state.info.sound=result;
        await refresh(true);
        toast(({off:'Son désactivé.',on:'Son des découvertes activé.',stop:'Arrêt demandé.'})[choice]||'Intensité enregistrée.');
    }finally{state.busy=false;drawStatus()}
}

function system(){
    const info=state.info,s=info.status,h=info.host,cpu=s.busy_us.map(x=>s.wall_us?fr(100*x/s.wall_us,1)+' %':'—');
    const events=state.extra.events||[],samples=state.extra.health||[];
    const types={start_v2:'Démarrage V2',audit_v2:'Recalcul des tests sur huit lots',export_error:'Erreur de copie du programme',start:'Démarrage du service',connected:'Pico connecté',offline:'Collecteur en attente',backup:'Copie vérifiée',pause:'Pause',resume:'Reprise',save:'Sauvegarde manuelle',gap:'Relevés manquants',archive_error:'Erreur de copie',rewind:'Retour au point de reprise',reboot:'Redémarrage du Pico',upgrade:'Mise à jour du service',trim:'Rotation des données',sound_setting:'Réglage sonore',discovery:'Découverte archivée',review_error:'Vérification en échec',sound_complete:'Signal terminé',sound_playing:'Signal lancé',sound_stopped:'Signal arrêté',sound_uncertain:'Signal non confirmé',sound_rejected:'Signal refusé'};
    return title('Système','Ressources mesurées et continuité de l’expérience',btn('update','Actualiser','refresh'))+
        `<div class="stack">
        ${soundPanel()}<div class="pair">
         <section class="card">${heading('Pico 2 W',`RP2350 · deux cœurs à ${fmt(s.sys_hz/1e6)} MHz`, `<span class="tag">v${esc(s.firmware||'1.0.0')}</span>`)}
          ${row('Générateur',s.depth_budget?`Étendu · ${s.depth_budget} opérations`:'Référence')}
          ${row('LED intégrée',s.led?'<span class="good">Allumée en continu</span>':'À vérifier')}
          ${row('Lectures de la LED / erreurs',fmt(s.led_checks)+' / '+fmt(s.led_errors))}
          ${row('Temps en évolution A / B',cpu.join(' / '))}
          ${row('RAM statique',`${dataSize(s.ram_static)} / 520 Kio`)}${progress(100*s.ram_static/532480)}
          ${row('Piles utilisées au maximum',s.stack_used.map(dataSize).join(' / '))}
          ${row('Firmware',`${dataSize(s.program_bytes)} / 4 Mio`)}${progress(100*s.program_bytes/4194304)}
          ${row('Emplacements valides',`${s.valid_slots} / ${cumulative()?4:24}`)}
          ${row('Dernière sauvegarde',`n° ${s.seq} · ${duration(s.age_ms)}`)}
          ${row('Démarrages enregistrés',fmt(s.boots))}
          ${row('Défauts / erreurs flash',`${s.faults} / ${s.save_errors}`)}
          ${row('Contrôle sur 128 générations',s.bench_crc.map(x=>x.toString(16)).join(' / '))}
          <p class="note">Le temps en évolution mesure la fraction de l’intervalle passée dans la boucle de recherche de chaque cœur, hors attente et audits.</p>
         </section>
         <section class="card">${heading('Raspberry Pi 3 A+','Observatoire privé · USB et SSH',`<span class="tag">${fr(h.temp,1)} °C</span>`)}
          ${row('CPU du service',fr(h.cpu,2)+' % d’un cœur')}${row('Plafond CPU','7 % d’un cœur')}
          ${row('Mémoire résidente',dataSize(h.rss*1024))}${row('Pic de mémoire résidente',dataSize(h.peak*1024))}
          ${row('RAM disponible du Pi',fr(h.available/1024,1)+' Mio')}${row('Charge sur une minute',fr(h.load,2))}
          ${row('Données de l’observatoire',dataSize(h.bytes))}${progress(100*h.bytes/3000000000,'b')}
          ${row('Budget total du projet','3 Go')}${row('Espace libre du Pi',fr(h.free/1e9,1)+' Go')}
          ${row('Sauvegardes sur le Pi',fmt(info.archive.snapshots))}${row('Trous détectés depuis le lancement',fmt(info.gaps))}
          ${row('Erreurs depuis le lancement',fmt(info.errors))}
          <p class="note">La taille des données inclut la base, son journal et les sauvegardes. Le code et l’installation initiale sont comptés séparément dans le rapport.</p>
         </section>
        </div>
        <section class="card">${heading('Journal du service','Heure de Paris · les incidents passés restent visibles',`<span class="tag">${esc(info.release)}</span>`)}
        <div class="tableArea"><table><thead><tr><th>Collecte</th><th>Événement</th><th>Détail</th></tr></thead><tbody>${events.map(e=>`<tr><td>${date(e.utc)}</td><td>${esc(types[e.kind]||e.kind)}</td><td>${esc(e.note||'—')}</td></tr>`).join('')}</tbody></table></div></section>
        <section class="card">${heading('Mesures périodiques','Toutes les cinq minutes, jusqu’à 24 heures affichées',btn('exportHealth','CSV','download','textBtn'))}
        <div class="tableArea"><table><thead><tr><th>Collecte</th><th>Débit</th><th>CPU service</th><th>RAM service</th><th>Température</th><th>Génération</th></tr></thead><tbody>${samples.slice().reverse().map(v=>`<tr><td>${date(v.utc)}</td><td>${fmt(v.rate)}</td><td>${fr(v.cpu,2)} %</td><td>${dataSize(v.rss*1024)}</td><td>${fr(v.temp,1)} °C</td><td>${fmt(v.gen)}</td></tr>`).join('')}</tbody></table></div></section></div>`;
}

function protocol(){
    return title('Protocole','Expérience embarquée · version '+(cumulative()?'2':'1'))+`<section class="card prose">
      <h2>La question étudiée</h2>
      <p>Un programme évolue-t-il plus vite sur une fonction nouvelle s’il hérite de structures sélectionnées sur des problèmes antérieurs ? Le système confronte deux recherches sur le même Pico, sans faire intervenir le Raspberry Pi dans la sélection.</p>
      <h3>Deux branches appariées</h3>
      ${cumulative()?`<p><b class="a">A · V2 cumulative</b> protège ses spécialistes et réunit leurs graphes dans un seul circuit. <b class="b">B · V1 héritage</b> applique la recherche héritante de la version 1.4.0. Les deux branches conservent leurs niches. Elles reçoivent les mêmes fondateurs et huit propositions par génération.</p>
      <p>Pour les tables statiques, A propose 70 complétions équilibrées à partir des 24 réponses visibles. Le classement tient compte des structures spectrales estimées dans les cycles précédents. Une évaluation spécialisée peut ne mesurer qu’une épreuve. Les décisions différées de A incluent des séquences d’entraînement à trois pas et des contrôles à six pas.</p>`:`<p><b class="a">A · Héritage</b> conserve ses niches à chaque nouveau cycle et les réévalue. <b class="b">B · Témoin</b> repart de la même population initiale aléatoire que celle ajoutée à A. Le cycle 0 est identique dans les deux branches. Elles soumettent ensuite huit programmes par génération. Les réexamens peuvent coûter davantage à A.</p>`}
      <h3>Sept épreuves</h3><ol>${NAMES.slice(0,7).map((name,i)=>`<li><b>${name}.</b> ${TASKS[i]}</li>`).join('')}</ol>
      <h2>Ce que mesurent les scores</h2>
      <p>Les candidats répondent par un bit. Les taux de bonnes réponses vont de 0 à 100 %. La référence de choix uniformément aléatoire est 50 % en espérance. Un généraliste est un seul programme évalué sur les sept épreuves, avec une moyenne à poids égaux. Chaque spécialiste est sélectionné pour sa propre tâche.</p>
      <h3>Entraînement et tests</h3>
      <p>La sélection voit 24 des 32 combinaisons pour les tâches statiques et des épisodes de 12 pas pour les tâches temporelles. Les épisodes sont renouvelés toutes les 1 024 générations. L’audit de même régime tire de nouveaux épisodes temporels et reprend les 24 entrées statiques déjà vues. Le test réservé utilise les huit autres combinaisons statiques et des séquences de 32 pas avec des conditions modifiées.</p>
      <h3>Évolution des problèmes</h3>
      <p>Les 1 024 premiers cycles reposent sur le même générateur de référence. Ensuite, trois cycles sur quatre proposent une composition réversible avec un budget de 8, 16, 24 ou 36 opérations selon l’avancement. Le quatrième conserve le générateur de référence. Les tests de transfert de la page Expériences portent sur le premier régime uniquement.</p>
      <h3>Héritage et généralisation</h3>
      <p>Les audits ont lieu aux générations 1, 128, 1 024, 8 192 et 32 768 de chaque cycle. La mesure principale compare le spécialiste du défi variable au pas 128 sur les tables encore inédites. Les scores de test n’influent pas sur la sélection. Huit configurations donnent une estimation grossière. Une hausse du compteur de générations ne démontre aucun gain de capacité.</p>
      <h2>Comment lire un programme</h2>
      <p>Une porte transforme jusqu’à trois bits. Le graphe d’un pas ne contient aucun cycle. Quatre registres possibles transportent de l’information vers le pas suivant. Les portes ET, OU, NON, XOR, de sélection et de majorité peuvent se combiner, ainsi que des tables de vérité libres dans les programmes hybrides. Le coût affiché additionne les portes actives et les registres utilisés.</p>
      <h3>Diversité</h3>
      <p>Les 96 niches croisent huit objectifs, quatre familles et trois classes de coût. Le graphique circulaire indique le nombre de niches occupées par famille. Son centre compte les signatures distinctes des réponses sur un lot d’entraînement. C’est une estimation de la diversité comportementale, sensible au lot et aux collisions de hachage.</p>
      <h3>Stagnation et innovations</h3>
      <p>Après 1 536 générations sans nouveau record d’un objectif, la recherche élargit ses mutations et remplace périodiquement une partie des autres programmes de cette lignée. La greffe réutilise un sous-graphe actif. Les records affichés proviennent des instantanés observés par spécialité et famille. Leur valeur hors apprentissage reste à vérifier.</p>
      <h3>Quand une découverte est-elle annoncée ?</h3>
      <p>En fin de cycle, les deux généralistes passent quatre séries de contrôle sur les six tâches fixes. Chacune comporte 256 épisodes temporels. Le candidat doit atteindre 75 % en moyenne, 72 % dans chaque série et 50 % par épreuve. La première référence reste silencieuse. Les améliorations retenues doivent ensuite gagner au moins un point ou économiser au moins trois unités de coût sans perdre de score. La structure active et la signature de réponse sont vérifiées pour limiter les doublons.</p>
      <p>Le Pi enregistre la découverte, ouvre une autre connexion à la base, relit la copie et contrôle son empreinte avant d’acquitter le relevé. Le signal est réglable dans Système. Il ne constitue pas une preuve de nouveauté scientifique au-delà du protocole.</p>
      <h2>Autonomie</h2>
      <p>Fermer cet onglet ne suspend rien. Le Pico calcule sans ordinateur et sans connexion au collecteur tant qu’il reste alimenté. Les douze derniers relevés et l’état évolutif sont sauvegardés en rotation en flash. Après une coupure, la reprise utilise le dernier état valide. Une déconnexion prolongée peut laisser un trou dans le journal du Pi.</p>
      <p>La LED reste allumée dès que le firmware initialise son contrôleur, même en pause. L’indicateur de progression se trouve dans l’observatoire. La sauvegarde et les changements de pause impliquent une écriture en flash, espacée d’au moins 30 secondes entre commandes manuelles.</p>
      </section>`;
}
function drawNav(){
    $('nav').innerHTML=SECTIONS.map(([key,label])=>`<button data-page="${key}">${label}</button>`).join('');
    $('protocol').textContent='Protocole';
    $('logout').innerHTML=icon('lock');$('logout').setAttribute('aria-label','Verrouiller');$('logout').title='Verrouiller';
    $('menu').innerHTML=icon('menu');
}
function drawStatus(){
    const a=state.info,s=a?.status;
    if(!a||!s)return;
    const valid=a.online&&a.now-a.last_seen<30;
    const mode=!valid?'Hors ligne':s.paused?'En pause':'En évolution';
    $('run').innerHTML=`<i class="dot ${valid?(s.paused?'amber':'good'):'red'}"></i>${mode}`;
    $('time').textContent=a.last_seen?`Reçu à ${hour(a.last_seen)}`:'En attente';
    $('time').title='Heure de Paris';
    $('save').disabled=$('toggle').disabled=!valid||state.busy||a.cooldown>0;
    $('save').innerHTML=icon('save')+`<span>${a.cooldown?`Attendre ${a.cooldown} s`:'Sauvegarder'}</span>`;
    $('toggle').innerHTML=icon(s.paused?'play':'pause')+`<span>${s.paused?'Reprendre':'Suspendre'}</span>`;
    $('toggle').title=a.cooldown?`Prochaine commande dans ${a.cooldown} s`:'';
    $('silence').hidden=!s.audio?.busy;
    $('sound').innerHTML=icon(a.sound?.enabled?'speaker':'mute');
    $('sound').title=a.sound?.enabled?'Son activé · Réglages':'Son désactivé · Réglages';
    $('footer').textContent=`${s.firmware?'Firmware '+s.firmware+' · ':''}Heure de Paris · ${a.online?'USB connecté':'dernières données reçues'}`;
    const msgs=[];
    if(!valid)msgs.push(a.reason==='maintenance'?'Maintenance USB.':a.reason==='load'?'Collecte allégée pour protéger les services du Pi.':'La liaison avec le Pico est interrompue. Les données affichées sont les dernières reçues.');
    if(a.archive_fault)msgs.push(a.archive_fault==='free_space'?'Archivage suspendu pour préserver l’espace libre du Pi.':'La dernière copie a échoué. Le collecteur va réessayer.');
    if(a.archive.bad_snapshots)msgs.push('Une copie sur le Pi est endommagée et a été écartée.');
    if(s.audio?.errors)msgs.push('Défaut de lecture sur GP18. Les alertes sonores ont été bloquées.');
    if(a.gaps)msgs.push(`${a.gaps} relevés manquants depuis le lancement du collecteur.`);
    $('notice').hidden=msgs.length===0;
    $('notice').textContent=msgs.join(' ');
    if($('metrics')&&s.arms)$('metrics').innerHTML=counters();
}
function render(){
    if(!state.info)return;
    document.querySelectorAll('aside [data-page]').forEach(el=>{
        if(el.dataset.page===state.page)el.setAttribute('aria-current','page');
        else el.removeAttribute('aria-current');
    });
    const pages={overview,experiments,architectures,lineage,archive,system,protocol};
    $('view').dataset.page=state.page;
    if(!state.latest&&!['system','archive','protocol'].includes(state.page)){
        $('view').innerHTML='<p class="waiting">En attente du premier relevé complet du Pico.</p>';
        return;
    }
    $('view').innerHTML=pages[state.page]();
    if($('bench'))labBench(decode(selected().cell.g));
    renderPlot();
}
async function loadExtras(){
    const {page,mode}=state;
    if(page==='experiments'){
        const latestEra=epochAt(state.info.status.gen)>=1024;
        state.extra.transfer=await api('series?phase=128&limit=512'+(latestEra?'&before=5122':''));
    }else if(page==='system'){
        state.extra.events=await api('events');
        state.extra.health=await api('health');
    }else if(page==='archive'){
        if(mode==='milestones'){
            const q=new URLSearchParams({limit:100});
            if(state.phase!=='all')q.set('phase',state.phase);
            if(state.since)q.set('before',state.since);
            state.history=await api('series?'+q);
        }else if(mode==='discoveries'){
            state.extra.discoveries=await api('discoveries');state.extra.reviews=await api('reviews');
        }else if(mode==='best')state.extra.archive=await api('archive');
        else state.extra.backups=await api('backups');
    }
}
async function navigate(page,{keep=false,scroll=true}={}){
    const stamp=++renderId;
    menu(false);$('toast').hidden=true;
    if(!keep){state.picked=null;state.pinned=null;state.gate=null;state.inspection=null}
    if(['architectures','lineage'].includes(page)&&!state.inspection)state.inspection=state.latest;
    if(page==='archive'&&state.page!=='archive'){state.since=null;state.phase='all'}
    state.page=page;
    document.title=SECTIONS.find(x=>x[0]===page)?.[1]||'Protocole';
    await loadExtras();
    if(stamp!==renderId||!token)return;
    render();
    if(scroll){window.scrollTo(0,0);$('main').focus({preventScroll:true})}
}
function menu(open){
    document.body.classList.toggle('open',open);
    $('shade').hidden=!open;
    $('menu').setAttribute('aria-expanded',String(open));
}
function fail(err){
    if(token)toast(err.message||'La lecture a échoué.',true);
}
async function openSerial(serial){
    state.picked=await api(`record?serial=${serial}`);
    state.pinned=null;state.gate=null;
    await navigate('architectures',{keep:true});
}
async function refresh(force=false){
    if(!token||polling)return;
    clearTimeout(pollTimer);
    polling=true;
    try{
        const info=await api('status');
        if(!token)return;
        sessionStorage.setItem(tokenKey,token);
        $('login').hidden=true;$('shell').hidden=false;
        const old=state.info?.cursor;
        state.info=info;
        drawStatus();
        if(info.cursor>0&&(!state.latest||state.latest.serial!==info.cursor||force)){
            const serial=info.cursor;
            state.latest=await api('record?serial='+serial);
            if(!state.series.length||Math.floor((old-1)/5)!==Math.floor((serial-1)/5)||force){
                state.series=await api('series?phase=32768&limit=100');
            }
            if(['overview','experiments','system'].includes(state.page)||force){
                await loadExtras();render();
            }
        }else if(state.page==='system'&&state.info.online&&!force&&document.querySelector('.tableArea')){
            const section=document.querySelector('#view .pair');
            if(section){const template=document.createElement('template');template.innerHTML=system();section.replaceWith(template.content.querySelector('.pair'));$('soundPanel')?.replaceWith(template.content.querySelector('#soundPanel'))}
        }else if(force||(old===undefined)||state.page==='system'&&state.info.online&&!document.querySelector('.tableArea')){
            await loadExtras();render();
        }
    }catch(err){
        if(!token)return;
        if(!state.info){$('login').hidden=false;$('authError').textContent='Connexion indisponible. Vérifiez le tunnel SSH.'}
        else {state.info.online=false;state.info.reason='network';drawStatus();$('notice').hidden=false;$('notice').textContent='Connexion à l’observatoire interrompue. Nouvelle tentative automatique.'}
    }finally{
        polling=false;
        if(token)pollTimer=setTimeout(()=>refresh(),document.hidden?30000:8000);
    }
}
function confirmControl(action){
    if(state.busy||state.info.cooldown)return;
    const words={pause:['Suspendre la recherche ?','Les deux branches s’arrêteront au même point. Leur état sera sauvegardé sur le Pico. La LED restera allumée.','Suspendre'],
        resume:['Reprendre la recherche ?','Les deux cœurs reprendront l’expérience au dernier point conservé.','Reprendre'],
        save:['Sauvegarder maintenant ?','Le Pico va écrire une image de reprise et le Pi en vérifiera la copie. Le calcul se poursuit après l’écriture.','Sauvegarder']}[action];
    $('modalBody').innerHTML=`<h2>${words[0]}</h2><p>${words[1]}</p><div class="actions">${btn('cancel','Annuler')}${btn('do-'+action,words[2],'','primary')}</div>`;
    $('modal').showModal();
}
async function control(action){
    $('modal').close();
    if(state.busy)return;
    state.busy=true;drawStatus();
    try{
        const r=await api(action,'POST');
        if(r.ok){
            await refresh(true);
            toast(action==='save'?'État enregistré sur le Pico.':action==='pause'?'Expérience suspendue.':'Évolution reprise.');
        }
    }finally{state.busy=false;drawStatus()}
}
function csv(rows,name){
    if(!rows?.length)return toast('Aucune ligne disponible.',true);
    const keys=Object.keys(rows[0]);
    const cell=v=>`"${String(v??'').replaceAll('"','""')}"`;
    const body=[keys.join(';'),...rows.map(row=>keys.map(k=>cell(row[k])).join(';'))].join('\r\n');
    download('darwin-'+name+'.csv','\ufeff'+body,'text/csv;charset=utf-8');
}
function genomeExport(){
    const q=selected(),c=q.cell,g=decode(c.g);
    const {need,depth,...decoded}=g;
    const item={format:'darwin.genome.v1',version:state.info.status.version,seed:state.info.status.seed,
        arm:state.arm,focus:state.focus,serial:state.pinned?.serial??active().serial,generation:generation(),
        epoch:epochAt(generation()),table:state.pinned?.table??branch().table,held:state.pinned?.held??branch().held,
        audit_seed:state.pinned?.audit_seed??branch().audit_seed,
        ...q,decoded,active:[...need],encoding:'op bit at index a+2*b+4*c, first node=14, m0=10, zero=8, one=9'};
    download('darwin-'+c.id+'.json',JSON.stringify(item,null,2));
}

async function click(target){
    const t=target.closest('button,[data-gate]');
    if(!t||t.disabled)return;
    const d=t.dataset;
    if(t.id==='menu')return menu(true);
    if(t.id==='closeMenu')return menu(false);
    if(t.id==='sound')return navigate('system');
    if(t.id==='logout'){menu(false);return lock()}
    if(t.id==='save')return confirmControl('save');
    if(t.id==='toggle')return confirmControl(state.info.status.paused?'resume':'pause');
    if(d.sound)return setAudio(d.sound);
    if(d.discovery!==undefined){
        const v=state.extra.discoveries[+d.discovery];
        state.pinned={...v,gen:v.generation};state.arm=v.side;state.focus=7;state.gate=null;state.picked=null;
        return navigate('architectures',{keep:true});
    }
    if(d.exportDiscovery!==undefined){
        const v=state.extra.discoveries[+d.exportDiscovery];
        return download('darwin-decouverte-'+v.serial+'.json',JSON.stringify(v,null,2));
    }
    if(d.page){
        const keep=['architectures','lineage'].includes(state.page)&&['architectures','lineage'].includes(d.page);
        if(d.page==='architectures'&&!keep)state.focus=7;
        return navigate(d.page,{keep});
    }
    if(d.arm!==undefined){
        state.arm=+d.arm;state.pinned=null;state.gate=null;
        render();return;
    }
    if(d.focus!==undefined){state.focus=+d.focus;return navigate('architectures')}
    if(d.mode){state.mode=d.mode;state.since=null;return navigate('archive',{scroll:false})}
    if(d.serial)return openSerial(+d.serial);
    if(d.best!==undefined){
        state.pinned=state.extra.archive[+d.best];state.focus=state.pinned.focus;
        state.picked=null;state.gate=null;return navigate('architectures',{keep:true});
    }
    if(d.backup!==undefined){
        const m=state.extra.backups[+d.backup];
        const raw=await api('snapshot?name='+encodeURIComponent(m.name),'GET',true);
        const hash=await crypto.subtle.digest('SHA-256',raw);
        if(Array.from(new Uint8Array(hash),x=>x.toString(16).padStart(2,'0')).join('')!==m.sha256)throw Error('Échec du contrôle SHA-256.');
        download('darwin-'+m.name,raw,'application/octet-stream');return;
    }
    if(d.gate!==undefined){
        state.gate=+d.gate;
        const g=decode(selected().cell.g);
        const x=$('graph').scrollLeft;
        $('graph').firstElementChild.innerHTML=graph(g);
        $('graph').scrollLeft=x;
        $('gateInfo').innerHTML=gateInfo(g);
        $('graph').querySelector(`[data-gate="${state.gate}"]`)?.focus({preventScroll:true});
        return;
    }
    const a=d.action;
    if(!a)return;
    if(a.startsWith('do-'))return control(a.slice(3));
    if(a==='cancel')return $('modal').close();
    if(a==='zoom'){
        const fit=$('graph').classList.toggle('fit');
        $('zoom').textContent=fit?'Agrandir le graphe':'Vue complète';
        $('graphGuide').textContent=fit?'Vue complète · de gauche à droite':'Détail · défilement horizontal';
        return;
    }
    if(a==='leader'){state.focus=7;return navigate('architectures')}
    if(a==='update')return refresh(true);
    if(a==='latest')return navigate(state.page,{scroll:false});
    if(a==='live'){
        state.picked=await api('live');state.pinned=null;state.gate=null;
        render();toast('Lecture effectuée. La vue reste figée pendant l’examen.');return;
    }
    if(a==='older'||a==='recent'){
        state.since=a==='older'?state.history[0].serial:null;
        return navigate('archive',{scroll:false});
    }
    if(a==='exportGenome')return genomeExport();
    if(a==='exportSeries')return csv(state.extra.transfer,'transfert-128');
    if(a==='exportHistory')return csv(state.history,'releves');
    if(a==='exportHealth')return csv(state.extra.health,'ressources');
    if(a==='exportRecord')return download('darwin-releve-'+state.latest.serial+'.json',JSON.stringify(state.latest,null,2));
    if(a==='exportArchive')return download('darwin-innovations.json',JSON.stringify(state.extra.archive,null,2));
}
document.addEventListener('click',e=>click(e.target).catch(fail));
document.addEventListener('keydown',e=>{
    if(e.key==='Escape')menu(false);
    if(['Enter',' '].includes(e.key)&&e.target.closest?.('[data-gate]')){
        e.preventDefault();click(e.target).catch(fail);
    }
});
document.addEventListener('change',e=>{
    const v=e.target.value;
    if(e.target.id==='window'){state.window=+v;renderPlot()}
    if(e.target.id==='signal'){state.signal=v;renderPlot()}
    if(e.target.id==='phase'){state.phase=v;state.since=null;navigate('archive',{scroll:false}).catch(fail)}
    if(e.target.id==='focus'){state.focus=+v;state.pinned=null;state.gate=null;render()}
});
$('shade').onclick=()=>menu(false);
$('auth').onsubmit=e=>{e.preventDefault();token=$('key').value.trim();$('key').value='';refresh(true)};
window.addEventListener('resize',()=>requestAnimationFrame(renderPlot));
document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh()});
drawNav();
if(token)refresh(true);else lock();
