"""Real Docker timing benchmark. Preflight blocks workloads if the lab is not ready.

No model simulation. Existing controller/enforcement and experiment workload are reused.
"""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import sys
import time
import uuid
import fcntl

ROOT = Path(__file__).resolve().parents[1]


def command(args, timeout=15):
    r = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    if r.returncode: raise RuntimeError((r.stderr+'\n'+r.stdout).strip())
    return r.stdout


def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def stats(values):
    values = sorted(values)
    def percentile(q):
        i=(len(values)-1)*q; lo=int(i); hi=min(lo+1,len(values)-1)
        return values[lo]+(values[hi]-values[lo])*(i-lo)
    if not values:
        return {k:None for k in ['mean_ms','median_ms','min_ms','max_ms','p95_ms','p99_ms']}
    return dict(mean_ms=statistics.mean(values),median_ms=statistics.median(values),min_ms=min(values),
                max_ms=max(values),p95_ms=percentile(.95),p99_ms=percentile(.99))


def preflight():
    evidence={}; errors=[]
    try:
        config=json.loads(command(['docker','compose','config','--format','json']))
        evidence['compose_config']=config
        evidence['docker_version']=command(['docker','version','--format','{{.Server.Version}}']).strip()
        ids=command(['docker','compose','ps','-q']).split()
        if not ids: raise RuntimeError('Không có Compose container đang chạy')
        inspections=json.loads(command(['docker','inspect',*ids]));evidence['containers']=inspections
        services={i['Config']['Labels'].get('com.docker.compose.service'):i for i in inspections}
        for service in ['detector','attacker']:
            if service not in services or not services[service]['State']['Running']:
                raise RuntimeError(f'Service {service} chưa chạy')
        process_code="import os,json; print(json.dumps([open('/proc/'+p+'/cmdline','rb').read().replace(bytes([0]),b' ').decode(errors='replace') for p in os.listdir('/proc') if p.isdigit() and p!=str(os.getpid())]))"
        processes=json.loads(command(['docker','compose','exec','-T','detector','python','-c',process_code]))
        evidence['detector_processes']=processes
        if any('live_controller.py' in p or 'timing-controller' in p for p in processes):
            raise RuntimeError('Có controller đang chạy; dừng bằng Ctrl+C trước khi benchmark')
        command(['docker','compose','exec','-T','detector','nft','list','tables'])
        tables=command(['docker','compose','exec','-T','detector','nft','-j','list','tables'])
        if any(t.get('table',{}).get('name')=='ddos_guard' for t in json.loads(tables).get('nftables',[])):
            raise RuntimeError('Bảng ddos_guard đang tồn tại; không tự xóa state của demo')
        endpoint=command(['docker','compose','exec','-T','attacker','python','-c',
            "import socket,json; t=socket.gethostbyname('ddos-detector'); s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); s.connect((t,9090)); print(json.dumps({'target':t,'source':s.getsockname()[0]})); s.close()"])
        import ipaddress
        evidence['endpoints']=json.loads(endpoint)
        if any(ipaddress.ip_address(ip) not in ipaddress.ip_network('172.24.0.0/16') for ip in evidence['endpoints'].values()):
            raise RuntimeError('IP không thuộc whitelist lab hiện tại; không thay đổi network')
        # Bounded readiness probe BEFORE any measured trial; never an evaluation record.
        command(['docker','compose','exec','-T','attacker','python','-c',
            "import socket; s=socket.create_connection(('ddos-detector',9090),timeout=1); s.sendall(b'readiness'); s.close()"])
    except (RuntimeError,OSError,subprocess.TimeoutExpired,ValueError) as exc:
        errors.append(str(exc))
    sensor=Path('/tmp/cic_live_current_flows.csv')
    if not sensor.is_file(): errors.append('Không có /tmp/cic_live_current_flows.csv; CICFlowMeter chưa xuất sensor CSV')
    else:
        evidence['sensor']=dict(size=sensor.stat().st_size,mtime_ns=sensor.stat().st_mtime_ns)
        try:
            with sensor.open() as h: fields=next(csv.reader(h))
            if not {'Flow ID','Src IP','Dst IP','Src Port','Dst Port','Protocol'} <= set(fields):
                errors.append('Sensor CSV thiếu metadata')
        except Exception as exc: errors.append('Sensor không đọc được: '+str(exc))
        # Requires updates after readiness traffic, avoids stale sensor history.
        if time.time()-sensor.stat().st_mtime > 15: errors.append('Sensor CSV không cập nhật trong 15s; cần capture thật đang hoạt động')
    return evidence,errors


# Benchmark-only correlation gate, BEFORE inference/decision/enforcement.
# Sensor output is untouched. No feature values or model decisions are rewritten.
MATCH_SOURCE = r''' 
def matches_experiment(row, marker):
    try:
        return (str(row['Src IP']) == marker['source_ip']
                and str(row['Dst IP']) == marker['target_ip']
                and int(row['Dst Port']) == int(marker['target_port'])
                and int(row['Protocol']) == 6
                and int(row['Src Port']) in marker['source_ports'])
    except (KeyError, TypeError, ValueError, OverflowError):
        return False
'''
exec(MATCH_SOURCE)

# Wrapper uses real model/enforcement; only frozen policies, paths and trial isolation differ.
CONTROLLER = MATCH_SOURCE + r'''
import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,'/app')
import live_controller as c
import experiment_measurement as em
cfg=json.loads(sys.argv[1]); version=cfg['version']
original=c.load_mlp
frozen=cfg['policy']
def load(directory):
 model,scaler,features,tl,tb=original(directory)
 for name,expected in cfg['bindings'].items():
  if hashlib.sha256((directory/name).read_bytes()).hexdigest()!=expected: raise RuntimeError('artifact binding mismatch')
 return model,scaler,features,frozen['t_limit'],frozen['t_block']
c.load_mlp=load
prepare=c.prepare_batch
isolation={'received':0,'matched':0,'excluded':0}
def prepare_current_experiment(flows,features,seen,report=None):
 isolation['received']+=len(flows)
 path=Path(cfg['directory'])/'active.json'
 marker=json.loads(path.read_text()) if path.exists() else None
 if marker is None:
  selected=flows.iloc[0:0]
 else:
  selected=flows.loc[[matches_experiment(row,marker) for _,row in flows.iterrows()]] if len(flows) else flows
 isolation['matched']+=len(selected)
 isolation['excluded']+=len(flows)-len(selected)
 if selected.empty:
  import pandas as pd
  return selected,pd.DataFrame(columns=features)
 return prepare(selected,features,seen,report)
c.prepare_batch=prepare_current_experiment
base=em.ExperimentMeasurement
class Measurement(base):
 def __init__(self,*args,**kw): super().__init__(cfg['directory'],cfg['directory']+'/measurements.csv',**kw)
 def begin(self,*args,**kw):
  kw['policy']={'threshold_version':frozen['version'],'t_limit':frozen['t_limit'],'t_block':frozen['t_block']}
  return super().begin(*args,**kw)
em.ExperimentMeasurement=Measurement
sys.argv=['timing-controller','--measure-experiments','--report']
try:
 c.main()
finally:
 print('BENCHMARK ISOLATION: '+json.dumps(isolation),flush=True)
'''
GENERATOR = r'''
import sys
from pathlib import Path
sys.path.insert(0,'/app')
import run_experiment as e
e.DIRECTORY=Path(sys.argv[1])
e.main()
'''


def summaries(rows, requested):
    output=[]
    for version in ['V1','V2','V3']:
        attempts=[r for r in rows if r['version']==version]
        for action in ['ALL','LIMIT','BLOCK']:
            successes=[r for r in attempts if r['status']=='SUCCESS' and (action=='ALL' or r['first_action']==action)]
            for metric in ['detection_delay_ms','mitigation_ms','end_to_end_response_ms']:
                output.append(dict(version=version,first_action=action,metric=metric,requested=requested,
                                   attempted=len(attempts),successful=len(successes),
                                   failed=sum(r['status']!='SUCCESS' for r in attempts),not_attempted=requested-len(attempts),
                                   **stats([r[metric] for r in successes])))
    return output


def save(directory,metadata,rows):
    directory.mkdir(parents=True,exist_ok=True)
    (directory/'run.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n')
    fields=['version','trial','experiment_id','status','reason','first_action','t0_ns','t1_ns','t2_ns',
            'detection_delay_ms','mitigation_ms','end_to_end_response_ms','timestamp','cleanup_status']
    with (directory/'trials.csv').open('w',newline='') as h:
        w=csv.DictWriter(h,fieldnames=fields);w.writeheader();w.writerows(rows)
    summary=summaries(rows,metadata['requested_per_version'])
    with (directory/'runtime_metrics.csv').open('w',newline='') as h:
        w=csv.DictWriter(h,fieldnames=list(summary[0]));w.writeheader();w.writerows(summary)
    lines=['# Đo thời gian phản ứng Docker lab','',f"Run: {metadata['run_id']}; trạng thái: {metadata['status']}",'',
           'Không dùng số liệu lịch sử. Không gán 0 ms cho phép đo thiếu. NOT ATTEMPTED không phải một lần đo thất bại.',
           '','| Version | Requested | Attempted | Successful | Failed | Not attempted |','|---|---:|---:|---:|---:|---:|']
    for s in summary[::9]:
        lines.append('| '+' | '.join(str(s[k]) for k in ['version','requested','attempted','successful','failed','not_attempted'])+' |')
    lines += ['','Failed đếm trên toàn bộ phiên bản, lặp lại ở bảng phân action; successful ở LIMIT/BLOCK chỉ đếm action đó.',
              '','| Version | First action | Metric (ms) | N | Mean | Median | Min | Max | P95 | P99 |','|---|---|---|---:|---:|---:|---:|---:|---:|---:|']
    def cell(v): return 'N/A' if v is None else (f'{v:.6f}' if isinstance(v,float) else str(v))
    for s in summary:
        lines.append('| '+' | '.join(cell(s[k]) for k in ['version','first_action','metric','successful','mean_ms','median_ms','min_ms','max_ms','p95_ms','p99_ms'])+' |')
    lines += ['','## Lỗi preflight / điều kiện còn thiếu','']+['- '+e for e in metadata.get('preflight_errors',[])]
    lines += ['','## Lần thất bại','']+['- '+json.dumps(r,ensure_ascii=False) for r in rows if r['status']!='SUCCESS']
    lines += ['','## Protocol','',
              '- Cùng script run_experiment.py: 10 bursts × 20 TCP connections, payload 100 bytes, timeout 0.2s, sleep 1s sau mỗi burst.',
              '- T0=time.time_ns trước publish marker; T1=first matching LIMIT/BLOCK; T2=nft command hoàn tất. Cùng Docker host.',
              '- MLP thật, scaler/65 features giữ nguyên. V1=.5 (PASS/BLOCK), V2=P95/P99 offline, V3=version adapt đã duyệt, đóng băng; không học từ evaluation.',
              '- Protocol v2: lọc record theo marker experiment (source/target IP, ports, TCP) TRƯỚC inference/enforcement. Không có marker thì không xử lý snapshot. Loại ảnh hưởng snapshot cũ, giữ nguyên features/model/firewall. Chi phí lọc được bao gồm trong thời gian phản ứng.',
              '- Controller mới mỗi lượt; chờ READY trước workload; không loại warmup inference. READY không bao gồm thời gian thu flow. Không phải benchmark steady-state inference.',
              '- Thứ tự V1/V2/V3 luân phiên theo trial, không phát workload song song; chờ TTL+2 giữa các lượt để flow cũ/rule hết hạn.',
              '- Runtime phụ thuộc exporter/scheduling/traffic. LIMIT và BLOCK thống kê riêng. Không thay đổi firewall, TTL, model hoặc ngưỡng để tạo kết quả.',
              '- Mỗi lượt lưu marker/response và log riêng. Lỗi generator/controller, không response, timestamp sai, policy mismatch và cleanup lỗi đều giữ lại.',
              '- Mean/Median/Min/Max/P95/P99 chỉ tính trên successful; quantile linear. Không response trong thời gian quan sát là thất bại, không coi là 0.',
              '','## Tái lập','```bash','cd ~/ddos-project','.venv/bin/python scripts/measure_response_times.py --run --trials 30','```']
    (directory/'runtime_report.md').write_text('\n'.join(lines)+'\n')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',action='store_true',help='Phát traffic thật sau khi preflight đạt')
    p.add_argument('--trials',type=int,default=30)
    args=p.parse_args()
    if args.trials<30:p.error('Benchmark yêu cầu ít nhất 30 lượt/phiên bản')
    root=ROOT/'results/response_time_benchmark';root.mkdir(parents=True,exist_ok=True)
    with (root/'runner.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        run_id='timing_'+str(time.time_ns())+'_'+uuid.uuid4().hex[:8]
        out=root/run_id;out.mkdir()
        metadata=dict(protocol_version=2, isolation='only current marker source/target/TCP/reserved source ports are admitted before inference; all other snapshots excluded', run_id=run_id,requested_per_version=args.trials,timestamp=datetime.now(timezone.utc).isoformat(),status='PREFLIGHT',preflight_errors=[])
        rows=[]
        evidence,errors=preflight();metadata.update(preflight=evidence,preflight_errors=errors)
        try:
            from compare_versions import frozen_adaptive_policy
            model=ROOT/'results';bindings={n:digest(model/n) for n in ['mlp_model.keras','mlp_scaler.joblib','mlp_features.json']}
            v3=frozen_adaptive_policy(model/'live_adapt',bindings)
            v2=next(r for r in json.loads((model/'mlp_v2_summary.json').read_text())['v2'] if r['observation_fraction']==.1)
            policies={'V1':dict(version='baseline_mlp_0.5',t_limit=.5,t_block=.5),
                      'V2':dict(version='offline_v2_10pct',t_limit=v2['t_limit'],t_block=v2['t_block']),
                      'V3':dict(version=v3['version'],t_limit=v3['t_limit'],t_block=v3['t_block'])}
            metadata.update(policies=policies,bindings=bindings)
        except Exception as exc: errors.append('Policy preflight: '+str(exc))
        if errors or not args.run:
            metadata['status']='BLOCKED' if errors else 'PREFLIGHT_ONLY'
            save(out,metadata,rows)
            print(metadata['status'], '\n'+'\n'.join(errors));print(out/'runtime_report.md')
            return 2 if errors else 0
        # Output subtree is under existing attacker /experiments and detector /experiment_results mounts.
        shared=ROOT/'results/live_experiments'/run_id;shared.mkdir()
        metadata['shared_evidence_directory']=str(shared)
        try:
            for trial in range(1,args.trials+1):
                order=['V1','V2','V3']; offset=(trial-1)%3;order=order[offset:]+order[:offset]
                for version in order:
                    leaf=f'{version}_{trial:03d}';directory=shared/leaf;directory.mkdir()
                    row=dict(version=version,trial=trial,experiment_id='',status='FAILED',reason='',first_action='',
                             t0_ns='',t1_ns='',t2_ns='',detection_delay_ms='',mitigation_ms='',end_to_end_response_ms='',
                             timestamp=datetime.now(timezone.utc).isoformat(),cleanup_status='NOT_STARTED')
                    proc=None
                    log=None
                    interrupted=False
                    try:
                        tables=json.loads(command(['docker','compose','exec','-T','detector','nft','-j','list','tables']))
                        if any(t.get('table',{}).get('name')=='ddos_guard' for t in tables.get('nftables',[])):
                            raise RuntimeError('Pre-trial guard exists; refusing to erase another controller state')
                        config=dict(version=version,policy=policies[version],bindings=bindings,
                                    directory=f'/experiment_results/live_experiments/{run_id}/{leaf}')
                        log=(directory/'controller.log').open('w')
                        proc=subprocess.Popen(['docker','compose','exec','-T','detector','python','-u','-c',CONTROLLER,json.dumps(config)],
                                              cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
                        deadline=time.monotonic()+40
                        while time.monotonic()<deadline:
                            if 'READY:' in (directory/'controller.log').read_text():break
                            if proc.poll() is not None:raise RuntimeError('Controller exited before READY')
                            time.sleep(.2)
                        else:raise TimeoutError('Controller READY timeout')
                        output=command(['docker','compose','exec','-T','attacker','python','-u','-c',GENERATOR,
                                        f'/experiments/{run_id}/{leaf}'],timeout=100)
                        (directory/'generator.log').write_text(output)
                        marker=json.loads((directory/'active.json').read_text());row.update(experiment_id=marker['experiment_id'],t0_ns=marker['t0_ns'])
                        response=directory/f"{marker['experiment_id']}.response.json"
                        deadline=time.monotonic()+15
                        while time.monotonic()<deadline:
                            if response.exists() and json.loads(response.read_text()).get('status') in ('complete','enforcement_failed'):break
                            if proc.poll() is not None:raise RuntimeError('Controller exited during observation')
                            time.sleep(.2)
                        if not response.exists():raise RuntimeError('No first matching LIMIT/BLOCK during workload +15s observation')
                        e=json.loads(response.read_text());row.update(first_action=e.get('first_action',''),t1_ns=e.get('t1_ns',''),t2_ns=e.get('t2_ns',''))
                        if e.get('status')!='complete':raise RuntimeError('Enforcement failed: '+str(e.get('error')))
                        if any(e.get(k)!=v for k,v in dict(threshold_version=policies[version]['version'],t_limit=policies[version]['t_limit'],t_block=policies[version]['t_block']).items()):raise RuntimeError('Frozen policy mismatch')
                        t0,t1,t2=[e[k] for k in ['t0_ns','t1_ns','t2_ns']]
                        if not 0<t0<=t1<=t2:raise RuntimeError('Invalid timestamps')
                        row.update(status='SUCCESS',detection_delay_ms=(t1-t0)/1e6,mitigation_ms=(t2-t1)/1e6,end_to_end_response_ms=(t2-t0)/1e6)
                    except BaseException as exc:
                        row['reason']=f'{type(exc).__name__}: {exc}'
                        interrupted=isinstance(exc,(KeyboardInterrupt,SystemExit))
                        if (directory/'active.json').exists():
                            marker=json.loads((directory/'active.json').read_text())
                            row.update(experiment_id=marker.get('experiment_id',''),t0_ns=marker.get('t0_ns',''))
                        (directory/'failure.json').write_text(json.dumps(dict(reason=row['reason']),indent=2))
                    finally:
                        if proc is not None:
                            try:
                                # Exact wrapper command + run-specific path selects only our process.
                                stop="import os,signal,sys; tag=sys.argv[1]; own=os.getpid(); matches=[int(p) for p in os.listdir('/proc') if p.isdigit() and int(p)!=own and b'timing-controller' in open('/proc/'+p+'/cmdline','rb').read() and tag.encode() in open('/proc/'+p+'/cmdline','rb').read()]; [os.kill(pid,signal.SIGTERM) for pid in matches]; print(matches)"
                                command(['docker','compose','exec','-T','detector','python','-c',stop,run_id])
                                proc.wait(timeout=15)
                                tables=json.loads(command(['docker','compose','exec','-T','detector','nft','-j','list','tables']))
                                if any(t.get('table',{}).get('name')=='ddos_guard' for t in tables.get('nftables',[])):raise RuntimeError('ddos_guard remains after controller shutdown')
                                row['cleanup_status']='OK'
                            except Exception as exc:
                                row.update(status='FAILED',cleanup_status='FAILED',reason=row['reason']+'; cleanup: '+str(exc))
                        if log:log.close()
                    rows.append(row);save(out,metadata,rows)
                    print(version,trial,row['status'],row['first_action'],row['reason'],flush=True)
                    if interrupted:raise KeyboardInterrupt
                    if row['cleanup_status']=='FAILED':raise RuntimeError('Stop benchmark after cleanup failure')
                    # TTL is currently 10s; read source for the exact current configured value.
                    import ast
                    tree=ast.parse((ROOT/'docker/detector/live_controller.py').read_text())
                    ttl=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='RULE_TTL' for t in n.targets))
                    time.sleep(ttl+2)
            metadata['status']='COMPLETED'
        except BaseException as exc:
            metadata.update(status='INTERRUPTED',error=f'{type(exc).__name__}: {exc}')
        finally:save(out,metadata,rows)
        print(out/'runtime_report.md')
        return 0 if metadata['status']=='COMPLETED' and all(r['status']=='SUCCESS' for r in rows) else 1


if __name__=='__main__':sys.exit(main())
