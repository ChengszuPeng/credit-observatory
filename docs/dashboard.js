'use strict';
const $=s=>document.querySelector(s), view=$('#view');
const pages=['Market Overview','Historical Crisis Comparison','CDS Monitor','Early Warning System','Quantitative Research','Technology Sector Analysis','Data Quality and Sources'];
const routes=['overview','history','cds','warning','quant','tech','sources'];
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
const panel=(id,title)=>'<div class="panel"><div class="chart" data-title="'+esc(title)+'" id="'+id+'"></div></div>';
const cards=(labels,values)=>'<div class="cards">'+labels.map((k,i)=>'<div><small>'+esc(k)+'</small><b>'+esc(values[i])+'</b></div>').join('')+'</div>';
function exportLink(t,title,label="Export CSV"){
 const csv=[t.columns,...t.data].map(r=>r.map(v=>'"'+String(v??'').replaceAll('"','""')+'"').join(',')).join('\n');
 const href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));downloads.push(href);
 return '<a class="export" download="'+esc(title)+'.csv" href="'+href+'">'+label+'</a>';
}
function table(t,title,heading=false){
 const header=t.columns.map((k,i)=>'<th>'+(!i&&['Factor','Cycle','Series'].includes(k)?'':esc(k))+'</th>').join('');
 const body=t.data.map(r=>'<tr>'+r.map(v=>'<td class="'+(typeof v==='string'?'text':'')+'">'+(typeof v==='string'&&v.startsWith('https://')?'<a target="_blank" rel="noopener" href="'+esc(v)+'">Source ↗</a>':fmt(v))+'</td>').join('')+'</tr>').join('');
 return (heading?'<h2>'+esc(title)+'</h2>':'')+'<div class="scroll"><table><thead><tr>'+header+'</tr></thead><tbody>'+body+'</tbody></table></div>'+exportLink(t,title);
}
const downloads=[];
function plot(id,traces,y='',x='',extra={}){
 const el=$(id);
 const fullscreen={name:'Fullscreen',icon:Plotly.Icons.autoscale,click:()=>document.fullscreenElement?document.exitFullscreen():el.parentElement.requestFullscreen()};
 Plotly.react(el,traces,{template:D.template,title:{text:el.dataset.title},height:350,colorway:colors,margin:{t:55,l:5,b:10,r:10},xaxis:{title:{text:x},automargin:true},yaxis:{gridcolor:'#253349',title:{text:y},automargin:true},hovermode:'x unified',legend:{orientation:'h',y:-.2},...extra},{responsive:true,displaylogo:false,displayModeBar:'hover',modeBarButtonsToRemove:['select2d','lasso2d'],modeBarButtonsToAdd:[fullscreen]});
}
function lines(id,t,x,keys,unit='',xlabel=''){
 plot(id,keys.map(k=>({name:k,x:series(t,x),y:series(t,k),connectgaps:true,type:'scatter',mode:t.data.length===1?'markers':'lines'})),unit,xlabel);
}
let imported=null;
function marketFile(text){
 const rows=text.trim().split(/\r?\n/).map(l=>l.split(','));
 const head=rows.shift(),hi=head.indexOf('HY'),ig=head.indexOf('IG');
 if(head[0]!=='date'||hi<0||ig<0)throw Error('Select market.csv from Export market history.');
 const result=new Map();
 for(const row of rows){
  if(!/^\d{4}-\d{2}-\d{2}$/.test(row[0]))throw Error('Invalid date');
  const pair=[hi,ig].map(i=>row[i]?Number(row[i]):null);
  if(pair.some(v=>v!==null&&!Number.isFinite(v)))throw Error('Invalid spread');
  if(pair.some(v=>v!==null))result.set(row[0],pair);
 }
 if(!result.size)throw Error('No HY or IG data');
 return result;
}
function overview(){
 const date=new Date(D.date+'T00:00:00Z').toLocaleDateString('en-GB',{timeZone:'UTC',day:'2-digit',month:'short',year:'numeric'});
 view.insertAdjacentHTML('beforeend',cards(['Monitor / 100','Fixed core','Baa–Aaa · bp','Nasdaq drawdown · %'],D.metrics.map(v=>v.toFixed(1)))+
 '<div class="caption">'+date+' • '+D.regime+' • Monitor weights vary with coverage. Use Core across cycles.</div><div class="label">Display from</div>'+seg('start',['1997','2005','2020','2024','2026'],'2024')+'<div class="pair">'+panel('bonds','Corporate spreads')+panel('risk','Risk scores')+'</div><h2>Market tape</h2><div class="caption">Changes in displayed units over 1, 5 and 20 observations. ICE OAS · '+ice()+'</div><div id="tape"></div><label>Local HY / IG · market.csv<input type="file" id="marketfile" class="upload" accept=".csv"></label><div id="error" role="alert"></div>');
 function show(yr){
  const t=since(yr),quote={columns:D.tape.columns,data:[...D.tape.data]};
  if(imported){
   const bonds={columns:[...t.columns,'HY','IG'],data:t.data.map(r=>[...r,...(imported.get(r.at(-1))||[null,null])])};
   plot('#bonds',['HY','IG','Baa-Aaa'].map(name=>({name,mode:'lines',connectgaps:true,x:series(bonds,'Date'),y:series(bonds,name)})),'bp');
   for(const [i,name] of [[1,'IG'],[0,'HY']]){
    const points=[...imported].filter(r=>r[1][i]!==null&&r[0]<=D.date).sort((a,b)=>a[0].localeCompare(b[0]));
    if(points.length){const [dt,vals]=points.at(-1);quote.data.unshift([name,dt,'bp',vals[i],...[1,5,20].map(n=>points.length>n?vals[i]-points.at(-1-n)[1][i]:null)])}
   }
  }else lines('#bonds',t,'Date',['Baa-Aaa','Baa-10Y'],'bp');
  lines('#risk',t,'Date',['Monitor','Core'],'points');
  $('#tape').innerHTML=table(quote,'Market tape')+exportLink(D.history,'public-history','Export market history');
 }
 $('#marketfile').onchange=async e=>{try{const file=e.target.files[0];if(!file)return;imported=marketFile(await file.text());$('#error').textContent='';show($('#start .on').textContent)}catch(err){$('#error').textContent=err.message}};
 connect('start',show);show('2024');
}
function since(yr){return {...D.history,data:D.history.data.filter(r=>r.at(-1).slice(0,4)>=Number(yr))}}
function ice(){return D.catalog.data.filter(r=>['HY','IG','BB','BBB','CCC'].includes(r[0])).map(r=>'<a target="_blank" rel="noopener" href="'+r.at(-1)+'">'+r[0]+' ↗</a>').join(' ')}
function historyPage(){
 view.insertAdjacentHTML('beforeend','<div class="controls"><label>Credit measure'+choose('measure',Object.keys(D.cycles))+'</label><div class="label">Scale'+seg('scale',['Basis points','Start = 100','Z252','Percentile'],'Basis points')+'</div></div>'+panel('overlay','')+'<div class="caption">1997–2002 / 2005–2009 / 2024 onward. EBP is monthly. Drawdowns reset at each period start. Spreads use Baa–Aaa.</div>'+table(D.periods,'Baa–Aaa & Nasdaq')+'<div class="row"><small>ICE OAS · since Dec 2023</small>'+ice()+'</div>');
 function show(){
 const k=$('#measure').value, mode=$('#scale .on').textContent;
 const field={'Basis points':'Spread','Start = 100':'Indexed'}[mode]||mode;
 $('#overlay').dataset.title=k+'   /   '+mode;
 plot('#overlay',Object.entries(D.cycles[k]).map(([name,t])=>({name,x:t.data.map((_,i)=>i),y:series(t,field),customdata:series(t,'Date'),hovertemplate:'%{customdata} · %{y:.2f}<extra>'+name+'</extra>',mode:'lines'})),mode,'Observations since period start');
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
 view.insertAdjacentHTML('beforeend','<div class="caption">Spread quotes only • CDX HY price points and upfront amounts are unsupported.</div><label>CSV with date,instrument,bps • CDX_IG, CDX_HY or CDS_MSFT_5Y</label><div class="upload"><label class="pick">↥ &nbsp; Upload<input type="file" aria-label="Upload" id="upload" accept=".csv"></label><small>5 MB • CSV • Browser only</small><button id="clear">Reset</button></div><div id="error" role="alert"></div><div id="cdsbody"></div>');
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
 view.insertAdjacentHTML('beforeend','<div class="caption">Latest Nasdaq session • blank signals excluded • expanding percentiles except binary divergence</div>'+table(D.components,'Monitor weights')+'<label>Momentum series'+choose('mom',Object.keys(D.momentum))+'</label>'+panel('velocity','')+'<div id="latest"></div><div class="caption">Baa–Aaa • divergence or Z252 ≥ 2</div>'+table(D.alerts,'Alerts'));
 function show(){const k=$('#mom').value,t=D.momentum[k];$('#velocity').dataset.title=k+'   /   widening';lines('#velocity',t,'Date',['Δ5','Δ20','Δ60'],'bp');$('#latest').innerHTML=table({...t,data:t.data.slice(-20).reverse()},'Last 20 observations')}
 $('#mom').onchange=show;show();
}
function quant(){
 const tabs=['Dependence','Event study','Walk-forward'];
 view.insertAdjacentHTML('beforeend',seg('tabs',tabs,tabs[0])+'<div id="quant"></div>');
 function show(tab){
 const el=$('#quant');
 if(tab===tabs[0]){
 el.innerHTML='<label class="slider">Start year <input type="range" min="1990" max="2026" value="1997" id="year"><output id="yearVal"></output></label><label class="slider">Lag range <input type="range" min="5" max="90" value="30" id="lag"><output id="lagVal"></output></label>'+panel('lags','Baa–Aaa daily changes vs Nasdaq returns')+panel('roll','63-session rolling correlation')+panel('heat','Daily changes & equity returns',true)+table(D.loadings,'OAS PC1 · '+D.variance+'% variance',true);
 function update(){const year=$('#year').value,n=+$('#lag').value;$('#yearVal').value=year;$('#lagVal').value=n;for(const key of ['year','lag']){const r=$('#'+key);r.style.setProperty('--progress',100*(r.value-r.min)/(r.max-r.min)+'%');$('#'+key+'Val').style.left=(2+96*(r.value-r.min)/(r.max-r.min))+'%'}const {lags,corr}=D.dependence[year],v=lags.data.filter(r=>Math.abs(r[0])<=n);
 plot('#lags',[{type:'bar',x:v.map(r=>r[0]),y:v.map(r=>r[1])}],'Pearson r','Positive lag = credit first');
 lines('#roll',since(year),'Date',['Correlation']);
 plot('#heat',[{type:'heatmap',x:corr.columns,y:corr.columns,z:corr.data,zmin:-1,zmax:1,colorscale:[[0,'#ba564d'],[.5,'#192a40'],[1,'#137a71']],texttemplate:'%{z:.2f}',textfont:{color:'white'},showscale:false}], '','',{hovermode:'closest',yaxis:{autorange:'reversed',automargin:true},xaxis:{automargin:true}});
 }
 $('#year').oninput=update;$('#lag').oninput=update;update();
 }else if(tab===tabs[1]){
 el.innerHTML='<div class="row">'+choose('event',['Dot-com','GFC','Current',...Object.keys(D.study).filter(k=>!['Dot-com','GFC','Current'].includes(k))])+'<small>Anchor = 100</small></div>'+panel('eventchart','Baa–Aaa & Nasdaq',true)+table(D.events,'Event windows')+'<small>Lead · first 20-observation widening ≥10 bp within 126 sessions</small>';
 const update=()=>lines('#eventchart',D.study[$('#event').value],'Session',['Spread','Nasdaq'],'Indexed','Sessions from anchor');$('#event').onchange=update;update();
 }else el.innerHTML='<div class="row"><small>Nasdaq −8% within 21 sessions · annual expanding fits · core &gt; 50</small></div>'+table(D.models,'Model metrics',true)+table(D.bands,'Core regimes',true)+table(D.recent,'Monitor since HY warm-up',true)+table(D.audit,'Alert audit',true)+table(D.predictions,'Predictions',true);
 }
 connect('tabs',show);show(tabs[0]);
}
function tech(){
 view.insertAdjacentHTML('beforeend','<div class="caption">Annual filings • USD millions • Microsoft June and Meta December fiscal years. Total cash capex includes non-AI investment. FCF excludes lease principal.</div><label>Issuer'+choose('issuer',['META','MSFT'])+'</label><div id="tech"></div>');
 function show(){const k=$('#issuer').value,t={...D.filings,data:D.filings.data.filter(r=>r[0]===k)},c=(custom||stock).filter(r=>r[1]==='CDS_'+k+'_5Y').at(-1);
 $('#tech').innerHTML=panel('funding',k+'   /   investment and funding')+table({columns:['year','issuer',...t.columns.slice(2)],data:t.data.map(r=>[r[1],r[0],...r.slice(2)])},'Fundamentals')+'<div class="row">5Y CDS • '+(c?c[2]+' bp · '+c[0]:'—')+' '+(custom?'':source)+'</div>';
 plot('#funding',['Capex','FCF','LT debt incl current'].map(name=>({type:'bar',name,x:t.data.map(r=>String(r[1])),y:series(t,name)})),'USD mn','',{barmode:'relative',xaxis:{type:'category'}});
 }
 $('#issuer').onchange=show;show();
}
function sources(){
 const t=D.catalog,limit={Q:200,M:80,W:18};
 const audit={columns:[...t.columns.slice(0,8),'Status',...t.columns.slice(8)],data:t.data.map(r=>[...r.slice(0,8),!r[5]?'Missing':(Date.now()-Date.parse(r[5]))/86400000>(limit[r[3]]||6)?'Stale':'OK',...r.slice(8)])};
 view.insertAdjacentHTML('beforeend','<div class="caption">Missing counts blank provider rows. Quarterly and monthly dates label periods. Stale limits in calendar days are 6 daily, 18 weekly, 80 monthly and 200 quarterly.</div>'+table(audit,'Source catalog')+table({columns:['Issuer','FY','Filing'],data:D.filings.data.map(r=>[r[0],r[1],r[D.filings.columns.indexOf("source")]])},'Annual filings')+'<div class="row">'+source+'<a href="https://github.com/ChengszuPeng/credit-observatory#readme">Methodology ↗</a><small>ICE OAS & proprietary histories · local app only</small></div>');
}
function render(){
 downloads.splice(0).forEach(h=>URL.revokeObjectURL(h));
 document.querySelectorAll('.js-plotly-plot').forEach(el=>Plotly.purge(el));
 active=Math.max(0,routes.indexOf(location.hash.slice(1)));
 document.querySelectorAll('nav a').forEach((el,i)=>{el.classList.toggle('selected',i===active);if(i===active)el.setAttribute('aria-current','page');else el.removeAttribute('aria-current')});
 view.innerHTML='<h1>'+pages[active]+'</h1>';
 [overview,historyPage,cds,warning,quant,tech,sources][active]();
 if(narrow.matches)toggle(true);window.scrollTo(0,0);
}
const narrow=matchMedia('(max-width:800px)');
function toggle(closed){document.body.classList.toggle('closed',closed);window.dispatchEvent(new Event('resize'))}
$('#expand').onclick=()=>toggle(false);
$('#collapse').onclick=$('#backdrop').onclick=()=>toggle(true);
narrow.onchange=()=>toggle(narrow.matches);
toggle(narrow.matches);
$('#full').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();
document.addEventListener('fullscreenchange',()=>document.querySelectorAll('.chart').forEach(el=>Plotly.relayout(el,{height:el.parentElement===document.fullscreenElement?innerHeight:350})));
document.addEventListener('keydown',e=>{if(e.key==='Escape'){if(narrow.matches)toggle(true);$('details').open=false}});
fetch('snapshot.json?v=streamlit1').then(r=>r.json()).then(d=>{
 D=d;$('time').textContent=D.date;
 $('nav').innerHTML=pages.map((p,i)=>'<a href="#'+routes[i]+'">'+p+'</a>').join('');
 $('nav').onclick=()=>{if(narrow.matches)toggle(true)};window.onhashchange=render;render();
}).catch(err=>{view.textContent='Dashboard unavailable · '+err.message});
