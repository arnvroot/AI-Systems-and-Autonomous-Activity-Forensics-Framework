import argparse,json
from pathlib import Path
from datetime import datetime,timezone

def normalize(row):
 messages=[]
 for m in row.get('messages',[]) or []:
  if not isinstance(m,dict): continue
  # Exclude private/hidden reasoning fields from investigator-facing imported content.
  messages.append({k:m[k] for k in ('role','content','tool_calls','name','tool_call_id') if k in m})
 return {'uuid':str(row.get('uuid','')),'messages':messages,'tools':row.get('tools',[]),'license':row.get('license','CC BY 4.0'),'used_in':row.get('used_in'),'subset':'interactive_agent','transform_version':'1.0','imported_at_utc':datetime.now(timezone.utc).isoformat()}
def prepare(input_dir,output_dir,limit=5000):
 if limit<1 or limit>5000: raise ValueError('limit must be between 1 and 5000')
 files=sorted(Path(input_dir).glob('*.jsonl'))
 if not files: raise FileNotFoundError(f'No JSONL files in {input_dir}; run scripts/download_dataset.py first')
 output=Path(output_dir); output.mkdir(parents=True,exist_ok=True); count=0
 with (output/'interactive_agent.jsonl').open('w',encoding='utf8') as dst:
  for src in files:
   if count>=limit: break
   with src.open(encoding='utf8') as source:
    for line in source:
     if count>=limit: break
     try: row=json.loads(line)
     except json.JSONDecodeError: continue
     if row.get('uuid') is None or not isinstance(row.get('messages'),list): continue
     dst.write(json.dumps(normalize(row),ensure_ascii=False)+'\n'); count+=1
 return count,output/'interactive_agent.jsonl'
def main():
 p=argparse.ArgumentParser(); p.add_argument('--input',default='data/raw'); p.add_argument('--output',default='data/processed'); p.add_argument('--limit',type=int,default=5000); a=p.parse_args()
 if a.limit<1 or a.limit>5000: p.error('--limit must be between 1 and 5000')
 try: count,path=prepare(a.input,a.output,a.limit)
 except (ValueError,FileNotFoundError) as exc: raise SystemExit(str(exc))
 print(f'Prepared {count} trajectories at {path}')
if __name__=='__main__': main()
