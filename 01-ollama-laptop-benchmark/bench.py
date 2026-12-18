import json, time, urllib.request, subprocess, sys
URL='http://localhost:11434/api/generate'
PROMPTS={
 'explain':'Explain retrieval-augmented generation to a junior developer in about 150 words.',
 'code':'Write a Python function that returns the n-th Fibonacci number iteratively, with a docstring and two doctests.',
 'summarise':'Summarise the trade-offs of running an LLM locally versus using a cloud API in five bullet points.'}
def run(model, prompt, opts):
    body=json.dumps({'model':model,'prompt':prompt,'stream':False,'options':opts}).encode()
    t=time.time(); r=json.load(urllib.request.urlopen(urllib.request.Request(URL,body,{'Content-Type':'application/json'}),timeout=900)); wall=time.time()-t
    return {'wall_s':round(wall,2),'load_s':round(r.get('load_duration',0)/1e9,2),
            'prompt_tokens':r.get('prompt_eval_count'),'prompt_tok_s':round(r['prompt_eval_count']/(r['prompt_eval_duration']/1e9),1) if r.get('prompt_eval_duration') else None,
            'gen_tokens':r.get('eval_count'),'gen_tok_s':round(r['eval_count']/(r['eval_duration']/1e9),2),'response':r['response']}
model=sys.argv[1]; mode=sys.argv[2]
opts={'temperature':0,'seed':42,'num_ctx':4096}
if mode=='cpu': opts['num_gpu']=0
subprocess.run(['ollama','stop',model],capture_output=True); time.sleep(2)
out={'model':model,'mode':mode,'runs':[]}
for name,p in PROMPTS.items():
    res=run(model,p,opts); res['task']=name; out['runs'].append(res)
    if name=='explain':
        out['ollama_ps']=subprocess.run(['ollama','ps'],capture_output=True,text=True).stdout
json.dump(out,open(f'result_{model.replace(":","_")}_{mode}.json','w'),indent=1)
for r in out['runs']: print(mode,r['task'],'load',r['load_s'],'prompt t/s',r['prompt_tok_s'],'gen',r['gen_tokens'],'tok @',r['gen_tok_s'],'t/s wall',r['wall_s'])
print(out['ollama_ps'])
