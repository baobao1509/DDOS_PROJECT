#!/usr/bin/env python3
"""Shared reporting and isolated Docker harness; test cases live in scripts/run_*_tests.py."""
import argparse
import ast
import fcntl
from datetime import datetime, timezone
import ipaddress
import json
from pathlib import Path
import signal
import subprocess
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parents[2]
LABEL = 'ddos.security.run'
RESULTS = []


class Skip(Exception): pass


def command(args, *, data=None, timeout=20):
    result = subprocess.run(args, input=data, text=True, capture_output=True, timeout=timeout, cwd=ROOT)
    if result.returncode:
        raise RuntimeError(f'{args[:4]} rc={result.returncode}: {result.stderr[-3000:]} {result.stdout[-1000:]}')
    return result.stdout


def record(identifier, name, expected, callback, mode, emit=True):
    started = time.perf_counter()
    row = dict(test_id=identifier, name=name, expected=expected, mode=mode,
               timestamp=datetime.now(timezone.utc).isoformat(), cleanup_status='OK', evidence={})
    previous_handler = signal.getsignal(signal.SIGALRM)
    def expired(signum, frame):
        raise TimeoutError('Test exceeded 90 seconds')
    signal.signal(signal.SIGALRM, expired)
    signal.setitimer(signal.ITIMER_REAL, 90)
    try:
        row['evidence'] = callback() or {}
        row.update(status='PASS', actual=row['evidence'].get('actual','Đúng kết quả mong đợi'), reason='')
    except Skip as exc:
        row.update(status='SKIP', actual=str(exc), reason=str(exc))
    except Exception as exc:
        row.update(status='FAIL', actual=str(exc), reason=f'{type(exc).__name__}: {exc}')
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous_handler)
    row['duration_seconds'] = time.perf_counter()-started
    RESULTS.append(row)
    if emit:
        show_row(row)
    return row



def show_row(row):
    actual = ' '.join(str(row['actual']).split())
    print(f"{row['test_id']} | {row['name']} | {row['expected']} | {actual} | {row['status']} | {row['duration_seconds']:.3f}s", flush=True)


def source_config():
    tree = ast.parse((ROOT/'docker/detector/live_controller.py').read_text())
    config = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in ('TARGET_PORT','RULE_TTL','TABLE','CSV_PATH'):
                config[name] = ast.literal_eval(node.value)
            elif name=='LAB_NETWORK':
                config[name] = ast.literal_eval(node.value.args[0])
    return config


class Lab:
    def __init__(self, config):
        self.config = config
        self.token = uuid.uuid4().hex
        self.names = []
        self.network = None
        self.evidence = {}
        self.errors = []
        self.detector = None

    def docker(self, *args, data=None, timeout=20):
        return command(['docker', *args], data=data, timeout=timeout)

    def inspect(self, name):
        return json.loads(self.docker('inspect', name))[0]

    def start(self):
        try:
            command(['docker','info','--format','{{.ServerVersion}}'], timeout=10)
            compose = json.loads(command(['docker','compose','config','--format','json'], timeout=10))
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
            raise Skip('Docker/Compose không khả dụng: '+str(exc))
        services = compose.get('services', {})
        if not {'attacker','detector','victim'} <= services.keys():
            raise Skip('Compose thiếu attacker/detector/victim')
        self.evidence['compose_services'] = sorted(services)
        self.evidence['source_config'] = self.config
        # Inspect only; never exec/kill/change the production services.
        ids = command(['docker','compose','ps','-aq','detector'], timeout=10).split()
        image = services['detector'].get('image') or f"{compose['name']}-detector"
        if ids:
            production = self.inspect(ids[0])
            image = production['Image']
            self.evidence['production_container_id'] = production['Id']
            self.evidence['production_networks'] = production['NetworkSettings']['Networks']
        try:
            image = self.inspect(image)['Id']
        except RuntimeError as exc:
            raise Skip('Thiếu detector image local; runner không tự build/pull: '+str(exc))
        self.evidence['image_id'] = image
        name = 'ddos-sec-'+self.token[:12]
        self.network = name
        self.docker('network','create','--internal','--label',f'{LABEL}={self.token}',name)
        network = json.loads(self.docker('network','inspect',name))[0]
        assert network['Internal'] and network['Driver']=='bridge', 'Test network chưa cô lập'
        subnet = next(item['Subnet'] for item in network['IPAM']['Config'] if ':' not in item['Subnet'])
        self.subnet = subnet
        self.evidence['test_network'] = dict(id=network['Id'], name=name, subnet=subnet, internal=True)
        # Dedicated bridge/subnet from Docker. Production whitelist is untouched;
        # only lab_agent's imported test instance is scoped to this test subnet.
        listener = '''import socket
s=socket.socket(); s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
s.bind(('0.0.0.0',int(__import__('sys').argv[1]))); s.listen(128)
while True:
 c,a=s.accept()
 with c:
  c.settimeout(.3)
  try: c.recv(16); c.sendall(b'OK')
  except OSError: pass
'''
        for role in ('detector','source-a','source-b'):
            container = name+'-'+role
            self.names.append(container)
            args = ['run','-d','--pull','never','--name',container,'--label',f'{LABEL}={self.token}',
                    '--network',name,'--cap-drop','ALL']
            if role=='detector':
                args += ['--cap-add','NET_ADMIN','--mount',f'type=bind,src={ROOT / "docker/detector"},dst=/sut,readonly',
                         '--mount',f'type=bind,src={ROOT / "tests/security"},dst=/security,readonly',
                         '--entrypoint','python',image,'-u','-c',listener,str(self.config['TARGET_PORT'])]
            else:
                args += ['--entrypoint','python',image,'-c','import time; time.sleep(600)']
            self.docker(*args)
            info = self.inspect(container)
            assert info['HostConfig']['NetworkMode'] not in ('host','container'), 'Unsafe namespace'
            assert not info['HostConfig']['Privileged'] and not info['HostConfig']['PidMode'], 'Unsafe container'
            assert info['Config']['Labels'].get(LABEL)==self.token
            assert len(info['NetworkSettings']['Networks'])==1 and name in info['NetworkSettings']['Networks']
            assert not info['HostConfig'].get('PortBindings'), 'Host ports are forbidden'
            assert all(m['Destination'] in ('/sut','/security') and not m['RW'] for m in info.get('Mounts', [])), 'Unexpected writable mounts'
            if role=='detector': self.detector=container
            ip = info['NetworkSettings']['Networks'][name]['IPAddress']
            assert ipaddress.ip_address(ip) in ipaddress.ip_network(subnet)
            setattr(self, role.replace('-','_')+'_ip', ip)
        self.source_a, self.source_b = self.names[1:]
        try:
            self.docker('exec',self.detector,'nft','list','tables')
        except RuntimeError as exc:
            raise Skip('nftables/NET_ADMIN unavailable in isolated test namespace: '+str(exc))
        # Start the genuine controller loop, with only loading/inference simulated.
        setup = '''import json,subprocess,sys
from pathlib import Path
p=Path('/tmp/security_operation.json'); p.write_text(json.dumps({'op':'controller'}))
f=open('/tmp/security_controller.log','w')
with p.open() as inp:
 child=subprocess.Popen(['python','-u','/security/lab_agent.py','--subnet',sys.argv[1]],stdin=inp,stdout=f,stderr=subprocess.STDOUT)
Path('/tmp/security_controller.pid').write_text(str(child.pid))
'''
        self.docker('exec',self.detector,'python','-c',setup,subnet)
        self.wait(lambda: 'READY:' in self.logs(), timeout=12)
        self.evidence['namespace_check'] = 'New isolated bridge; no host networking/ports; only read-only source mounts; no production state mounted'
        self.evidence['baseline'] = dict(a=self.probe(self.source_a,2), b=self.probe(self.source_b,2))
        assert all(item['accepted']==2 for item in self.evidence['baseline'].values()), 'Baseline TCP unavailable'

    def agent(self, operation):
        return self.docker('exec','-i',self.detector,'python','/security/lab_agent.py','--subnet',self.subnet,
                           data=json.dumps(operation))

    def logs(self):
        return self.docker('exec',self.detector,'python','-c',"from pathlib import Path; print(Path('/tmp/security_controller.log').read_text())")

    @staticmethod
    def wait(predicate, timeout=5):
        deadline = time.monotonic()+timeout
        while time.monotonic()<deadline:
            if predicate(): return
            time.sleep(.15)
        raise AssertionError('Timeout waiting for test condition')

    def inject(self, source, score, identity):
        script = '''import csv,json,sys
v=json.loads(sys.stdin.read()); fields=[f'fixture_{i}' for i in range(65)]
row={'Flow ID':v['id'],'Timestamp':v['id'],'Src IP':v['ip'],'Dst Port':v['port'],'Flow Duration':1}
row.update({f:v['score'] for f in fields})
with open('/tmp/security_sensor.csv','a',newline='') as h:
 csv.DictWriter(h,fieldnames=['Flow ID','Timestamp','Src IP','Dst Port','Flow Duration']+fields).writerow(row)
'''
        self.docker('exec','-i',self.detector,'python','-c',script,
                    data=json.dumps(dict(ip=source, score=score, id=identity, port=self.config['TARGET_PORT'])))

    def rules(self):
        return json.loads(self.docker('exec',self.detector,'nft','-j','list','table','inet',self.config['TABLE']))

    def source_rules(self, source):
        chain='src_'+source.replace('.','_')
        return [item['rule'] for item in self.rules().get('nftables',[]) if 'rule' in item and item['rule']['chain']==chain]

    def has_block(self, source):
        rules=self.source_rules(source)
        return len(rules)==1 and any('drop' in expr for expr in rules[0]['expr']) and self.matches_source(rules,source)

    def matches_source(self, rules, source):
        expressions=[expr for rule in rules for expr in rule['expr']]
        return any(e.get('match',{}).get('right')==source for e in expressions) and any(e.get('match',{}).get('right')==self.config['TARGET_PORT'] for e in expressions)

    def probe(self, source, count=1):
        script='''import concurrent.futures,json,socket,sys,time
host,port,count=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
def attempt(_):
 try:
  with socket.create_connection((host,port),timeout=.2) as s:
   s.settimeout(.2); s.sendall(b'T'); return s.recv(2)==b'OK'
 except OSError: return False
start=time.monotonic()
with concurrent.futures.ThreadPoolExecutor(max_workers=min(count,16)) as pool:
 outcomes=list(pool.map(attempt,range(count)))
print(json.dumps(dict(accepted=sum(outcomes),rejected=len(outcomes)-sum(outcomes),attempts=count,elapsed_seconds=time.monotonic()-start)))
'''
        return json.loads(self.docker('exec',source,'python','-c',script,self.detector_ip,str(self.config['TARGET_PORT']),str(count)))

    def stop_controller(self):
        if getattr(self, 'controller_stopped', False):
            return
        # Graceful shutdown of this test controller only, then verify actual nft cleanup.
        if self.detector:
            try:
                script = """import os,signal
from pathlib import Path
p=Path('/tmp/security_controller.pid')
if p.exists():
 try: os.kill(int(p.read_text()),signal.SIGTERM); print('sent')
 except ProcessLookupError: print('gone')
else: print('not-started')
"""
                state = self.docker('exec',self.detector,'python','-c',script).strip()
                if state=='sent':
                    self.wait(lambda:'Firewall cleanup attempted' in self.logs(),timeout=6)
                    tables=json.loads(self.docker('exec',self.detector,'nft','-j','list','tables'))
                    assert not any(item.get('table',{}).get('name')==self.config['TABLE'] for item in tables.get('nftables',[])), 'SIGTERM left test table behind'
                    self.evidence['sigterm_actual_cleanup']='Verified test table absent after SIGTERM'
            except Exception as exc: self.errors.append(f'Controller cleanup: {exc}')
        self.controller_stopped = not self.errors

    def close(self):
        self.stop_controller()
        # Only resources bearing this invocation's unguessable label are removed.
        for name in reversed(self.names):
            try:
                result=subprocess.run(['docker','inspect',name], text=True,capture_output=True,timeout=10)
                if result.returncode:
                    if 'No such' in result.stderr: continue
                    raise RuntimeError(result.stderr)
                info=json.loads(result.stdout)[0]
                assert info['Config']['Labels'].get(LABEL)==self.token, 'Cleanup ownership mismatch'
                self.docker('rm','-f',name)
            except Exception as exc: self.errors.append(f'{name}: {exc}')
        if self.network:
            try:
                result=subprocess.run(['docker','network','inspect',self.network], text=True,capture_output=True,timeout=10)
                if result.returncode and 'No such' not in result.stderr: raise RuntimeError(result.stderr)
                if result.returncode==0:
                    assert json.loads(result.stdout)[0]['Labels'].get(LABEL)==self.token
                    self.docker('network','rm',self.network)
            except Exception as exc: self.errors.append(f'{self.network}: {exc}')
        return self.errors


def integration(identifier, name, expected, config, action):
    lab=Lab(config)
    started=time.perf_counter()
    try:
        row=record(identifier,name,expected,lambda: run_lab(lab,action),'real TCP/nftables; synthetic score fixture',emit=False)
    finally:
        errors=lab.close()
    row['evidence']['preflight']=lab.evidence
    row['cleanup_status']='FAIL' if errors else 'OK'
    row['cleanup_errors']=errors
    if errors:
        row['status']='FAIL'; row['reason']+='; cleanup failed: '+str(errors)
        row['actual']='Cleanup failed: '+str(errors)
    row['duration_seconds']=time.perf_counter()-started
    show_row(row)
    return row


def run_lab(lab, action):
    lab.start()
    return action(lab)


def report(directory, suite):
    directory.mkdir(parents=True,exist_ok=True)
    counts={status:sum(r['status']==status for r in RESULTS) for status in ('PASS','FAIL','SKIP')}
    limitations = {
        'unit': ['Function/CSV fixtures only; no real model, TCP or firewall.'],
        'security': ['Temporary state and mock firewall/model; SEC-07 uses a separate controller process.'],
        'integration': ['Real TCP/nftables/TTL; model scores are simulated, not an accuracy test.',
                        'Only the test instance whitelist is scoped to the internal test subnet.',
                        'SIGKILL cannot execute cleanup; no independent watchdog tested.']
    }
    payload=dict(suite=suite, generated_at=datetime.now(timezone.utc).isoformat(),summary=counts,results=RESULTS,
                 limitations=limitations[suite])
    (directory/f'{suite}_results.json').write_text(json.dumps(payload,indent=2,ensure_ascii=False)+'\n')
    lines=[f'# {suite.title()} test cases','', '| TEST ID | TEST NAME | EXPECTED | ACTUAL | STATUS | DURATION |', '|---|---|---|---|---|---|']
    def cell(v): return str(v).replace('|','\\|').replace('\n','<br>')
    for r in RESULTS:
        lines.append('| '+' | '.join(cell(x) for x in [r['test_id'],r['name'],r['expected'],r['actual'],r['status'],f"{r['duration_seconds']:.3f}s"] )+' |')
    for r in RESULTS:
        lines += ['',f"## {r['test_id']} — {r['name']}",'',f"Timestamp: {r['timestamp']}; cleanup: {r['cleanup_status']}",
                  '',f"Reason: {r['reason'] or 'Assertions passed'}",'', '```json',json.dumps(r['evidence'],indent=2,ensure_ascii=False),'```']
    lines += ['', '## Limitations','']+['- '+item for item in payload['limitations']]
    (directory/f'{suite}_results.md').write_text('\n'.join(lines)+'\n')
    print('TOTAL:',counts,flush=True)
    print(directory/f'{suite}_results.md',flush=True)
    return 1 if counts['FAIL'] or any(r['cleanup_status']!='OK' for r in RESULTS) else 0



def one_test(case):
    """Reuse exactly ONE existing unittest method, never aggregate a test class."""
    import contextlib
    import io
    import unittest
    output = io.StringIO()
    result = unittest.TestResult()
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
        case.run(result)
    if result.skipped:
        raise Skip(result.skipped[0][1])
    if result.testsRun != 1 or not result.wasSuccessful():
        raise AssertionError(str(result.failures + result.errors) + output.getvalue())
    return dict(unittest_id=case.id(), tests_run=result.testsRun, log=output.getvalue())


def run_suite(suite, cases, integration_mode=False):
    """Each tuple is exactly one visible case with an independent result."""
    parser = argparse.ArgumentParser(description=f'{len(cases)} {suite} test cases; one row per case')
    parser.add_argument('--output', type=Path, default=ROOT/'results/evaluation'/suite)
    args = parser.parse_args()
    RESULTS.clear()
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output/'runner.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print('Suite đang chạy; không chạy trùng.', file=sys.stderr)
            return 2
        print(f'{suite.upper()}: {len(cases)} TEST CASES', flush=True)
        print('CASE | KIỂM TRA GÌ | MONG ĐỢI | THỰC TẾ | KẾT QUẢ | THỜI GIAN', flush=True)
        for identifier, name, expected, callback in cases:
            if integration_mode:
                try:
                    config = source_config()
                except Exception as exc:
                    record(identifier, name, expected, lambda: (_ for _ in ()).throw(exc), 'configuration error')
                    continue
                integration(identifier, name, expected, config, callback)
            else:
                record(identifier, name, expected, callback, f'{suite}: temporary fixture/mock')
        return report(args.output, suite)
