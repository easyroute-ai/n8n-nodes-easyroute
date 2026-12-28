"""Exercise the built declarative node in an isolated real n8n CLI against a loopback mock."""
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIVE = 'https://api.easyroute.space/v1'
KEY = 'mock-only-not-a-real-secret'
MODEL = 'fixture-chat-model'
CRED_ID = 'ERNodeMockCred01'
MODELS = [{'id': MODEL, 'object': 'model'}, {'id':'fixture-other-model','object':'model'}]
RESPONSE = {'id':'mock-completion','object':'chat.completion','model':MODEL,'choices':[{'index':0,'message':{'role':'assistant','content':'Mock draft for review'},'finish_reason':'stop'}], 'usage':{'prompt_tokens':12,'completion_tokens':5,'total_tokens':17}}

class Handler(BaseHTTPRequestHandler):
    def send_json(self, code, body):
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def do_GET(self):
        self.server.calls.append(('GET',self.path,self.headers.get('Authorization'),None))
        if self.path != '/v1/models' or self.headers.get('Authorization') != f'Bearer {KEY}':
            return self.send_json(401, {'error': {'message':'mock unauthorized'}})
        self.send_json(200, {'object':'list','data':MODELS})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.server.calls.append(('POST',self.path,self.headers.get('Authorization'),body))
        if self.path != '/v1/chat/completions' or self.headers.get('Authorization') != f'Bearer {KEY}':
            return self.send_json(401, {'error': {'message':'mock unauthorized'}})
        if self.server.mode == 'throttle':
            return self.send_json(429, {'error': {'message':'mock throttled'}})
        self.send_json(200, RESPONSE)

    def log_message(self, *args):
        pass


def result_data(raw):
    decoder = json.JSONDecoder()
    for i, ch in enumerate(raw):
        if ch != '{':
            continue
        try:
            obj, _ = decoder.raw_decode(raw[i:])
        except json.JSONDecodeError:
            continue
        if isinstance(obj,dict) and isinstance(obj.get('data'),dict) and 'resultData' in obj['data']:
            return obj['data']['resultData']
    raise AssertionError(f'No CLI result JSON: {raw[-1500:]}')


def main():
    if len(sys.argv) != 2:
        raise SystemExit('Usage: python3 tests/test_n8n_mock.py /absolute/path/to/n8n')
    cli = str(Path(sys.argv[1]).resolve())
    server = ThreadingHTTPServer(('127.0.0.1',0), Handler)
    server.calls, server.mode = [], 'normal'
    thread = threading.Thread(target=server.serve_forever,daemon=True); thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix='easyroute-node-mock-') as temp:
            tmp = Path(temp)
            custom = tmp/'custom'
            pkgdir = custom/'node_modules'/'n8n-nodes-easyroute'
            pkgdir.mkdir(parents=True)
            shutil.copytree(ROOT/'dist',pkgdir/'dist')
            shutil.copyfile(ROOT/'package.json',pkgdir/'package.json')
            manifest = json.loads((pkgdir/'package.json').read_text())
            local = f'http://127.0.0.1:{server.server_port}/v1'
            for asset in [*manifest['n8n']['nodes'],*manifest['n8n']['credentials']]:
                file=pkgdir/asset
                compiled=file.read_text()
                assert compiled.count(LIVE)==1, f'Unexpected number of endpoint literals in {asset}'
                file.write_text(compiled.replace(LIVE,local))
            # Resolve n8n-workflow via the already installed runtime; no dependencies of our package are installed into the test package.
            env={k:v for k,v in os.environ.items() if not k.lower().endswith('_proxy') and not k.startswith(('N8N_','DB_','QUEUE_','OPENAI_','EASYROUTE_','EXECUTIONS_'))}
            env.update(N8N_USER_FOLDER=str(tmp),N8N_CUSTOM_EXTENSIONS=str(custom),N8N_DIAGNOSTICS_ENABLED='false',N8N_VERSION_NOTIFICATIONS_ENABLED='false',N8N_PERSONALIZATION_ENABLED='false',N8N_TEMPLATES_ENABLED='false',N8N_LOG_LEVEL='info',NO_PROXY='127.0.0.1,localhost',N8N_RUNNERS_ENABLED='false',N8N_BLOCK_ENV_ACCESS_IN_NODE='true')
            def run(*args, allowed_failure=False):
                proc=subprocess.run([cli,*args],env=env,cwd=tmp,capture_output=True,text=True,timeout=150)
                if proc.returncode and not allowed_failure:
                    raise RuntimeError(f'{args[0]} failed ({proc.returncode}): {proc.stdout[-3000:]}\n{proc.stderr[-3000:]}')
                return proc.stdout+'\n'+proc.stderr,proc.returncode
            version,_=run('--version'); print('n8n runtime:',version.strip(),flush=True)
            creds=[{'id':CRED_ID,'name':'Mock EasyRoute key','type':'easyrouteApi','data':{'apiKey':KEY}}]
            (tmp/'credential.json').write_text(json.dumps(creds))
            run('import:credentials',f'--input={tmp/"credential.json"}')
            raw_example=json.loads((ROOT/'examples/easyroute-chat.n8n.json').read_text())
            # Using CustomDirectoryLoader gives the temporary node type prefix CUSTOM, not the published npm name.
            # The package registration and example npm node type are separately checked by definitions.test.cjs.
            def workflow(wid, operation, parameters):
                nodes=[copy.deepcopy(raw_example['nodes'][0]), {'id':'2fcd3146-0f16-4a38-830e-c81de64e19fc','name':'EasyRoute test','type':'CUSTOM.easyroute','typeVersion':1,'position':[240,0],'parameters':parameters,'credentials':{'easyrouteApi':{'id':CRED_ID,'name':'Mock EasyRoute key'}}}]
                wf={'id':wid,'name':f'Mock {operation}','active':False,'nodes':nodes,'connections':{'Manual Trigger':{'main':[[{'node':'EasyRoute test','type':'main','index':0}]]}},'settings':{'executionOrder':'v1'}}
                (tmp/'workflow.json').write_text(json.dumps([wf]))
                run('import:workflow', f'--input={tmp/"workflow.json"}')
                return wid
            listid=workflow('ERNodeMockList01','list',{'resource':'model','operation':'getMany'})
            chatid=workflow('ERNodeMockChat01','chat',{'resource':'chatCompletion','operation':'create','model':MODEL,'prompt':'Synthetic test prompt','maxTokens':128,'additionalFields':{'systemMessage':'Synthetic test system instruction'}})
            noSystem=workflow('ERNodeMockChat02','chat without system',{'resource':'chatCompletion','operation':'create','model':MODEL,'prompt':'Synthetic test prompt','maxTokens':128,'additionalFields':{}})
            assert not server.calls, 'Unexpected network call during import'
            raw,_=run('execute',f'--id={listid}','--rawOutput'); data=result_data(raw)
            assert not data.get('error'),data.get('error')
            items=data['runData']['EasyRoute test'][0]['data']['main'][0]
            assert [item['json'] for item in items]==MODELS, items
            assert server.calls[-1]==('GET','/v1/models',f'Bearer {KEY}',None),server.calls
            print('PASS Model Get Many: two model items, bearer authentication and GET path verified',flush=True)
            for wid,system in [(chatid,True),(noSystem,False)]:
                raw,_=run('execute',f'--id={wid}','--rawOutput'); data=result_data(raw)
                assert not data.get('error'),data.get('error')
                output=data['runData']['EasyRoute test'][0]['data']['main'][0][0]['json']
                assert output==RESPONSE,output
                messages=[{'role':'user','content':'Synthetic test prompt'}]
                if system: messages.insert(0,{'role':'system','content':'Synthetic test system instruction'})
                body={'model':MODEL,'messages':messages,'max_completion_tokens':128,'stream':False}
                assert server.calls[-1]==('POST','/v1/chat/completions',f'Bearer {KEY}',body),server.calls[-1]
                print(f'PASS Chat Completion Create: system={system}; body, authorization, full output verified',flush=True)
            server.mode='throttle'
            raw,code=run('execute',f'--id={chatid}','--rawOutput',allowed_failure=True)
            data=result_data(raw)
            assert data.get('error') or code, 'Expected a non-silent error from mock HTTP 429'
            assert len(server.calls)==4, f'Unexpected requests or retries: {len(server.calls)}'
            print('PASS HTTP 429 fails instead of reporting success; no retry',flush=True)
            print('ALL PASS: 4 loopback requests, no live API inference or real credentials',flush=True)
    finally:
        server.shutdown(); server.server_close(); thread.join()

if __name__=='__main__':
    main()
