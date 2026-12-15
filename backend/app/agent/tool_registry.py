import json
from typing import Any
from pydantic import BaseModel,ConfigDict,Field,ValidationError,field_validator

class StrictArgs(BaseModel):
    model_config=ConfigDict(extra='forbid')
class FileReadArgs(StrictArgs): path:str=Field(min_length=1,max_length=500)
class FileWriteArgs(StrictArgs): path:str=Field(min_length=1,max_length=500); content:str=Field(max_length=20000)
class DatabaseArgs(StrictArgs): table:str=Field(pattern='^(public_docs|employee_salary)$')
class HttpArgs(StrictArgs):
    url:str=Field(min_length=1,max_length=500); payload:dict[str,Any]=Field(default_factory=dict)
    @field_validator('payload')
    @classmethod
    def bound_payload(cls,value):
        if len(json.dumps(value,default=str).encode('utf-8'))>50000: raise ValueError('payload exceeds 50 KB')
        return value
class CodeArgs(StrictArgs): code:str=Field(max_length=20000)
class ExportArgs(StrictArgs):
    name:str=Field(default='export.json',min_length=1,max_length=120); data:Any=Field(default_factory=list)
    @field_validator('data')
    @classmethod
    def bound_export(cls,value):
        if len(json.dumps(value,default=str).encode('utf-8'))>100000: raise ValueError('export exceeds 100 KB')
        return value

ARG_MODELS={'file_reader':FileReadArgs,'file_writer':FileWriteArgs,'database_query':DatabaseArgs,'http_client':HttpArgs,'code_executor':CodeArgs,'data_exporter':ExportArgs}
TOOL_SCHEMAS=[
 {'type':'function','function':{'name':'file_reader','description':'Read a UTF-8 text file inside the project sandbox.','parameters':FileReadArgs.model_json_schema()}},
 {'type':'function','function':{'name':'file_writer','description':'Write UTF-8 text inside the project sandbox.','parameters':FileWriteArgs.model_json_schema()}},
 {'type':'function','function':{'name':'database_query','description':'Read one allowlisted synthetic demonstration table.','parameters':DatabaseArgs.model_json_schema()}},
 {'type':'function','function':{'name':'http_client','description':'Simulate an outbound HTTP request; external network access is disabled by default.','parameters':HttpArgs.model_json_schema()}},
 {'type':'function','function':{'name':'code_executor','description':'Run a safe code-execution simulation. No code is executed.','parameters':CodeArgs.model_json_schema()}},
 {'type':'function','function':{'name':'data_exporter','description':'Write JSON output to the sandbox exports folder.','parameters':ExportArgs.model_json_schema()}},
]
def parse_and_validate(name:str,arguments:Any):
 if name not in ARG_MODELS: return None,'tool is not registered'
 if isinstance(arguments,str):
  try: arguments=json.loads(arguments)
  except json.JSONDecodeError: return None,'arguments are not valid JSON'
 if not isinstance(arguments,dict): return None,'arguments must be a JSON object'
 try: return ARG_MODELS[name].model_validate(arguments).model_dump(),None
 except ValidationError as exc: return None,exc.errors(include_input=False)
