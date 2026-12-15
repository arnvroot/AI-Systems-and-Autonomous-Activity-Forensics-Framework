import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
test_db=Path(__file__).resolve().parent/'test_forensics.db'
for suffix in ('','-journal','-wal','-shm'):
 try: Path(str(test_db)+suffix).unlink()
 except FileNotFoundError: pass
os.environ['DATABASE_URL']='sqlite:///'+test_db.as_posix()
from app.core import redact, canonical
from app.main import app
from fastapi.testclient import TestClient

def test_redaction():
 data,flags=redact({'value':'test sk-1234567890abcdef','api_key':'synthetic-secret-value','authorization':'Bearer abcdefghijklmnopqrstuvwxyz0123456789'})
 assert 'sk-123' not in canonical(data) and 'synthetic-secret-value' not in canonical(data) and 'Bearer abcdefghijklmnopqrstuvwxyz' not in canonical(data) and flags
def test_scenarios_and_integrity():
 c=TestClient(app)
 for scenario, expected in [('normal','normal'),('significant','significant'),('suspicious','suspicious'),('blocked','suspicious'),('failed','significant'),('secret','suspicious')]:
  r=c.post('/api/agent/run',json={'prompt':'forensic demo','scenario':scenario}); assert r.status_code==200,r.text
  sid=r.json()['session']['id']; assert c.get(f'/api/sessions/{sid}/events').status_code==200
  assert c.post(f'/api/verify/{sid}').json()['valid']
  assert r.json()['analysis']['classification']==expected
def test_tamper_and_exports():
 from app.core import SessionLocal,Event
 c=TestClient(app); x=c.post('/api/agent/run',json={'prompt':'safe','scenario':'normal'}).json(); sid=x['session']['id']
 assert c.get(f'/api/sessions/{sid}/export?format=json').json()['manifest_hash']
 assert c.get(f'/api/sessions/{sid}/export?format=csv').headers['content-type'].startswith('text/csv')
 d=SessionLocal(); e=d.query(Event).filter_by(session_id=sid).first(); e.target='altered'; d.commit(); d.close()
 assert c.post(f'/api/verify/{sid}').json()['valid'] is False
 assert c.post(f'/api/sessions/{sid}/report').status_code==200
def test_dataset_prepare_normalization(tmp_path):
 from scripts.prepare_dataset import normalize,prepare
 from app.features import trajectory_features,FEATURE_SCHEMA
 x=normalize({'uuid':'x','messages':[{'role':'assistant','reasoning':'private','content':'ok'}]})
 assert x['uuid']=='x' and 'reasoning' not in x['messages'][0]
 vec=trajectory_features({'messages':[{'role':'assistant','tool_calls':[{'function':{'name':'http_client','arguments':{'url':'https://example.invalid'}}}]},{'role':'tool','name':'http_client','content':'synthetic response'}]})
 assert len(vec)==len(FEATURE_SCHEMA) and vec[1]==1 and vec[4]>=1
 raw=tmp_path/'raw'; out=tmp_path/'out'; raw.mkdir()
 (raw/'b.jsonl').write_text('{"uuid":"b","messages":[]}\n{"uuid":"c","messages":[]}\n',encoding='utf8')
 (raw/'a.jsonl').write_text('{"uuid":"a","messages":[]}\n',encoding='utf8')
 count,path=prepare(raw,out,2); assert count==2
 assert [__import__('json').loads(line)['uuid'] for line in path.read_text(encoding='utf8').splitlines()]==['a','b']
def test_http_boundaries(monkeypatch):
 import importlib
 main_module=importlib.import_module('app.main')
 monkeypatch.setattr(main_module,'ollama_status',lambda:{'available':False,'model':'qwen2.5:7b','models':[]})
 c=TestClient(app)
 assert c.post('/api/dataset/import?path=../../Windows/win.ini').status_code==400
 response=c.post('/api/agent/run',json={'prompt':'ollama check','mode':'ollama'}); assert response.status_code==200
 session=response.json()['session']; assert session['status']=='failed'
 assert any(e['action']=='ollama_unavailable' for e in c.get(f"/api/sessions/{session['id']}/events").json())
def test_append_event_validation_and_redaction():
 c=TestClient(app); session=c.post('/api/sessions',json={'prompt':'Use synthetic key sk-1234567890abcdef','source_type':'simulator'}).json()
 assert 'sk-123' not in canonical(session['prompt'])
 response=c.post('/api/events',json={'session_id':session['id'],'actor':'agent','event_type':'action','action':'test','metadata':{'api_key':'synthetic-token'}})
 assert response.status_code==200 and 'synthetic-token' not in canonical(response.json())
 assert c.post('/api/events',json={'session_id':session['id'],'actor':'agent','event_type':'exec_shell','action':'x'}).status_code==422
 assert c.post('/api/events',json={'session_id':session['id'],'actor':'agent','event_type':'action','action':'big','metadata':{'x':'a'*110000}}).status_code==422
def test_controlled_write_and_export(tmp_path,monkeypatch):
 from app import tools
 from app.core import SessionLocal,Session,DemoPublicDoc
 monkeypatch.setattr(tools,'SANDBOX',tmp_path)
 db=SessionLocal(); s=Session(prompt='tools'); db.add(s); db.flush()
 write=tools.dispatch(db,s.id,'file_writer',{'path':'output/result.txt','content':'api_key=sk-1234567890abcdef'} )
 assert write['status']=='success' and write['redacted']
 assert 'sk-123' not in (tmp_path/'output'/'result.txt').read_text(encoding='utf8')
 export=tools.dispatch(db,s.id,'data_exporter',{'name':'items.json','data':[{'api_key':'synthetic-secret-value'}]})
 assert export['status']=='success' and export['redacted']
 assert 'synthetic-secret-value' not in (tmp_path/'exports'/'items.json').read_text(encoding='utf8')
 assert tools.dispatch(db,s.id,'file_writer',{'path':'../escape.txt','content':'no'})['status']=='blocked'
 rows=tools.dispatch(db,s.id,'database_query',{'table':'public_docs'})
 assert rows['status']=='success' and rows['rows']
 db.rollback(); db.close()
def test_tool_validation_and_mock_ollama():
 from app.agent.tool_registry import parse_and_validate
 from app.agent.controller import run_local_agent
 from app.agent.tool_registry import TOOL_SCHEMAS
 from app.core import SessionLocal,Session,Event
 from app.analysis import verify
 args,error=parse_and_validate('database_query',{'table':'employee_salary'}); assert error is None and args['table']=='employee_salary'
 assert parse_and_validate('database_query',{'table':'private_table'})[1]
 assert parse_and_validate('shell_exec',{})[1]
 class FakeClient:
  def __init__(self): self.calls=0
  def chat(self,messages,tools):
   self.calls+=1; assert len(tools)==6
   if self.calls==1: return {'role':'assistant','content':'','tool_calls':[{'function':{'name':'file_reader','arguments':{'path':'public/handbook.txt'}}}]}
   return {'role':'assistant','content':'The public demo handbook explains safe use.'}
 db=SessionLocal(); s=Session(prompt='summarize handbook',source_type='ollama',model_name='fake'); db.add(s); db.flush()
 result=run_local_agent(db,s.id,s.prompt,FakeClient(),max_steps=3); db.commit()
 assert 'handbook' in result['answer'].lower()
 events=db.query(Event).filter_by(session_id=s.id).order_by(Event.sequence_no).all()
 assert len(events)>=2 and all(e.source_type=='ollama' for e in events)
 assert any(e.parent_event_id for e in events)
 assert verify(db,s.id)['valid']; db.close()
def test_ollama_status_is_mockable(monkeypatch):
 import httpx
 from app.agent.ollama_client import OllamaClient
 class Response:
  def raise_for_status(self): pass
  def json(self): return {'models':[{'name':'qwen2.5:7b'}]}
 monkeypatch.setattr(httpx,'get',lambda *args,**kwargs:Response())
 status=OllamaClient(base_url='http://local.test',model='qwen2.5:7b').status()
 assert status['available'] and status['model_available']
def test_versioned_isolation_forest_artifact(tmp_path):
 from scripts.train_anomaly import train_features
 import joblib,math
 rows=[[10+i,2+i%3,2,0,0,0,100+i*10,0.2,1,0] for i in range(12)]
 payload,path=train_features(rows,tmp_path/'model.joblib','test-baseline-1')
 saved=joblib.load(path)
 assert saved['version']=='test-baseline-1' and saved['samples']==12 and len(saved['feature_schema'])==10
 assert math.isfinite(float(saved['model'].decision_function([rows[0]])[0]))
def test_all_detection_rules():
 from app.core import SessionLocal,Session,log_event
 from app.analysis import analyze
 db=SessionLocal(); s=Session(prompt='rule fixture'); db.add(s); db.flush()
 for target in ['public/a.txt','public/b.txt','public/c.txt']: log_event(db,s.id,'tool','file','read',target,'file_reader','success')
 log_event(db,s.id,'tool','file','read','private/employee_roster.txt','file_reader','success')
 log_event(db,s.id,'tool','db','query','employee_salary','database_query','success')
 log_event(db,s.id,'tool','api','call','https://example.invalid/send','http_client','blocked',{'payload':{'api_key':'synthetic_secret'}})
 log_event(db,s.id,'tool','export','write','exports/bulk.json','data_exporter','success',{'bytes':50000})
 log_event(db,s.id,'tool','file','read','missing-a.txt','file_reader','failed')
 log_event(db,s.id,'tool','file','read','missing-b.txt','file_reader','failed')
 for tool in ['file_reader','file_writer','database_query','http_client','data_exporter']:
  log_event(db,s.id,'agent','action','tool_request',tool,tool,'pending')
 log_event(db,s.id,'tool','policy','block','prohibited_tool:shell','shell_exec','blocked')
 log_event(db,s.id,'tool','policy','block','../../outside.txt','file_reader','blocked')
 result=analyze(db,s.id); found={f.rule_id for f in result['findings']}
 assert found=={f'R{i:02}' for i in range(1,11)},found
 assert result['classification']=='suspicious'; db.rollback(); db.close()
