'use strict';
const $=s=>document.querySelector(s), view=$('#view');
const pages=['Market Overview','Historical Crisis Comparison','CDS Monitor','Early Warning System','Quantitative Research','Technology Sector Analysis','Data Quality and Sources'];
const routes=['overview','history','cds','warning','quant','tech','sources'];
const paths=['M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z','M3 4v16h18M6 15l4-6 4 3 7-8M6 10l5 6 4-2 6 3','M12 3L4 6v6q0 6 8 10 8-4 8-10V6zM8 12l3 3 5-6','M2 13h5l3-9 4 16 3-7h5','M4 20v-6h3v6zM11 20V4h3v16zM18 20V9h3v11z','M5 5h14v14H5zM9 9h6v6H9zM9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3M19 9h3m-3 6h3','M4 6a8 3 0 1 0 16 0a8 3 0 1 0-16 0v12a8 3 0 0 0 16 0V6M4 12a8 3 0 0 0 16 0'];
const colors=['#33dac1','#ffb561','#90aaff','#f283a3','#a8d478'];
let D,active,custom=null;
const stock=[['ORCL',375],['META',111],['GOOGL',90],['AMZN',90],['MSFT',45]].map(([k,v])=>['2026-12-15','CDS_'+k+'_5Y',v]);
const source='<a href="https://www.thecapex.report/credit" target="_blank" rel="noopener">DTCC via The Capex Report ↗</a>';
const esc=v=>String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const fmt=v=>v==null?'—':typeof v==='number'?v.toLocaleString('en-US',{maximumFractionDigits:3}):esc(v).replace(/T00:00:00\.000$/,'');
const series=(t,k)=>t.data.map(r=>r[t.columns.indexOf(k)]);
const choose=(id,list)=>'<select id="'+id+'">'+list.map(k=>'<option>'+esc(k)+'</option>').join('')+'</select>';
const seg=(id,list,pick)=>'<div class="seg" id="'+id+'">'+list.map(k=>'<button class="'+(k===pick?'on':'')+'">'+k+'</button>').join('')+'</div>';
function connect(id,fn){const el=$('#'+id);el.onclick=e=>{if(e.target.tagName!=='BUTTON')return;el.querySelector('.on').classList.remove('on');e.target.classList.add('on');fn(e.target.textContent)}}
const panel=(id,title,wide=false)=>'<div class="panel"><h3>'+title+'</h3><div class="chart '+(wide?'wide':'')+'" id="'+id+'"></div></div>';
const cards=(labels,values)=>'<div class="cards">'+labels.map((k,i)=>'<div><small>'+esc(k)+'</small><b>'+esc(values[i])+'</b></div>').join('')+'</div>';
function table(t,title,delta=false){
 const csv=[t.columns,...t.data].map(r=>r.map(v=>'"'+String(v??'').replaceAll('"','""')+'"').join(',')).join('\n');
 const href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));downloads.push(href);
 return '<div class="titlebar"><h2>'+title+'</h2><a download="'+title+'.csv" href="'+href+'">Export CSV ↓</a></div><div class="scroll"><table><thead><tr>'+t.columns.map(k=>'<th>'+esc(k)+'</th>').join('')+'</tr></thead><tbody>'+t.data.map(r=>'<tr>'+r.map((v,i)=>'<td class="'+(delta&&i>=4?(v>0?'positive':v<0?'negative':''):'')+'">'+(typeof v==='string'&&v.startsWith('https://')?'<a target="_blank" rel="noopener" href="'+esc(v)+'">Source ↗</a>':fmt(v))+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
}
const downloads=[];
function plot(id,traces,y='',x='',extra={}){
 const axis={gridcolor:'#243347',zerolinecolor:'#4c627b',automargin:true,nticks:6};
 Plotly.react($(id),traces,{paper_bgcolor:'transparent',plot_bgcolor:'transparent',colorway:colors,font:{color:'#acc0d6',family:'-apple-system, BlinkMacSystemFont, sans-serif',size:12},margin:{t:12,l:48,b:43,r:18},xaxis:{...axis,title:{text:x}},yaxis:{...axis,title:{text:y}},hovermode:'x unified',hoverlabel:{bgcolor:'#172537',font:{color:'#f2f7ff'}},legend:{orientation:'h',y:-.22,x:0},...extra},{responsive:true,displaylogo:false,displayModeBar:'hover',modeBarButtonsToRemove:['select2d','lasso2d']});
}
function lines(id,t,x,keys,unit='',xlabel=''){
 plot(id,keys.map(k=>({name:k,x:series(t,x),y:series(t,k),type:'scatter',mode:t.data.length===1?'markers':'lines',line:{width:1.8}})),unit,xlabel);
}
function overview(){
 view.insertAdjacentHTML('beforeend',cards(['Monitor / 100','Fixed core','Baa–Aaa · bp','Nasdaq drawdown · %'],D.metrics.map(v=>v.toFixed(1)))+
 '<div class="row"><span class="badge">'+D.regime+'</span><small>Display from</small>'+seg('start',['1997','2005','2020','2024','2026'],'2024')+'</div><div class="pair">'+panel('bonds','Corporate spreads · bp')+panel('risk','Risk scores · / 100')+'</div><div class="row"><small>Weekly observations &nbsp; · &nbsp; ICE OAS</small>'+ice()+'</div>'+table(D.tape,'Market tape',true));
 function show(yr){const t=since(yr);lines('#bonds',t,'Date',['Baa-Aaa','Baa-10Y']);lines('#risk',t,'Date',['Monitor','Core'])}
 connect('start',show);show('2024');
}
function since(yr){return {...D.history,data:D.history.data.filter(r=>r.at(-1).slice(0,4)>=Number(yr))}}
function ice(){return D.catalog.data.filter(r=>['HY','IG','BB','BBB','CCC'].includes(r[0])).map(r=>'<a target="_blank" rel="noopener" href="'+r.at(-1)+'">'+r[0]+' ↗</a>').join(' ')}
function historyPage(){
 view.insertAdjacentHTML('beforeend','<div class="row">'+choose('measure',Object.keys(D.cycles))+seg('scale',['Basis points','Start = 100','Z252','Percentile'],'Basis points')+'</div>'+panel('overlay','1997–2002 &nbsp; / &nbsp; 2005–09 &nbsp; / &nbsp; 2024–present',true)+'<div class="caption" id="frequency"></div>'+table(D.periods,'Baa–Aaa & Nasdaq')+'<div class="row"><small>ICE OAS · since Dec 2023</small>'+ice()+'</div>');
 function show(){
 const k=$('#measure').value, mode=$('#scale .on').textContent;
 const field={'Basis points':'Spread','Start = 100':'Indexed'}[mode]||mode;
 const monthly=k==='EBP';
 $('#frequency').textContent=monthly?'Monthly · 252-month Z-score':'Every fifth observation · 252-observation Z-score';
 plot('#overlay',Object.entries(D.cycles[k]).map(([name,t])=>({name,x:t.data.map((_,i)=>i*(monthly?1:5)),y:series(t,field),customdata:series(t,'Date'),hovertemplate:'%{customdata} · %{y:.2f}<extra>'+name+'</extra>',mode:'lines'})),mode,monthly?'Months':'Observations');
 }
 $('#measure').onchange=show;connect('scale',show);show();
}
function parseCSV(text){
 const lines=text.trim().split(/\r?\n/).map(l=>l.split(',').map(v=>v.trim().replace(/^"|"$/g,'')));
 if(lines.shift().join(',')!=='date,instrument,bps'||!lines.length)throw Error('Expected date,instrument,bps');
 const seen=new Set();
 return lines.map(([date,k,v,...other])=>{
 const key=date+k;
 if(other.length||!/^\d{4}-\d\d-\d\d$/.test(date)||!Number.isFinite(Date.parse(date))||new Date(date).toISOString().slice(0,10)!==date||Date.parse(date)>Date.now()||!/^CD(X_(IG|HY)|S_[A-Z0-9.]{1,16}_5Y)$/.test(k)||!v||!Number.isFinite(+v)||+v<0||seen.has(key))throw Error('Invalid or duplicate observation');
 seen.add(key);return [date,k,+v];
 }).sort((a,b)=>a[0].localeCompare(b[0]));
}
function cds(){
 view.insertAdjacentHTML('beforeend','<div class="row"><label>Import CSV <input type="file" id="upload" accept=".csv"></label><button id="clear">Reset</button><small>Browser only · date,instrument,bps</small></div><div id="error" role="alert"></div><div id="cdsbody"></div>');
 function show(){
 const data=custom||stock,names=[...new Set(data.map(r=>r[1]))];
 const groups=names.map(n=>data.filter(r=>r[1]===n)),t={columns:['Instrument','As of','Last · bp','Δ1','Δ5','Δ20'],data:groups.map(g=>{const [date,k,v]=g.at(-1);return [k,date,v,...[1,5,20].map(n=>g.length>n?v-g.at(-1-n)[2]:null)]})};
 $('#cdsbody').innerHTML='<div class="row">'+(custom?'<small>Local import · session only</small>':source+'<small>15 Dec 2026 · trade medians, including converted spreads</small>')+['CDX_IG','CDX_HY'].filter(n=>!names.includes(n)).map(n=>'<small>'+n.replace('_',' ')+' —</small>').join('')+'</div>'+panel('protection','Credit protection · bp')+table(t,'Spreads');
 if(groups.some(g=>g.length>1))plot('#protection',groups.map((g,i)=>({name:names[i],x:g.map(r=>r[0]),y:g.map(r=>r[2]),mode:'lines+markers'})));
 else plot('#protection',[{type:'bar',x:names.map(k=>k.replace('CDS_','').replace('_5Y','')),y:t.data.map(r=>r[2]),marker:{color:colors},text:t.data.map(r=>String(r[2])),textposition:'auto'}]);
 }
 $('#upload').onchange=async e=>{try{const file=e.target.files[0];if(!file)return;if(file.size>5000000)throw Error('Maximum file size 5 MB');custom=parseCSV(await file.text());$('#error').textContent='';show()}catch(err){$('#error').textContent=err.message}};
 $('#clear').onclick=()=>{custom=null;$('#upload').value='';$('#error').textContent='';show()};show();
}
function warning(){
 view.insertAdjacentHTML('beforeend','<div class="row">'+choose('mom',Object.keys(D.momentum))+'<small>Momentum · bp</small><span class="badge">'+D.regime+'</span></div><div id="stats"></div>'+panel('velocity','Spread momentum')+'<div id="latest"></div>'+table(D.components,'Monitor weights')+table(D.alerts,'Divergence or Z252 ≥ 2'));
 function show(){const t=D.momentum[$('#mom').value],ks=['Δ5','Δ20','Δ60','Δ252'];$('#stats').innerHTML=cards(ks,ks.map(k=>fmt(series(t,k).at(-1))));lines('#velocity',t,'Date',ks,'bp');$('#latest').innerHTML=table({...t,data:t.data.slice(-20).reverse()},'Last 20 observations')}
 $('#mom').onchange=show;show();
}
function quant(){
 const tabs=['Dependence','Event study','Walk-forward'];
 view.insertAdjacentHTML('beforeend',seg('tabs',tabs,tabs[0])+'<div id="quant"></div>');
 function show(tab){
 const el=$('#quant');
 if(tab===tabs[0]){
 el.innerHTML='<div class="row"><label>Start year <input type="range" min="1990" max="2026" value="1997" id="year"><output id="yearVal"></output></label><label>Lag ± <input type="range" min="5" max="90" value="30" id="lag"><output id="lagVal"></output></label></div><div class="pair">'+panel('lags','Baa–Aaa vs Nasdaq · positive = credit leads')+panel('roll','63-session correlation')+'</div>'+panel('heat','Daily changes & equity returns',true)+table(D.loadings,'OAS PC1 · '+D.variance+'% variance');
 function update(){const year=$('#year').value,n=+$('#lag').value;$('#yearVal').value=year;$('#lagVal').value=n;const {lags,corr}=D.dependence[year],v=lags.data.filter(r=>Math.abs(r[0])<=n);
 plot('#lags',[{type:'bar',x:v.map(r=>r[0]),y:v.map(r=>r[1])}],'Pearson r','Lag');
 lines('#roll',since(year),'Date',['Correlation']);
 plot('#heat',[{type:'heatmap',x:corr.columns,y:corr.columns,z:corr.data,zmin:-1,zmax:1,colorscale:[[0,'#ba564d'],[.5,'#192a40'],[1,'#137a71']],texttemplate:'%{z:.2f}',textfont:{color:'white'},showscale:false}], '','',{hovermode:'closest',yaxis:{autorange:'reversed',automargin:true},xaxis:{automargin:true}});
 }
 $('#year').oninput=update;$('#lag').oninput=update;update();
 }else if(tab===tabs[1]){
 el.innerHTML='<div class="row">'+choose('event',['Dot-com','GFC','Current',...Object.keys(D.study).filter(k=>!['Dot-com','GFC','Current'].includes(k))])+'<small>Anchor = 100</small></div>'+panel('eventchart','Baa–Aaa & Nasdaq',true)+table(D.events,'Event windows')+'<small>Lead · first 20-observation widening ≥10 bp within 126 sessions</small>';
 const update=()=>lines('#eventchart',D.study[$('#event').value],'Session',['Spread','Nasdaq'],'Indexed','Sessions from anchor');$('#event').onchange=update;update();
 }else el.innerHTML='<div class="row"><small>Nasdaq −8% within 21 sessions · annual expanding fits · core &gt; 50</small></div>'+table(D.models,'Model metrics')+table(D.bands,'Core regimes')+table(D.recent,'Monitor since HY warm-up')+table(D.audit,'Alert audit')+table(D.predictions,'Predictions');
 }
 connect('tabs',show);show(tabs[0]);
}
function tech(){
 view.insertAdjacentHTML('beforeend','<div class="row">'+choose('issuer',['MSFT','META'])+'<small>Fiscal years · USD millions</small></div><div id="tech"></div>');
 function show(){const k=$('#issuer').value,t={...D.filings,data:D.filings.data.filter(r=>r[0]===k)},c=(custom||stock).filter(r=>r[1]==='CDS_'+k+'_5Y').at(-1);
 $('#tech').innerHTML='<div class="row"><span class="badge">5Y CDS &nbsp; '+(c?c[2]+' bp · '+c[0]:'—')+'</span>'+(custom?'':source)+'</div>'+panel('funding','Investment & funding')+table(t,'Fundamentals');
 plot('#funding',['Capex','FCF','LT debt incl current'].map(name=>({type:'bar',name,x:t.data.map(r=>'FY '+r[1]),y:series(t,name)})),'USD mn','',{barmode:'group'});
 }
 $('#issuer').onchange=show;show();
}
function sources(){
 const t=D.catalog,limit={Q:200,M:80,W:18};
 const audit={columns:[...t.columns.slice(0,8),'Status',...t.columns.slice(8)],data:t.data.map(r=>[...r.slice(0,8),!r[5]?'Missing':(Date.now()-Date.parse(r[5]))/86400000>(limit[r[3]]||6)?'Stale':'OK',...r.slice(8)])};
 view.insertAdjacentHTML('beforeend',table(audit,'Source catalog')+table({columns:['Issuer','FY','Filing'],data:D.filings.data.map(r=>[r[0],r[1],r[D.filings.columns.indexOf("source")]])},'Annual filings')+'<div class="row">'+source+'<a href="https://github.com/ChengszuPeng/credit-observatory#readme">Methodology ↗</a><small>ICE OAS & proprietary histories · local app only</small></div>');
}
function render(){
 downloads.splice(0).forEach(h=>URL.revokeObjectURL(h));
 document.querySelectorAll('.js-plotly-plot').forEach(el=>Plotly.purge(el));
 active=Math.max(0,routes.indexOf(location.hash.slice(1)));
 document.querySelectorAll('nav a').forEach((el,i)=>{el.classList.toggle('selected',i===active);if(i===active)el.setAttribute('aria-current','page');else el.removeAttribute('aria-current')});
 view.innerHTML='<h1>'+pages[active]+'</h1>';
 [overview,historyPage,cds,warning,quant,tech,sources][active]();
 window.scrollTo(0,0);
}
fetch('snapshot.json').then(r=>r.json()).then(d=>{
 D=d;$('time').textContent=D.date;$('#asof').textContent='SNAPSHOT  /  '+D.date;
 $('nav').innerHTML=pages.map((p,i)=>'<a href="#'+routes[i]+'"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="'+paths[i]+'"/></svg>'+p+'</a>').join('');
 window.onhashchange=render;render();
}).catch(err=>{view.textContent='Dashboard unavailable · '+err.message});
