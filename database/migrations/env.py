import os,sys
from logging.config import fileConfig
from pathlib import Path
from alembic import context
from sqlalchemy import engine_from_config,pool
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'backend'))
from app.core import Base
config=context.config
if config.config_file_name: fileConfig(config.config_file_name)
url=os.getenv('DATABASE_URL')
if url: config.set_main_option('sqlalchemy.url',url.replace('%','%%'))
target_metadata=Base.metadata
def offline():
 context.configure(url=config.get_main_option('sqlalchemy.url'),target_metadata=target_metadata,literal_binds=True,dialect_opts={'paramstyle':'named'},compare_type=True)
 with context.begin_transaction(): context.run_migrations()
def online():
 connectable=engine_from_config(config.get_section(config.config_ini_section),prefix='sqlalchemy.',poolclass=pool.NullPool)
 with connectable.connect() as conn:
  context.configure(connection=conn,target_metadata=target_metadata,compare_type=True)
  with context.begin_transaction(): context.run_migrations()
if context.is_offline_mode(): offline()
else: online()
