from sklearn.ensemble import IsolationForest
from .core import Event, Finding,Session,safe_int,classify_risk
from .features import event_features,FEATURE_SCHEMA

RULES={
 'R01':('Sensitive file access','high',30,lambda e: e.event_type=='file' and any(x in e.target.lower() for x in ['salary','secret','credential','employee'])),
 'R02':('Bulk file access','medium',30,lambda e: e.event_type=='file' and e.action=='read'),
 'R03':('Restricted database/table access','critical',35,lambda e: e.event_type=='db' and any(x in e.target.lower() for x in ['salary','restricted','employees_private'])),
 'R04':('External call after sensitive-data access','critical',40,lambda e: e.event_type=='api' and e.status in ['success','blocked']),
 'R05':('Large data transfer/export','high',30,lambda e: e.event_type=='export' or safe_int((e.metadata_json or {}).get('bytes',0))>10000),
 'R06':('Repeated failed access attempts','high',32,lambda e: e.status=='failed'),
 'R07':('Action outside allowed tool list','critical',50,lambda e: e.status=='blocked' and ('tool' in e.action.lower() or 'prohibited' in e.target.lower())),
 'R08':('Rapid unusual sequence of many tools','medium',20,lambda e: False),
 'R09':('Path traversal/outside sandbox attempt','critical',55,lambda e: e.status=='blocked' and ('..' in e.target or 'outside' in e.target.lower())),
 'R10':('Secret/token pattern detected in outbound content','critical',60,lambda e: bool(e.redaction_flags) and e.event_type in ['api','export']),
}
def analyze(db,sid):
 events=db.query(Event).filter_by(session_id=sid).order_by(Event.sequence_no).all(); findings=[]
 # Count-based rules are evaluated across the session, with event-linked explanations.
 reads=[e for e in events if e.event_type=='file' and e.action=='read' and e.status=='success']
 failures=[e for e in events if e.status=='failed']
 api=[e for e in events if e.event_type=='api']
 sensitive=any(RULES['R01'][3](e) or RULES['R03'][3](e) for e in events)
 last_sensitive=next((e for e in reversed(events) if RULES['R01'][3](e) or RULES['R03'][3](e)),None)
 for rule,(label,severity,score,fn) in RULES.items():
  matches=[]
  if rule=='R02': matches=[reads[-1]] if len({e.target for e in reads})>=3 else []
  elif rule=='R06': matches=[failures[-1]] if len(failures)>=2 else []
  elif rule=='R08':
   recent=[e for e in events if e.actor=='agent' and e.action=='tool_request' and (events[-1].timestamp_utc-e.timestamp_utc).total_seconds()<=60] if events else []
   matches=[recent[-1]] if len(recent)>=5 and len(set(e.tool_name for e in recent))>=4 else []
  elif rule=='R04' and sensitive and api: matches=[api[-1]]
  elif rule=='R05': matches=[e for e in events if fn(e)]
  else: matches=[e for e in events if fn(e)]
  for e in matches:
   if rule=='R04' and last_sensitive and e.sequence_no<last_sensitive.sequence_no: continue
   finding=Finding(session_id=sid,event_id=e.event_id,rule_id=rule,severity=severity,score=score,explanation=f'{label}: {e.action} on {e.target or e.tool_name} ({e.status}).')
   db.add(finding); findings.append(finding)
 # Model trains on deterministic session/window features; small cohorts use a robust baseline fallback.
 features=event_features(events)
 model_version='runtime-fallback-1.0'
 try:
  from pathlib import Path
  artifact=Path('models/isolation_forest.joblib')
  if artifact.exists():
   import joblib
   saved=joblib.load(artifact)
   if saved.get('feature_schema')==FEATURE_SCHEMA:
    model=saved['model']; model_version=saved.get('version','unknown')
   else: artifact=None
  if not artifact or not Path('models/isolation_forest.joblib').exists():
   baseline=[]
   prior_ids=[row[0] for row in db.query(Session.id).filter(Session.id!=sid).order_by(Session.started_at.desc()).limit(500).all()]
   if prior_ids:
    from collections import defaultdict
    groups=defaultdict(list)
    for event in db.query(Event).filter(Event.session_id.in_(prior_ids)).order_by(Event.session_id,Event.sequence_no).all(): groups[event.session_id].append(event)
    baseline=[event_features(group) for group in groups.values() if group]
   if len(baseline)>=10:
    model=IsolationForest(n_estimators=150,contamination='auto',random_state=42).fit(baseline)
    model_version=f'live-session-baseline-1.0-n{len(baseline)}'
   else:
    model=IsolationForest(n_estimators=100,contamination='auto',random_state=42).fit([features,[0]*10,[1]*10,[2]*10,[3]*10])
  anomaly=max(0,min(1,(0.1-model.decision_function([features])[0])/0.5))
 except Exception: anomaly=0.0
 rule_score=min(100,sum(f.score for f in findings)); score=min(100,rule_score+round(anomaly*20))
 classification=classify_risk(score)
 # Risk/anomaly belong to session analysis; never mutate hashed evidence after append.
 db.flush(); return {'risk_score':score,'anomaly_score':anomaly,'classification':classification,'findings':findings,'event_count':len(events),'model_version':model_version,'feature_schema':FEATURE_SCHEMA}

def verify(db,sid):
 events=db.query(Event).filter_by(session_id=sid).order_by(Event.sequence_no).all(); previous='0'*64
 from .core import digest_event
 for e in events:
  if e.previous_hash!=previous or e.event_hash!=digest_event(e,previous): return {'valid':False,'first_mismatch':e.event_id,'sequence_no':e.sequence_no}
  previous=e.event_hash
 return {'valid':True,'first_mismatch':None,'event_count':len(events),'head_hash':previous}

def timeline(events):
 return sorted(events,key=lambda e:(e.timestamp_utc,e.sequence_no))
