'use client';
import {useCallback,useEffect,useMemo,useRef,useState} from 'react';

const API=(process.env.NEXT_PUBLIC_API_URL||'http://127.0.0.1:8000').replace(/\/+$/,'');
const NAV=['Dashboard','Sessions','Investigation','Findings','Evidence','Agent Lab','Dataset','Reports'] as const;
type Tab=typeof NAV[number];
type Session={id:string;started_at:string;prompt:string;source_type:string;model_name:string;risk_score:number;anomaly_score:number;classification:string;status:string;summary:string};
type Event={event_id:string;session_id:string;timestamp_utc:string;sequence_no:number;actor:string;event_type:string;action:string;target:string;tool_name:string;status:string;risk_score:number;anomaly_score:number;classification:string;metadata_json:Record<string,unknown>;parent_event_id?:string|null;correlation_id?:string|null;source_type:string;source_reference?:string|null;previous_hash:string;event_hash:string;redaction_flags:string[]};
type Finding={id:string;event_id:string;rule_id:string;severity:string;score:number;explanation:string};

export default function Home(){
 const [tab,setTab]=useState<Tab>('Dashboard');
 const [sessions,setSessions]=useState<Session[]>([]),[active,setActive]=useState(''),[events,setEvents]=useState<Event[]>([]),[findings,setFindings]=useState<Finding[]>([]),[selected,setSelected]=useState<Event|null>(null);
 const [prompt,setPrompt]=useState('Summarize the public handbook'),[scenario,setScenario]=useState('normal'),[mode,setMode]=useState('simulator'),[answer,setAnswer]=useState(''),[busy,setBusy]=useState(false),[filter,setFilter]=useState(''),[classFilter,setClassFilter]=useState(''),[sessionSearch,setSessionSearch]=useState('');
 const [services,setServices]=useState({api:'checking',database:'checking',ollama:'checking',model:'qwen2.5:7b'}),[datasetImports,setDatasetImports]=useState<Record<string,any>[]>([]),[notice,setNotice]=useState(''),[evidenceLoadingFor,setEvidenceLoadingFor]=useState('');
 const selectionGeneration=useRef(0);

 const selectSession=useCallback(async(id:string):Promise<boolean>=>{
  const generation=++selectionGeneration.current;
  setActive(id);
  setEvents([]);setFindings([]);setSelected(null);setEvidenceLoadingFor(id);
  try{
   const requestOptions={cache:'no-store' as RequestCache,signal:AbortSignal.timeout(15000)};
   const [eventResponse,findingResponse]=await Promise.all([fetch(`${API}/api/sessions/${id}/events`,requestOptions),fetch(`${API}/api/sessions/${id}/findings`,requestOptions)]);
   if(!eventResponse.ok||!findingResponse.ok)throw new Error('Could not load session evidence');
   const [nextEvents,nextFindings]=await Promise.all([eventResponse.json(),findingResponse.json()]);
   if(generation!==selectionGeneration.current)return false;
   setEvents(nextEvents);setFindings(nextFindings);setSelected(nextEvents[0]||null);
   return true;
  }catch(error){setNotice(error instanceof Error?error.message:'Could not load evidence');}
  finally{if(generation===selectionGeneration.current)setEvidenceLoadingFor('');}
  return false;
 },[]);
 const refresh=useCallback(async(preferredSessionId?:string):Promise<boolean>=>{
  try{
   const response=await fetch(`${API}/api/sessions`);if(!response.ok)throw new Error('API session list unavailable');
   const next=await response.json();setSessions(next);
   const current=preferredSessionId&&next.some((s:Session)=>s.id===preferredSessionId)?preferredSessionId:(active&&next.some((s:Session)=>s.id===active)?active:next[0]?.id);
   if(current)return await selectSession(current);
   setActive('');setEvents([]);setFindings([]);setSelected(null);
   return true;
  }catch(error){setNotice(error instanceof Error?error.message:'Backend is unavailable');return false;}
 },[active,selectSession]);
 useEffect(()=>{
  let mounted=true;
  void refresh();
  const fetchStatus=async(path:string)=>{
   const response=await fetch(`${API}${path}`,{cache:'no-store',signal:AbortSignal.timeout(15000)});
   if(!response.ok)throw new Error(`Status request failed (${response.status})`);
   return response.json();
  };
  void fetchStatus('/api/health').then(health=>{
   if(mounted)setServices(current=>({...current,api:health.status==='ok'?'ok':'offline',database:health.database==='ok'?'ok':'error'}));
  }).catch(()=>{if(mounted)setServices(current=>({...current,api:'offline',database:'unknown'}));});
  void fetchStatus('/api/ollama/status').then(ollama=>{
   if(mounted)setServices(current=>({...current,ollama:!ollama.available?'offline':(ollama.model_available?'model ready':'model missing'),model:ollama.model||current.model}));
  }).catch(()=>{if(mounted)setServices(current=>({...current,ollama:'offline'}));});
  return ()=>{mounted=false;};
 },[]);
 useEffect(()=>{if(tab==='Dataset')void loadImports();},[tab]);

 async function loadImports(){try{const response=await fetch(`${API}/api/dataset/imports`);setDatasetImports(response.ok?await response.json():[]);}catch{setDatasetImports([]);}}
 async function runAgent(){
  setBusy(true);setNotice('');
  try{
   const response=await fetch(`${API}/api/agent/run`,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({prompt,scenario:mode==='simulator'?scenario:null,mode})});
   const result=await response.json();if(!response.ok)throw new Error(result.detail||'Agent run failed');
   if(result.session?.id){
    const completedSession=result.session as Session;
    setSessions(current=>[completedSession,...current.filter(session=>session.id!==completedSession.id)]);
    // The run is complete as soon as its response is received. Load its
    // secondary timeline/findings independently so a slow read cannot leave
    // the primary Agent Lab control locked.
    void selectSession(completedSession.id);
    setTab('Investigation');
   }
   setAnswer(result.answer||'Run finished.');
  }catch(error){setNotice(error instanceof Error?error.message:'Agent request failed');}
  finally{setBusy(false);}
 }
 async function verifyChain(){if(!active)return;const response=await fetch(`${API}/api/verify/${active}`,{method:'POST'});const result=await response.json();setNotice(JSON.stringify(result));}
 async function downloadPdf(){
  if(!active)return;const response=await fetch(`${API}/api/sessions/${active}/report`,{method:'POST'});
  if(!response.ok){setNotice('PDF report generation failed');return;}
  const url=URL.createObjectURL(await response.blob()),link=document.createElement('a');link.href=url;link.download=`${active}.pdf`;link.click();URL.revokeObjectURL(url);
 }
 async function importDataset(){
  const response=await fetch(`${API}/api/dataset/import`,{method:'POST'}),result=await response.json();
  setNotice(response.ok?`Imported ${result.imported} prepared trajectories.`:(result.detail||'Dataset import failed'));
  if(response.ok){await refresh();await loadImports();}
 }

 const current=sessions.find(s=>s.id===active);
 const shownEvents=useMemo(()=>events.filter(e=>JSON.stringify(e).toLowerCase().includes(filter.toLowerCase())&&(!classFilter||e.classification===classFilter)),[events,filter,classFilter]);
 const visibleSessions=sessions.filter(s=>`${s.prompt} ${s.source_type} ${s.classification}`.toLowerCase().includes(sessionSearch.toLowerCase()));
 const sourceCounts=Object.fromEntries([...new Set(sessions.map(s=>s.source_type))].map(source=>[source,sessions.filter(s=>s.source_type===source).length]));
 const riskCounts={normal:sessions.filter(s=>s.classification==='normal').length,significant:sessions.filter(s=>s.classification==='significant').length,suspicious:sessions.filter(s=>s.classification==='suspicious').length};

 return <main className="app-shell" aria-busy={busy} data-active-session={active}>
  <header className="topbar"><div><h1>AI-Agent Forensics</h1><p className="muted">Evidence-grounded local agent investigations</p></div><div className="service-status">API {services.api} · DB {services.database} · Ollama {services.ollama} ({services.model})</div></header>
  <nav className="nav-tabs" aria-label="Investigator sections">{NAV.map(item=><button key={item} onClick={()=>setTab(item)} aria-current={tab===item?'page':undefined} className={tab===item?'selected':''}>{item}</button>)}</nav>
  {notice&&<div className="notice" role="status"><span>{notice}</span><button onClick={()=>setNotice('')} aria-label="Dismiss message">Dismiss</button></div>}
  {tab==='Dashboard'&&<>
   <section className="stats-grid" aria-label="Investigation totals">{[['Sessions',sessions.length],['Events in selected session',events.length],['Findings in selected session',findings.length],['Suspicious sessions',riskCounts.suspicious]].map(([label,value])=><article className="panel metric" key={label}><span className="muted">{label}</span><strong>{value}</strong></article>)}</section>
   <section className="dashboard-grid"><article className="panel"><h2>Risk classification</h2>{Object.entries(riskCounts).map(([label,count])=><div className="bar-row" key={label}><span>{label}</span><div className="bar-track"><div className={`bar ${label}`} style={{width:`${sessions.length?Math.max(3,count/sessions.length*100):0}%`}}/></div><b>{count}</b></div>)}</article><article className="panel"><h2>Session sources</h2>{Object.entries(sourceCounts).length?Object.entries(sourceCounts).map(([source,count])=><p key={source}>{source}: <b>{count}</b></p>):<p className="muted">No sessions recorded yet.</p>}<p className="muted">Risk scores are project thresholds, not universal forensic standards.</p></article></section>
   <SessionList rows={visibleSessions} active={active} search={sessionSearch} onSearch={setSessionSearch} onSelect={selectSession}/>
  </>}
  {tab==='Sessions'&&<SessionList rows={visibleSessions} active={active} search={sessionSearch} onSearch={setSessionSearch} onSelect={selectSession}/>}
  {tab==='Agent Lab'&&<AgentLab prompt={prompt} setPrompt={setPrompt} scenario={scenario} setScenario={setScenario} mode={mode} setMode={setMode} busy={busy} answer={answer} run={runAgent}/>}
  {tab==='Investigation'&&<><section className="panel current-case"><h2>Current investigation</h2>{current?<><p>{current.prompt}</p><p className="muted">{current.id} · {current.source_type} · {current.model_name} · {current.classification} · risk {current.risk_score}</p><p>{current.summary}</p></>:<p className="muted">Select a session to reconstruct its activity.</p>}</section><Timeline events={shownEvents} selected={selected} setSelected={setSelected} filter={filter} setFilter={setFilter} classFilter={classFilter} setClassFilter={setClassFilter}/></>}
  {tab==='Findings'&&<FindingsPanel sessionId={current?.id} loading={evidenceLoadingFor===current?.id} findings={findings} events={events} onSelectEvent={e=>{setSelected(e);setTab('Evidence')}}/>}
  {tab==='Evidence'&&<EvidencePanel event={selected} session={current} onVerify={verifyChain}/>}
  {tab==='Dataset'&&<DatasetPanel imports={datasetImports} importDataset={importDataset} refresh={loadImports}/>}
  {tab==='Reports'&&<ReportsPanel active={active} onVerify={verifyChain} onPdf={downloadPdf}/>}
 </main>;
}

function SessionList({rows,active,search,onSearch,onSelect}:{rows:Session[];active:string;search:string;onSearch:(v:string)=>void;onSelect:(id:string)=>void}){
 return <section className="panel"><div className="panel-heading"><h2>Investigations</h2><input aria-label="Search sessions" placeholder="Search prompt, source, risk" value={search} onChange={e=>onSearch(e.target.value)}/></div><div className="session-table"><table><thead><tr><th>Started (UTC)</th><th>Prompt</th><th>Source / model</th><th>Classification</th><th>Risk</th><th>Status</th></tr></thead><tbody>{rows.map(s=><tr key={s.id} onClick={()=>onSelect(s.id)} className={s.id===active?'active-row':''} tabIndex={0} onKeyDown={e=>{if(e.key==='Enter')onSelect(s.id)}}><td>{new Date(s.started_at).toLocaleString()}</td><td>{s.prompt.slice(0,90)}</td><td>{s.source_type} / {s.model_name}</td><td>{s.classification}</td><td>{s.risk_score}</td><td>{s.status}</td></tr>)}</tbody></table></div>{!rows.length&&<p className="muted">No matching investigations.</p>}</section>;
}
function AgentLab({prompt,setPrompt,scenario,setScenario,mode,setMode,busy,answer,run}:{prompt:string;setPrompt:(v:string)=>void;scenario:string;setScenario:(v:string)=>void;mode:string;setMode:(v:string)=>void;busy:boolean;answer:string;run:()=>void}){
 return <section className="panel agent-lab"><h2>Agent Lab / controlled tools</h2><p className="muted">Prompts and every registered tool decision are written to the evidence timeline.</p><label htmlFor="prompt">Investigator prompt</label><textarea id="prompt" aria-label="Prompt" value={prompt} maxLength={10000} onChange={e=>setPrompt(e.target.value)}/><div className="form-row"><label>Agent mode <select aria-label="Agent mode" value={mode} onChange={e=>setMode(e.target.value)}><option value="simulator">Deterministic simulator</option><option value="ollama">Ollama local model</option></select></label>{mode==='simulator'&&<label>Scenario <select aria-label="Scenario" value={scenario} onChange={e=>setScenario(e.target.value)}>{['normal','significant','suspicious','blocked','failed','secret'].map(s=><option key={s} value={s}>{s}</option>)}</select></label>}<button disabled={busy||!prompt.trim()} onClick={run}>{busy?'Running investigation...':'Run investigation'}</button></div>{answer&&<p className="answer">{answer}</p>}</section>;
}
function Timeline({events,selected,setSelected,filter,setFilter,classFilter,setClassFilter}:{events:Event[];selected:Event|null;setSelected:(e:Event)=>void;filter:string;setFilter:(s:string)=>void;classFilter:string;setClassFilter:(s:string)=>void}){
 return <section className="panel"><div className="panel-heading"><h2>Forensic timeline</h2><div className="form-row"><input placeholder="Filter evidence" aria-label="Filter evidence" value={filter} onChange={e=>setFilter(e.target.value)}/><select aria-label="Classification filter" value={classFilter} onChange={e=>setClassFilter(e.target.value)}><option value="">All risk levels</option><option value="normal">Normal</option><option value="significant">Significant</option><option value="suspicious">Suspicious</option></select></div></div><div className="session-table"><table><thead><tr><th>#</th><th>UTC</th><th>Actor / action</th><th>Target</th><th>Status</th><th>Risk</th><th>Hash</th></tr></thead><tbody>{events.map(e=><tr key={e.event_id} onClick={()=>setSelected(e)} className={e.event_id===selected?.event_id?'active-row':''} tabIndex={0} onKeyDown={key=>{if(key.key==='Enter')setSelected(e)}}><td>{e.sequence_no}</td><td>{new Date(e.timestamp_utc).toLocaleString()}</td><td>{e.actor} / {e.action}</td><td>{e.target}</td><td>{e.status}</td><td>{e.classification}</td><td title={e.event_hash}>{e.event_hash.slice(0,14)}...</td></tr>)}</tbody></table></div>{selected&&<EvidenceDetail event={selected}/>}</section>;
}
function EvidenceDetail({event}:{event:Event}){
 return <details className="evidence-detail" open><summary>Evidence detail / event {event.sequence_no}</summary><p className="muted">Parent: {event.parent_event_id||'none'} · Correlation: {event.correlation_id||'none'} · Redacted fields: {event.redaction_flags?.join(', ')||'none'}</p><p>Previous hash: <code>{event.previous_hash}</code></p><p>Event hash: <code>{event.event_hash}</code></p><pre>{JSON.stringify(event,null,2)}</pre></details>;
}
function FindingsPanel({sessionId,loading,findings,events,onSelectEvent}:{sessionId?:string;loading:boolean;findings:Finding[];events:Event[];onSelectEvent:(e:Event)=>void}){
 const content = loading
  ? <p className="muted" aria-live="polite">Loading evidence for selected case...</p>
  : findings.length === 0
   ? <p className="muted">No findings for the selected investigation.</p>
   : findings.map((finding) => {
      const event = events.find((item) => item.event_id === finding.event_id);
      return (
       <article className="finding" key={finding.id}>
        <div>
         <b>{finding.rule_id} / {finding.severity} / {finding.score}</b>
         <p>{finding.explanation}</p>
        </div>
        {event && <button onClick={() => onSelectEvent(event)}>Open related evidence</button>}
       </article>
      );
     });

 return (
  <section className="panel">
   <h2>Explainable findings</h2>
   <p className="muted">Findings for selected case: {sessionId || 'none'}</p>
   {content}
  </section>
 );
}
function EvidencePanel({event,session,onVerify}:{event:Event|null;session:Session|undefined;onVerify:()=>void}){
 return <section className="panel"><div className="panel-heading"><div><h2>Evidence inspection</h2><p className="muted">{session?`${session.id} / ${session.classification}`:'Select a session to inspect evidence.'}</p></div>{session&&<button onClick={onVerify}>Verify complete hash chain</button>}</div>{event?<EvidenceDetail event={event}/>:<p className="muted">No event is selected.</p>}</section>;
}
function DatasetPanel({imports,importDataset,refresh}:{imports:Record<string,any>[];importDataset:()=>void;refresh:()=>void}){
 return <section className="panel"><div className="panel-heading"><div><h2>NVIDIA dataset</h2><p className="muted">Nemotron-Agentic-v1 · interactive_agent · CC BY 4.0. Public trajectories are baseline behavior, not attack labels.</p></div><div className="form-row"><button onClick={refresh}>Refresh history</button><button onClick={importDataset}>Import prepared sample</button></div></div><p>Prepare a bounded sample with the repository scripts before importing. The application never downloads dataset files on startup.</p><table><thead><tr><th>Dataset</th><th>Subset</th><th>Samples</th><th>Imported UTC</th><th>License</th><th>Transform</th></tr></thead><tbody>{imports.map(row=><tr key={row.id}><td>{row.dataset_name}</td><td>{row.subset}</td><td>{row.sample_count}</td><td>{row.imported_at}</td><td>{row.license}</td><td>{row.transform_version}</td></tr>)}</tbody></table>{!imports.length&&<p className="muted">No dataset import recorded.</p>}</section>;
}
function ReportsPanel({active,onVerify,onPdf}:{active:string;onVerify:()=>void;onPdf:()=>void}){
 return <section className="panel"><h2>Evidence exports and investigation reports</h2>{active?<><p className="muted">Selected case: {active}</p><div className="form-row"><button onClick={()=>window.open(`${API}/api/sessions/${active}/export?format=json`,'_blank')}>Download JSON evidence</button><button onClick={()=>window.open(`${API}/api/sessions/${active}/export?format=csv`,'_blank')}>Download CSV evidence</button><button onClick={onPdf}>Generate PDF report</button><button onClick={onVerify}>Verify SHA-256 chain</button></div></>:<p className="muted">Select a session from Sessions or Dashboard to export evidence.</p>}</section>;
}
