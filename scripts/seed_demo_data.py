"""Idempotently seed only synthetic, controlled database resources."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from app.core import Base,engine,SessionLocal,seed_synthetic_demo_data

def main():
 Base.metadata.create_all(engine)
 with SessionLocal() as db: seed_synthetic_demo_data(db)
 print('Seeded synthetic public_docs and employee_salary tables.')
if __name__=='__main__': main()
