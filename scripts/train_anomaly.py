"""Fit and register a versioned Isolation Forest from prepared agent trajectories."""
import argparse,json,sys
from pathlib import Path
import joblib
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
from app.features import trajectory_features,FEATURE_SCHEMA
from app.core import Base,engine,SessionLocal,MLModel

def train_features(rows,artifact_path,version):
 if len(rows)<10: raise ValueError(f'Need at least 10 valid trajectories to train; found {len(rows)}.')
 model=make_pipeline(StandardScaler(),IsolationForest(n_estimators=200,contamination='auto',random_state=42))
 model.fit(rows)
 artifact=Path(artifact_path); artifact.parent.mkdir(parents=True,exist_ok=True)
 payload={'version':version,'feature_schema':FEATURE_SCHEMA,'model':model,'samples':len(rows),'source':'NVIDIA Nemotron-Agentic-v1/interactive_agent'}
 joblib.dump(payload,artifact)
 return payload,artifact

def main():
 p=argparse.ArgumentParser(); p.add_argument('--input',default='data/processed/interactive_agent.jsonl'); p.add_argument('--output',default='models/isolation_forest.joblib'); p.add_argument('--version',default='nemotron-interactive-agent-v1'); a=p.parse_args()
 src=Path(a.input)
 if not src.exists(): raise SystemExit(f'Prepared sample not found: {src}. Run dataset download and prepare first.')
 rows=[]
 with src.open(encoding='utf-8') as f:
  for line in f:
   try: row=json.loads(line)
   except json.JSONDecodeError: continue
   if isinstance(row,dict): rows.append(trajectory_features(row))
 try: payload,artifact=train_features(rows,a.output,a.version)
 except ValueError as exc: raise SystemExit(str(exc))
 Base.metadata.create_all(engine); db=SessionLocal()
 try:
  db.add(MLModel(algorithm='IsolationForest',version=a.version,feature_schema=FEATURE_SCHEMA,parameters={'n_estimators':200,'contamination':'auto','random_state':42,'scaler':'StandardScaler'},metrics={'training_samples':len(rows)},artifact_path=str(artifact)))
  db.commit()
 finally: db.close()
 print(f'Trained {a.version} on {payload["samples"]} trajectories; artifact: {artifact}')
if __name__=='__main__': main()
