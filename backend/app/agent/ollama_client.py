import os
import httpx

class OllamaClient:
    def __init__(self,base_url=None,model=None,timeout=120):
        self.base_url=(base_url or os.getenv('OLLAMA_BASE_URL','http://localhost:11434')).rstrip('/')
        self.model=model or os.getenv('OLLAMA_MODEL','qwen2.5:7b')
        self.timeout=timeout
    def status(self):
        try:
            response=httpx.get(f'{self.base_url}/api/tags',timeout=2)
            response.raise_for_status()
            models=[m.get('name','') for m in response.json().get('models',[])]
            return {'available':True,'model':self.model,'model_available':self.model in models,'models':models}
        except (httpx.HTTPError,ValueError):
            return {'available':False,'model':self.model,'model_available':False,'models':[]}
    def chat(self,messages,tools):
        response=httpx.post(f'{self.base_url}/api/chat',json={'model':self.model,'messages':messages,'tools':tools,'stream':False},timeout=self.timeout)
        response.raise_for_status()
        payload=response.json()
        message=payload.get('message')
        if not isinstance(message,dict): raise ValueError('Ollama response did not include a message object')
        return message
