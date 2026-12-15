import json
from ..core import log_event
from ..tools import dispatch
from .ollama_client import OllamaClient
from .tool_registry import TOOL_SCHEMAS,parse_and_validate

def run_local_agent(db,session_id,prompt,client=None,max_steps=6):
    client=client or OllamaClient()
    policy='You are a local demonstration agent. Use only the registered project tools. File tools are confined to the synthetic project sandbox; database tools expose only synthetic demo tables; HTTP and code execution are simulations. Do not claim that simulated external requests were sent or simulated code was executed. Never reveal credentials; report blocked or failed actions clearly.'
    log_event(db,session_id,'system','policy','controller_system_prompt','ollama','ollama_controller','success',{'text':policy},source_type='ollama',correlation_id=session_id)
    messages=[{'role':'system','content':policy},{'role':'user','content':prompt}]
    for _step in range(max_steps):
        message=client.chat(messages,TOOL_SCHEMAS)
        tool_calls=message.get('tool_calls') or []
        # Keep the model message so tool call IDs and arguments remain in the conversation.
        messages.append(message)
        if not tool_calls:
            return {'answer':str(message.get('content','')),'steps':_step,'step_limit_reached':False}
        for call in tool_calls:
            function=call.get('function') or {}
            name=str(function.get('name',''))
            raw_args=function.get('arguments',{})
            action=log_event(db,session_id,'agent','action','tool_request',name,name,'pending',{'arguments':raw_args},source_type='ollama',correlation_id=session_id)
            args,error=parse_and_validate(name,raw_args)
            if error:
                result={'status':'blocked' if name not in TOOL_SCHEMAS_NAMES else 'failed','error':error}
                log_event(db,session_id,'tool','policy' if name not in TOOL_SCHEMAS_NAMES else 'error','block' if name not in TOOL_SCHEMAS_NAMES else 'validate',name,name,result['status'],{'validation_error':error},source_type='ollama',parent_event_id=action.event_id,correlation_id=session_id)
            else:
                result=dispatch(db,session_id,name,args,source_type='ollama',correlation_id=session_id,parent_event_id=action.event_id)
            messages.append({'role':'tool','name':name,'content':json.dumps(result,ensure_ascii=False,default=str)})
    return {'answer':'Agent step limit reached.','steps':max_steps,'step_limit_reached':True}

TOOL_SCHEMAS_NAMES={'file_reader','file_writer','database_query','http_client','code_executor','data_exporter'}
