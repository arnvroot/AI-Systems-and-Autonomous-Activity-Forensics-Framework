"""Stable shared feature extraction for live sessions and public trajectories."""
import json
from .core import safe_int

FEATURE_SCHEMA=['event_count','tool_call_count','tool_diversity','failed_action_count','external_call_count','sensitive_access_count','data_volume','action_rate','sequence_complexity','unusual_time_gap']
SENSITIVE_TERMS=('salary','credential','secret','employee_private','employees_private','restricted')
EXTERNAL_TERMS=('http','api','web','browser','request','fetch')
FAILURE_TERMS=('error','failed','failure','not found','denied','blocked','exception')

def _message_text(value):
    if isinstance(value,str): return value
    try: return json.dumps(value,ensure_ascii=False,default=str)
    except Exception: return str(value)

def trajectory_features(row):
    messages=row.get('messages') or []
    calls=[]; tool_results=[]; external=0; failed=0; sensitive=0; volume=0
    for message in messages:
        if not isinstance(message,dict): continue
        role=str(message.get('role','')).lower()
        text=_message_text(message.get('content',''))
        if role=='tool' or message.get('name'):
            tool_name=str(message.get('name') or 'tool').lower(); tool_results.append(tool_name)
            volume+=len(text.encode('utf-8'))
            if any(word in text.lower() for word in FAILURE_TERMS): failed+=1
            if any(word in text.lower() for word in SENSITIVE_TERMS): sensitive+=1
            if any(word in tool_name for word in EXTERNAL_TERMS): external+=1
        tool_calls=message.get('tool_calls') or []
        if isinstance(tool_calls,dict): tool_calls=[tool_calls]
        for call in tool_calls:
            if not isinstance(call,dict): continue
            fn=call.get('function',call)
            name=str(fn.get('name','tool')).lower() if isinstance(fn,dict) else 'tool'
            calls.append(name)
            if any(word in name for word in EXTERNAL_TERMS): external+=1
            args=fn.get('arguments',{}) if isinstance(fn,dict) else {}
            args_text=_message_text(args)
            if any(word in args_text.lower() for word in SENSITIVE_TERMS): sensitive+=1
            volume+=len(args_text.encode('utf-8'))
    sequence=calls+tool_results
    transitions={(sequence[i-1],sequence[i]) for i in range(1,len(sequence))}
    count=len(messages)
    return [count,len(calls),len(set(calls or tool_results)),failed,external,sensitive,volume,(len(calls)/max(count,1)),len(transitions),0]

def event_features(events):
    events=sorted(events,key=lambda e:e.sequence_no)
    tool_events=[e for e in events if e.action=='tool_request' or (e.actor=='tool' and e.tool_name)]
    tool_names=[e.tool_name for e in tool_events if e.tool_name]
    failed=sum(e.status in ('failed','blocked') for e in events)
    external=sum(e.event_type=='api' for e in events)
    sensitive=sum(any(t in (e.target or '').lower() for t in SENSITIVE_TERMS) for e in events)
    data_volume=sum(safe_int((e.metadata_json or {}).get('bytes',0)) for e in events)
    times=[]
    for e in events:
        ts=e.timestamp_utc
        if ts is not None: times.append(ts.timestamp())
    gaps=[times[i]-times[i-1] for i in range(1,len(times)) if times[i]>=times[i-1]]
    unusual_gap=0
    if len(gaps)>=2:
        mean=sum(gaps)/len(gaps); unusual_gap=int(mean>0 and max(gaps)>max(10,mean*4))
    transitions={(tool_names[i-1],tool_names[i]) for i in range(1,len(tool_names))}
    duration=max((times[-1]-times[0]) if len(times)>1 else 0,1)
    return [len(events),len(tool_events),len(set(tool_names)),failed,external,sensitive,data_volume,len(tool_events)/duration,len(transitions),unusual_gap]
