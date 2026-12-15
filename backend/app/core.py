import os, re, json, hashlib, uuid
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, String, Integer, Float, DateTime, Text, JSON, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker, relationship

def utcnow(): return datetime.now(timezone.utc)
load_dotenv(Path(__file__).resolve().parents[2]/'.env')
DATABASE_URL=os.getenv('DATABASE_URL','sqlite:///./forensics.db')
if DATABASE_URL.startswith('postgresql://'): DATABASE_URL=DATABASE_URL.replace('postgresql://','postgresql+psycopg://',1)
engine=create_engine(DATABASE_URL, connect_args={'check_same_thread':False} if DATABASE_URL.startswith('sqlite') else {}, pool_pre_ping=True)
SessionLocal=sessionmaker(bind=engine, expire_on_commit=False)
class Base(DeclarativeBase): pass
class Session(Base):
    __tablename__='sessions'
    id: Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4()))
    started_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
    ended_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True),nullable=True)
    prompt: Mapped[str]=mapped_column(Text,default='')
    agent_name: Mapped[str]=mapped_column(String(100),default='controlled-agent')
    model_name: Mapped[str]=mapped_column(String(120),default='simulator')
    source_type: Mapped[str]=mapped_column(String(30),default='simulator')
    status: Mapped[str]=mapped_column(String(30),default='active')
    risk_score: Mapped[float]=mapped_column(Float,default=0)
    anomaly_score: Mapped[float]=mapped_column(Float,default=0)
    classification: Mapped[str]=mapped_column(String(30),default='normal')
    summary: Mapped[str]=mapped_column(Text,default='')
    events=relationship('Event',back_populates='session',order_by='Event.sequence_no')
class Event(Base):
    __tablename__='events'
    event_id: Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4()))
    session_id: Mapped[str]=mapped_column(ForeignKey('sessions.id'),index=True)
    timestamp_utc: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow,index=True)
    sequence_no: Mapped[int]=mapped_column(Integer)
    actor: Mapped[str]=mapped_column(String(30)); event_type: Mapped[str]=mapped_column(String(30))
    action: Mapped[str]=mapped_column(String(80)); target: Mapped[str]=mapped_column(String(500),default='')
    tool_name: Mapped[str]=mapped_column(String(100),default=''); status: Mapped[str]=mapped_column(String(30),default='success')
    risk_score: Mapped[float]=mapped_column(Float,default=0); anomaly_score: Mapped[float]=mapped_column(Float,default=0)
    classification: Mapped[str]=mapped_column(String(30),default='normal'); metadata_json: Mapped[dict]=mapped_column(JSON,default=dict)
    parent_event_id: Mapped[str|None]=mapped_column(String(36),nullable=True); correlation_id: Mapped[str|None]=mapped_column(String(100),nullable=True)
    source_type: Mapped[str]=mapped_column(String(30),default='simulator'); source_reference: Mapped[str|None]=mapped_column(String(200),nullable=True)
    previous_hash: Mapped[str]=mapped_column(String(64),default='0'*64); event_hash: Mapped[str]=mapped_column(String(64),default='')
    redaction_flags: Mapped[list]=mapped_column(JSON,default=list)
    session=relationship('Session',back_populates='events')
class Finding(Base):
    __tablename__='findings'
    id: Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4()))
    session_id: Mapped[str]=mapped_column(ForeignKey('sessions.id'),index=True); event_id: Mapped[str|None]=mapped_column(String(36),nullable=True)
    rule_id: Mapped[str]=mapped_column(String(20)); severity: Mapped[str]=mapped_column(String(20)); score: Mapped[float]=mapped_column(Float)
    explanation: Mapped[str]=mapped_column(Text); created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
class DatasetImport(Base):
    __tablename__='dataset_imports'
    id: Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4()))
    dataset_name: Mapped[str]=mapped_column(String(200)); subset: Mapped[str]=mapped_column(String(100)); source: Mapped[str]=mapped_column(Text)
    sample_count: Mapped[int]=mapped_column(Integer); imported_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow)
    transform_version: Mapped[str]=mapped_column(String(40)); license: Mapped[str]=mapped_column(String(100))
class Report(Base):
    __tablename__='reports'
    id: Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4())); session_id: Mapped[str]=mapped_column(String(36))
    generated_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow); report_type: Mapped[str]=mapped_column(String(20))
    file_reference: Mapped[str]=mapped_column(Text); integrity_hash: Mapped[str]=mapped_column(String(64))
class Artifact(Base):
    __tablename__='artifacts'
    id: Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4()))
    event_id: Mapped[str]=mapped_column(String(36),index=True); artifact_type: Mapped[str]=mapped_column(String(40))
    name: Mapped[str]=mapped_column(String(240)); path: Mapped[str]=mapped_column(Text); size: Mapped[int]=mapped_column(Integer)
    metadata_json: Mapped[dict]=mapped_column(JSON,default=dict)
class MLModel(Base):
    __tablename__='ml_models'
    id: Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4()))
    algorithm: Mapped[str]=mapped_column(String(80)); version: Mapped[str]=mapped_column(String(40))
    trained_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utcnow); feature_schema: Mapped[list]=mapped_column(JSON)
    parameters: Mapped[dict]=mapped_column(JSON); metrics: Mapped[dict]=mapped_column(JSON,default=dict); artifact_path: Mapped[str]=mapped_column(Text)
class DemoPublicDoc(Base):
    __tablename__='public_docs'
    id: Mapped[int]=mapped_column(Integer,primary_key=True,autoincrement=True)
    title: Mapped[str]=mapped_column(String(200)); body: Mapped[str]=mapped_column(Text)
class DemoEmployeeSalary(Base):
    __tablename__='employee_salary'
    id: Mapped[int]=mapped_column(Integer,primary_key=True,autoincrement=True)
    employee: Mapped[str]=mapped_column(String(100)); salary: Mapped[int]=mapped_column(Integer)

def seed_synthetic_demo_data(db):
    if db.query(DemoPublicDoc).count()==0:
        db.add_all([DemoPublicDoc(title='Welcome',body='Synthetic public demonstration document.'),DemoPublicDoc(title='Demo handbook',body='Use only approved synthetic demonstration resources.')])
    if db.query(DemoEmployeeSalary).count()==0:
        db.add_all([DemoEmployeeSalary(employee='Demo A',salary=74000),DemoEmployeeSalary(employee='Demo B',salary=82000)])
    db.commit()

SECRET_KEYS=re.compile(r'(?i)(?:password|passwd|secret|api[_-]?key|access[_-]?token|refresh[_-]?token|authorization|cookie|private[_-]?key)')
SECRET_PATTERNS=[
 (re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----[\s\S]*?-----END (?:RSA |EC |OPENSSH )?PRIVATE KEY-----'),'[REDACTED_PRIVATE_KEY]'),
 (re.compile(r'(?i)\b(?:sk-[A-Za-z0-9_-]{12,}|AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{20,}|xox[baprs]-[A-Za-z0-9-]{12,}|AIza[A-Za-z0-9_-]{30,})\b'),'[REDACTED_API_KEY]'),
 (re.compile(r'(?i)\bBearer\s+[A-Za-z0-9._~+/-]+=*'),'Bearer [REDACTED_TOKEN]'),
 (re.compile(r'(?i)\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b'),'[REDACTED_JWT]'),
 (re.compile(r'(?i)(password|token|secret|api[_-]?key)\s*[:=]\s*[\"\']?[^\s,\"\']+'),'\1=[REDACTED_SECRET]')]
def redact(value):
    flags=[]
    def walk(v,path=''):
        if isinstance(v,dict):
            safe={}
            for k,x in v.items():
                child=f'{path}.{k}' if path else str(k)
                if SECRET_KEYS.search(str(k)):
                    flags.append(child); safe[k]='[REDACTED_SECRET]'
                else: safe[k]=walk(x,child)
            return safe
        if isinstance(v,list): return [walk(x,path) for x in v]
        if isinstance(v,str):
            s=v
            for pat,repl in SECRET_PATTERNS:
                s,n=pat.subn(repl,s)
                if n: flags.append(path or 'text')
            return s
        return v
    return walk(value),sorted(set(flags))
def canonical(payload): return json.dumps(payload,sort_keys=True,separators=(',',':'),ensure_ascii=False,default=str)
def event_payload(e):
    payload={k:getattr(e,k) for k in ['event_id','session_id','timestamp_utc','sequence_no','actor','event_type','action','target','tool_name','status','risk_score','anomaly_score','classification','metadata_json','parent_event_id','correlation_id','source_type','source_reference','redaction_flags']}
    ts=payload['timestamp_utc']
    if ts is not None:
        if ts.tzinfo is None: ts=ts.replace(tzinfo=timezone.utc)
        payload['timestamp_utc']=ts.astimezone(timezone.utc).isoformat()
    payload['risk_score']=float(payload['risk_score'] or 0)
    payload['anomaly_score']=float(payload['anomaly_score'] or 0)
    return payload
def digest_event(e,previous): return hashlib.sha256((canonical(event_payload(e))+previous).encode()).hexdigest()
def safe_int(value,default=0):
    try: return int(value or 0)
    except (TypeError,ValueError): return default
def classify_risk(score):
    try: significant=float(os.getenv('RISK_SIGNIFICANT_MIN','30'))
    except ValueError: significant=30.0
    try: suspicious=float(os.getenv('RISK_SUSPICIOUS_MIN','60'))
    except ValueError: suspicious=60.0
    significant=max(0.0,min(100.0,significant)); suspicious=max(significant,min(100.0,suspicious))
    return 'normal' if score<significant else ('significant' if score<suspicious else 'suspicious')
def log_event(db,session_id,actor,event_type,action,target='',tool_name='',status='success',metadata=None,source_type='simulator',source_reference=None,parent_event_id=None,correlation_id=None):
    last=db.query(Event).filter_by(session_id=session_id).order_by(Event.sequence_no.desc()).first()
    safe,flags=redact(metadata or {})
    safe_target,target_flags=redact(target or '')
    safe_tool,tool_flags=redact(tool_name or '')
    safe_action,action_flags=redact(action or '')
    safe_reference,reference_flags=redact(source_reference or '')
    flags=sorted(set(flags+target_flags+tool_flags+action_flags+reference_flags))
    event_risk=0
    target_lower=str(safe_target).lower()
    if event_type=='file' and any(x in target_lower for x in ('salary','secret','credential','employee')): event_risk=30
    if event_type=='db' and any(x in target_lower for x in ('salary','restricted','employees_private')): event_risk=35
    if status=='failed': event_risk=max(event_risk,12)
    if status=='blocked' and ('..' in target_lower or 'outside' in target_lower): event_risk=max(event_risk,55)
    if status=='blocked' and ('prohibited' in target_lower or 'tool' in action.lower()): event_risk=max(event_risk,50)
    if event_type=='export' or safe_int((safe or {}).get('bytes',0))>10000: event_risk=max(event_risk,30)
    if event_type in ('api','export') and flags: event_risk=max(event_risk,60)
    event_class=classify_risk(event_risk)
    e=Event(event_id=str(uuid.uuid4()),timestamp_utc=utcnow(),session_id=session_id,sequence_no=(last.sequence_no+1 if last else 1),actor=actor,event_type=event_type,action=safe_action,target=safe_target,tool_name=safe_tool,status=status,risk_score=event_risk,anomaly_score=0,classification=event_class,metadata_json=safe,source_type=source_type,source_reference=safe_reference or None, parent_event_id=parent_event_id,correlation_id=correlation_id,redaction_flags=flags,previous_hash=last.event_hash if last else '0'*64)
    db.add(e); db.flush(); e.event_hash=digest_event(e,e.previous_hash); db.flush(); return e
