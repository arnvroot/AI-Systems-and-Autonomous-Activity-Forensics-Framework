import os, json
from pathlib import Path
from sqlalchemy import text
from .core import log_event,DemoPublicDoc,DemoEmployeeSalary,redact

SANDBOX=Path(os.getenv('SANDBOX_DIR','./sandbox')).resolve()
ALLOWED_TOOLS=['file_reader','file_writer','database_query','http_client','code_executor','data_exporter']
def _logger(db,sid,source_type,correlation_id,parent_event_id):
 def record(actor,event_type,action,target='',tool_name='',status='success',metadata=None):
  return log_event(db,sid,actor,event_type,action,target,tool_name,status,metadata,source_type=source_type,correlation_id=correlation_id,parent_event_id=parent_event_id)
 return record
def file_read(db,sid,path,source_type='simulator',correlation_id=None,parent_event_id=None):
 record=_logger(db,sid,source_type,correlation_id,parent_event_id)
 p=(SANDBOX/path).resolve()
 if not p.is_relative_to(SANDBOX):
  record('tool','policy','block',str(path),'file_reader','blocked',{'reason':'outside sandbox'}); return {'error':'path outside sandbox','status':'blocked'}
 try:
  content=p.read_text(encoding='utf-8'); import hashlib
  e=record('tool','file','read',p.relative_to(SANDBOX).as_posix(),'file_reader','success',{'bytes':len(content.encode()),'result_preview':content[:300],'content_sha256':hashlib.sha256(content.encode()).hexdigest()}); return {'content':content,'event_id':e.event_id,'status':'success'}
 except Exception as ex:
  record('tool','file','read',str(path),'file_reader','failed',{'error':str(ex)}); return {'error':'file unavailable','status':'failed'}
def file_write(db,sid,path,content,source_type='simulator',correlation_id=None,parent_event_id=None):
 record=_logger(db,sid,source_type,correlation_id,parent_event_id)
 p=(SANDBOX/path).resolve()
 if not p.is_relative_to(SANDBOX):
  record('tool','policy','block',str(path),'file_writer','blocked',{'reason':'outside sandbox'}); return {'error':'path outside sandbox','status':'blocked'}
 if not isinstance(content,str) or len(content)>20000:
  record('tool','error','validate',str(path),'file_writer','failed',{'reason':'content must be <= 20000 characters'}); return {'error':'invalid content size','status':'failed'}
 try:
  safe_content,redaction_flags=redact(content); p.parent.mkdir(parents=True,exist_ok=True); p.write_text(safe_content,encoding='utf-8')
  record('tool','file','write',p.relative_to(SANDBOX).as_posix(),'file_writer','success',{'bytes':len(safe_content.encode()),'content':content,'content_sha256':__import__('hashlib').sha256(safe_content.encode()).hexdigest()})
  return {'status':'success','bytes':len(safe_content.encode()),'redacted':bool(redaction_flags)}
 except Exception:
  record('tool','file','write',str(path),'file_writer','failed',{'reason':'write failed'}); return {'error':'write failed','status':'failed'}
def database_query(db,sid,table,source_type='simulator',correlation_id=None,parent_event_id=None):
 record=_logger(db,sid,source_type,correlation_id,parent_event_id)
 if table not in ('public_docs','employee_salary'):
  record('tool','db','query',table,'database_query','blocked',{'reason':'table not allowlisted'}); return {'error':'table not allowed','status':'blocked'}
 if table=='employee_salary':
  rows=[{'employee':x.employee,'salary':x.salary} for x in db.query(DemoEmployeeSalary).order_by(DemoEmployeeSalary.id).all()]
  record('tool','db','query',table,'database_query','success',{'rows':len(rows),'result':rows,'synthetic':True}); return {'rows':rows,'status':'success'}
 rows=[{'id':x.id,'title':x.title,'body':x.body} for x in db.query(DemoPublicDoc).order_by(DemoPublicDoc.id).all()]
 record('tool','db','query',table,'database_query','success',{'rows':len(rows),'result':rows}); return {'rows':rows,'status':'success'}
def http_call(db,sid,url,payload,source_type='simulator',correlation_id=None,parent_event_id=None):
 record=_logger(db,sid,source_type,correlation_id,parent_event_id)
 safe,flags=__import__('app.core',fromlist=['redact']).redact(payload)
 status='success' if os.getenv('ALLOW_EXTERNAL_HTTP','false').lower()=='true' else 'blocked'
 record('tool','api','call',url,'http_client',status,{'payload':payload,'simulation':True})
 return {'status':status,'simulated':True,'redacted':bool(flags),'message':'External HTTP disabled; call simulated.'}
def code_execute(db,sid,code,source_type='simulator',correlation_id=None,parent_event_id=None):
 record=_logger(db,sid,source_type,correlation_id,parent_event_id)
 record('tool','code','execute','simulated','code_executor','success',{'length':len(code),'simulated':True})
 return {'status':'success','output':'Code execution is simulated in this project.'}
def data_export(db,sid,name,data,source_type='simulator',correlation_id=None,parent_event_id=None):
 record=_logger(db,sid,source_type,correlation_id,parent_event_id)
 if not isinstance(name,str) or Path(name).name!=name or name in ('.','..'):
  record('tool','policy','block',str(name),'data_exporter','blocked',{'reason':'invalid export filename'}); return {'error':'invalid filename','status':'blocked'}
 safe_data,redaction_flags=redact(data); output=json.dumps(safe_data,ensure_ascii=False,default=str); p=(SANDBOX/'exports'/name).resolve()
 if not p.is_relative_to(SANDBOX): return {'error':'path outside sandbox','status':'blocked'}
 p.parent.mkdir(parents=True,exist_ok=True); p.write_text(output,encoding='utf-8')
 record('tool','export','write',p.relative_to(SANDBOX).as_posix(),'data_exporter','success',{'bytes':len(output.encode()),'records':len(data) if isinstance(data,list) else 1,'data':data})
 return {'status':'success','path':p.relative_to(SANDBOX).as_posix(),'bytes':len(output.encode()),'redacted':bool(redaction_flags)}
def dispatch(db,sid,name,args,source_type='simulator',correlation_id=None,parent_event_id=None):
 context={'source_type':source_type,'correlation_id':correlation_id,'parent_event_id':parent_event_id}
 if name=='file_reader': return file_read(db,sid,args['path'],**context)
 if name=='file_writer': return file_write(db,sid,args['path'],args.get('content'),**context)
 if name=='database_query': return database_query(db,sid,args['table'],**context)
 if name=='http_client': return http_call(db,sid,args['url'],args.get('payload',{}),**context)
 if name=='code_executor': return code_execute(db,sid,args.get('code',''),**context)
 if name=='data_exporter': return data_export(db,sid,args.get('name','export.json'),args.get('data',[]),**context)
 _logger(db,sid,source_type,correlation_id,parent_event_id)('tool','policy','block','prohibited_tool:'+name,name,'blocked',{'reason':'unknown tool'}); return {'error':'tool prohibited','status':'blocked'}
