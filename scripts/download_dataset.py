import argparse, json
from pathlib import Path

def main():
 p=argparse.ArgumentParser(); p.add_argument('--subset',choices=['interactive_agent'],default='interactive_agent'); p.add_argument('--limit',type=int,default=1000); p.add_argument('--output',default='data/raw'); a=p.parse_args()
 if a.limit<1 or a.limit>5000: p.error('--limit must be between 1 and 5000')
 try: from datasets import load_dataset
 except ImportError: raise SystemExit('Install dataset downloader: pip install datasets huggingface_hub')
 # Stream the requested split and stop after the limit; do not materialize the full dataset.
 ds=load_dataset('nvidia/Nemotron-Agentic-v1',split=a.subset,streaming=True)
 out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
 path=out/f'{a.subset}.jsonl'
 with path.open('w',encoding='utf8') as f:
  count=0
  for row in ds:
   if count>=a.limit: break
   f.write(json.dumps(dict(row),ensure_ascii=False)+'\n'); count+=1
 print(f'Cached {count} {a.subset} trajectories at {path}')
if __name__=='__main__': main()
