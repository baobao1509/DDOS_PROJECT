"""Reproducible frozen-policy offline comparison; never trains or edits live state."""
import argparse
import hashlib
import json
import platform
from datetime import datetime, timezone
from importlib.metadata import version as package_version
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, roc_auc_score, average_precision_score

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def divide(a, b):
    return float(a / b) if b else None


def classification(y, scores, predicted):
    tn, fp, fn, tp = map(int, confusion_matrix(y, predicted, labels=[0, 1]).ravel())
    return dict(accuracy=divide(tp+tn, len(y)), precision=divide(tp, tp+fp),
                recall=divide(tp, tp+fn), f1_score=divide(2*tp, 2*tp+fp+fn),
                roc_auc=float(roc_auc_score(y, scores)) if len(np.unique(y))==2 else None,
                pr_auc=float(average_precision_score(y, scores)) if len(np.unique(y))==2 else None,
                TP=tp, TN=tn, FP=fp, FN=fn, FPR=divide(fp, fp+tn), FNR=divide(fn, fn+tp))


def split_calibration(frame):
    # Preserve the existing offline v2 protocol, select without inspecting scores.
    benign = np.flatnonzero(frame.y.to_numpy()==0)
    stamps = pd.to_datetime(frame.Timestamp, errors='raise')
    if stamps.isna().any(): raise ValueError('Missing Timestamp')
    order = benign[np.argsort(stamps.to_numpy()[benign], kind='stable')]
    n = int(len(order)*.10)
    if n < 1: raise ValueError('Insufficient benign calibration records')
    calibration = np.zeros(len(frame), dtype=bool)
    calibration[order[:n]] = True
    return calibration, ~calibration


def actions(scores, limit, block):
    return np.where(scores > block, 'BLOCK', np.where(scores > limit, 'LIMIT', 'PASS'))


def counts(frame):
    return dict(records=len(frame), BENIGN=int((frame.y==0).sum()), ATTACK=int((frame.y==1).sum()),
                families={str(k):int(v) for k,v in frame.family.value_counts().items()})


def table(frame):
    if frame.empty: return 'N/A'
    cols=list(frame.columns)
    def fmt(x):
        if pd.isna(x): return 'N/A'
        return f'{x:.8f}' if isinstance(x, (float, np.floating)) else str(x).replace('|','/').replace('\n',' ')
    return '\n'.join(['| '+' | '.join(cols)+' |', '| '+' | '.join(['---']*len(cols))+' |']+
                     ['| '+' | '.join(fmt(x) for x in row)+' |' for row in frame.itertuples(index=False,name=None)])


def frozen_adaptive_policy(directory, bindings):
    """Read approved policy without starting adapter or touching its state."""
    path = directory/'active.json'
    policy = json.loads(path.read_text())
    version = policy.get('version', '')
    import re
    if not re.fullmatch(r'adapt_[0-9]+_[0-9a-f]{8}', version):
        raise ValueError('Invalid saved adaptive version')
    saved = json.loads((directory/'versions'/f'{version}.json').read_text())
    if saved != policy or policy.get('accepted') is not True or policy.get('bindings') != bindings:
        raise ValueError('Adaptive approval/version/model binding mismatch')
    if (policy.get('label_source') != 'operator_controlled_lab_benign'
            or policy.get('validation_snapshots', 0) < 100
            or policy.get('validation_flows', 0) < 50
            or policy.get('validation_false_block_rate', 1) > .015
            or not 0 <= policy['t_limit'] <= policy['t_block'] <= .5):
        raise ValueError('Saved adaptive policy does not pass existing safety checks')
    return dict(status='evaluated', version=version, t_limit=policy['t_limit'], t_block=policy['t_block'],
                source=str(path), sha256=sha(path), approved_ns=policy['approved_ns'],
                calibration_source='operator-controlled Docker live BENIGN; separate from CIC dataset',
                calibration_records=policy.get('training_samples'), validation_records=policy['validation_snapshots'],
                evaluation_scope='frozen Docker-to-CIC transfer; not same-domain adaptive improvement evidence',
                label_runs=policy.get('label_runs', []), bindings_match=True)


def runtime(out):
    source=ROOT/'results/live_experiments.csv'
    rows=[]; exclusions=[]
    if not source.exists(): return pd.DataFrame(), ['No live experiment CSV']
    data=pd.read_csv(source)
    for _,r in data.iterrows():
        path=ROOT/'results/live_experiments'/f"{r.experiment_id}.response.json"
        if not path.exists():
            exclusions.append(f'{r.experiment_id}: thiếu response policy metadata'); continue
        e=json.loads(path.read_text())
        version=e.get('threshold_version','')
        policy='V2' if version=='offline_v2_10pct' else ('V3' if version.startswith('adapt_') else None)
        if e.get('status')!='complete' or policy is None or any(int(e.get(k,-1))!=int(r[k]) for k in ['t0_ns','t1_ns','t2_ns']):
            exclusions.append(f'{r.experiment_id}: metadata/status/timestamps không đủ xác minh'); continue
        if not 0<int(r.t0_ns)<=int(r.t1_ns)<=int(r.t2_ns):
            exclusions.append(f'{r.experiment_id}: timestamps không hợp lệ'); continue
        for metric,ns in [('detection_delay_ms',int(r.t1_ns)-int(r.t0_ns)),
                          ('mitigation_ms',int(r.t2_ns)-int(r.t1_ns)),
                          ('end_to_end_response_ms',int(r.t2_ns)-int(r.t0_ns))]:
            rows.append(dict(version=policy,threshold_version=version,experiment_id=r.experiment_id,
                             metric=metric,value_ms=ns/1e6,response_sha256=sha(path)))
    raw=pd.DataFrame(rows)
    if raw.empty: return raw,exclusions
    raw.to_csv(out/'runtime_observations.csv',index=False)
    summary=[]
    for (v,p,m),g in raw.groupby(['version','threshold_version','metric']):
        a=g.value_ms.to_numpy()
        summary.append(dict(version=v,threshold_version=p,metric=m,n=len(a),mean_ms=float(a.mean()),
                            median_ms=float(np.median(a)),p95_ms=float(np.quantile(a,.95)),
                            p99_ms=float(np.quantile(a,.99)),scope='historical unpaired lab runs; not controlled V1/V2/V3 comparison'))
    result=pd.DataFrame(summary);result.to_csv(out/'runtime_metrics.csv',index=False)
    return result,exclusions


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'results/version_comparison')
    args=parser.parse_args();out=args.output;out.mkdir(parents=True,exist_ok=True)
    model_dir=ROOT/'results'
    bindings={n:sha(model_dir/n) for n in ['mlp_model.keras','mlp_scaler.joblib','mlp_features.json']}
    print('Đọc dữ liệu và suy luận MLP thật, không train/fit/calibrate live',flush=True)
    # Reuse existing strict artifact/data validation and scaler/model inference.
    from variant_v2_mlp import load_inputs, calibrate
    y,score,_=load_inputs()
    frame=pd.read_parquet(ROOT/'data/processed/test.parquet')
    if not np.array_equal(y,frame.y.to_numpy()): raise ValueError('Data alignment mismatch')
    cal,ev=split_calibration(frame)
    # Thresholds freeze BEFORE any evaluation metric is computed.
    limit,block,diagnostics=calibrate(score[cal])
    thresholds=dict(generated_at=datetime.now(timezone.utc).isoformat(),
                    environment=dict(python=platform.python_version(),packages={p:package_version(p) for p in ['numpy','pandas','scikit-learn','tensorflow']}),
                    protocol='Existing offline v2: earliest 10% BENIGN by Timestamp; exclude calibration BENIGN, retain all ATTACK',
                    selection_fraction=.10,quantile_method='linear',strict_comparison='>',
                    model_bindings=bindings,test_sha256=sha(ROOT/'data/processed/test.parquet'),
                    calibration=counts(frame[cal]),evaluation=counts(frame[ev]),
                    calibration_positions_sha256=hashlib.sha256(np.flatnonzero(cal).tobytes()).hexdigest(),
                    V1=dict(status='evaluated',t_limit=None,t_block=.5,source='predefined 0.5'),
                    V2=dict(status='evaluated',t_limit=limit,t_block=block,source='test.parquet calibration subset only',diagnostics=diagnostics),
                    V3=dict(status='not_evaluated',reason='Only Docker-lab calibration policy available; no independent labeled live evaluation shared by all versions. Offline transfer would confound domain and calibration source.'))
    thresholds['V3'] = frozen_adaptive_policy(model_dir/'live_adapt', bindings)
    (out/'thresholds.json').write_text(json.dumps(thresholds,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
    positions=pd.DataFrame(dict(record_position=np.arange(len(frame)),partition=np.where(cal,'calibration','evaluation')))
    positions.to_csv(out/'split_manifest.csv',index=False)
    pd.DataFrame(dict(record_position=np.arange(len(frame)),partition=np.where(cal,'calibration','evaluation'),
                      y=frame.y.to_numpy(),family=frame.family.to_numpy(),score=score)).to_csv(out/'scored_records.csv',index=False)
    y=y[ev];score=score[ev];evaluated=frame.loc[ev].reset_index(drop=True)
    families=sorted(set(pd.read_parquet(ROOT/'data/processed/train.parquet',columns=['family']).family)|set(frame.family))
    families=[f for f in families if f!='BENIGN']
    classes=[];mitigations=[];family_rows=[]
    for version,decisions in [('V1',actions(score,.5,.5)),('V2',actions(score,limit,block)),('V3',actions(score,thresholds['V3']['t_limit'],thresholds['V3']['t_block']))]:
        status='evaluated' if decisions is not None else 'N/A: insufficient comparable V3 evaluation'
        for convention in ['A','B']:
            metrics=classification(y,score,decisions!='PASS' if convention=='A' else decisions=='BLOCK') if decisions is not None else {k:None for k in ['accuracy','precision','recall','f1_score','roc_auc','pr_auc','TP','TN','FP','FN','FPR','FNR']}
            classes.append(dict(version=version,convention=convention,status=status,**metrics))
        m=dict(version=version,status=status)
        for label,name in [(0,'benign'),(1,'attack')]:
            mask=y==label;den=int(mask.sum())
            for action in ['PASS','LIMIT','BLOCK']:
                n=int(((decisions==action)&mask).sum()) if decisions is not None else None
                m[f'{name}_{action.lower()}_count']=n
                m[f'{name}_{action.lower()}_rate']=divide(n,den) if n is not None else None
        m['false_block_rate']=m['benign_block_rate']
        m['benign_limit_or_block_rate']=m['benign_limit_rate']+m['benign_block_rate'] if decisions is not None else None
        mitigations.append(m)
        for family in families:
            mask=evaluated.family.to_numpy()==family;n=int(mask.sum())
            for convention in ['A','B']:
                recalled=(decisions!='PASS' if convention=='A' else decisions=='BLOCK') if decisions is not None else None
                family_rows.append(dict(version=version,convention=convention,family=family,n_samples=n,
                                        recall=divide(int((recalled&mask).sum()),n) if n and recalled is not None else None,
                                        attack_block_rate=divide(int(((decisions=='BLOCK')&mask).sum()),n) if n and decisions is not None else None,
                                        status='absent: N/A' if not n else status))
    classification_df=pd.DataFrame(classes);mitigation_df=pd.DataFrame(mitigations);family_df=pd.DataFrame(family_rows)
    for name,df in [('classification_metrics',classification_df),('mitigation_metrics',mitigation_df),
                    ('confusion_matrices',classification_df[['version','convention','status','TP','TN','FP','FN']]),('per_family_metrics',family_df)]:
        df.to_csv(out/f'{name}.csv',index=False,na_rep='N/A')
    runtime_df,excluded=runtime(out)
    winners=[]
    for convention in ['A','B']:
        subset=classification_df[(classification_df.convention==convention)&(classification_df.status=='evaluated')]
        for metric in ['accuracy','precision','recall','f1_score','roc_auc','pr_auc','FPR','FNR']:
            best=subset[metric].min() if metric in ['FPR','FNR'] else subset[metric].max()
            names=subset.loc[np.isclose(subset[metric].astype(float),float(best),rtol=0,atol=1e-12),'version'].tolist()
            winners.append(dict(convention=convention,metric=metric,best_versions=', '.join(names),value=best))
    for metric in ['attack_block_rate','attack_limit_rate','attack_pass_rate','false_block_rate','benign_pass_rate','benign_limit_rate','benign_limit_or_block_rate']:
        subset=mitigation_df[mitigation_df.status=='evaluated']
        if metric in ['attack_limit_rate','benign_limit_rate']:
            winners.append(dict(convention='mitigation',metric=metric,best_versions='Không có hướng tốt nhất độc lập',value=None));continue
        best=subset[metric].max() if metric in ['attack_block_rate','benign_pass_rate'] else subset[metric].min()
        names=subset.loc[np.isclose(subset[metric].astype(float),float(best),rtol=0,atol=1e-12),'version'].tolist()
        winners.append(dict(convention='mitigation',metric=metric,best_versions=', '.join(names),value=best))
    report=['# So sánh V1 / V2 / V3','',
            '## Protocol và dữ liệu','',json.dumps({k:thresholds[k] for k in ['protocol','calibration','evaluation']},ensure_ascii=False,indent=2),'',
            'Calibration và evaluation được chọn trước khi tính metric; không dùng score/nhãn ATTACK evaluation để chọn ngưỡng. Ngưỡng đóng băng trước đánh giá. V1/V2 dùng cùng record và cùng score. Không retrain MLP hoặc fit scaler.',
            'Đây là retrospective offline protocol kế thừa v2, giữ cả ATTACK trước thời điểm calibration kết thúc; không phải đánh giá prospective chỉ trên tương lai. Tập test này đã được xem trong các thí nghiệm trước nên không phải holdout hoàn toàn mới.',
            'V1/V2/V3 dùng cùng evaluation và score. V2 calibration từ CIC offline; V3 dùng version đã duyệt học từ Docker live, đọc-only và đóng băng trước metrics. Bảng V3 là phép đo chuyển miền Docker → CIC, không chứng minh cải thiện do thích ứng cùng miền. Dữ liệu workload Docker không phải record CIC calibration/evaluation. Không cập nhật adapter bằng evaluation.',
            '','## Ngưỡng','',json.dumps({v:thresholds[v] for v in ['V1','V2','V3']},ensure_ascii=False,indent=2),'',
            '## Classification — quy ước A','PASS=BENIGN; LIMIT hoặc BLOCK=ATTACK. V1 chỉ PASS/BLOCK.',
            table(classification_df[classification_df.convention=='A']),'',
            '## Classification — quy ước B','PASS hoặc LIMIT=BENIGN; BLOCK=ATTACK.',table(classification_df[classification_df.convention=='B']),'',
            '## Mitigation',table(mitigation_df),'','## Confusion matrices',table(classification_df[['version','convention','TP','TN','FP','FN']]),'',
            '## Theo family',table(family_df),'',
            'Family hiếm vẫn giữ nguyên số mẫu, không gộp để làm đẹp. Family chỉ xuất hiện trong train được ghi n_samples=0 và N/A. Recall family theo A/B; block rate không phụ thuộc quy ước.',
            '','## Công thức',
            '- TP/FP: dự đoán ATTACK trên nhãn ATTACK/BENIGN; TN/FN: dự đoán BENIGN trên nhãn BENIGN/ATTACK.',
            '- Accuracy=(TP+TN)/N; Precision=TP/(TP+FP); Recall=TP/(TP+FN); F1=2TP/(2TP+FP+FN).',
            '- FPR=FP/(FP+TN); FNR=FN/(FN+TP). Mẫu số 0 → N/A.',
            '- ROC-AUC tính từ score sigmoid nguyên gốc; PR-AUC là average precision của sklearn, không phải diện tích trapezoid. Không tính AUC từ quyết định threshold.',
            '- Attack action rate = số ATTACK nhận action / tổng ATTACK; benign action rate = số BENIGN nhận action / tổng BENIGN.',
            '- False Block Rate=BENIGN BLOCK/tổng BENIGN; Benign LIMIT-or-BLOCK Rate=(BENIGN LIMIT+BLOCK)/tổng BENIGN. FPR(A) khác False Block Rate; FPR(B) bằng False Block Rate.',
            '- Tất cả tỷ lệ CSV là 0–1; nhân 100 để trình bày %. Record offline là dataset flow record; không gọi snapshot live là unique flow.',
            '','## Tốt nhất trong các phiên bản đủ dữ liệu',table(pd.DataFrame(winners)),
            'Ranking chỉ mô tả các policy đã đóng băng trên tập này; nguồn calibration V2/V3 khác miền nên không kết luận cơ chế nào tốt hơn một cách nhân quả. Không có phiên bản tốt nhất toàn diện. LIMIT rate không có hướng tối ưu duy nhất. Cùng MLP/score/evaluation thì AUC bằng nhau, thay ngưỡng không cải thiện AUC.',
            'Ngưỡng thấp làm tăng số phát hiện/tác động lên attack đồng thời có thể tăng tác động lên benign. Cần đọc Recall cùng FPR và False Block Rate, tránh dùng Accuracy riêng vì lệch nhãn.',
            '','## Runtime lịch sử (không phải benchmark đối chứng)',table(runtime_df),
            'Chỉ tổng hợp experiment có response complete, policy metadata và timestamps khớp CSV. Mean/Median/P95/P99 từ thời gian thực, quantile linear. Không có runtime V1 nếu chưa đo. Không chọn phiên bản thắng runtime từ các lượt không ghép cặp.',
            'Các dòng bị loại: '+('; '.join(excluded) or 'Không có'),
            '','## Thực nghiệm bổ sung để xác minh V3 cùng miền',
            '1. Thu calibration BENIGN Docker có kiểm soát và validation tách flow identity bằng adapter hiện có. Giữ nguyên safety checks và artifacts MLP.',
            '2. Đóng băng version V3 đã được duyệt, lưu hash, manifest/identity của calibration và validation.',
            '3. Thu evaluation mới có nhãn BENIGN/ATTACK, nhiều family, flow/session/source-port tách biệt calibration/validation. Lưu 65 features thật, identity, nhãn do nguồn workload xác minh; không tự gán nhãn bằng model.',
            '4. Chạy một lần MLP trên evaluation, đánh giá ba policy đã đóng băng trên chính tập đó; không dùng evaluation cập nhật adapter. Đánh giá classification không bị firewall làm mất mẫu.',
            '5. Nếu so runtime: replay workload tương đương trong các lượt riêng được reset có kiểm soát cho V1/V2/V3; lặp đủ lần, lưu policy version và T0/T1/T2, không tái sử dụng sensor history làm sample mới.',
            'Việc dùng ngưỡng Docker V3 lên CIC offline chỉ có thể là thí nghiệm transfer riêng, không chứng minh lợi ích thích ứng cùng miền. Chưa chạy workload hoặc sửa live state trong script này.',
            '','## Tái lập','```bash','cd ~/ddos-project','.venv/bin/python scripts/compare_versions.py','```',
            'Kết quả V1 khác bảng baseline toàn test vì cả V1/V2 ở đây loại cùng 5.163 BENIGN calibration; không trộn metric của hai tập evaluation.',
            'Script: scripts/compare_versions.py; inference/calibration tái sử dụng scripts/variant_v2_mlp.py. split_manifest.csv lưu vị trí record theo partition; thresholds.json lưu hash dữ liệu/model và nguồn ngưỡng.']
    (out/'evaluation_report.md').write_text('\n\n'.join(report)+'\n')
    if any(sha(model_dir/n)!=h for n,h in bindings.items()):
        raise RuntimeError('Artifact changed during evaluation')
    print(table(classification_df[['version','convention','accuracy','precision','recall','f1_score','roc_auc','pr_auc']]))
    print('Report:',out/'evaluation_report.md')
    from scientific_figures import generate
    generate(out, ROOT/'results/figures')


if __name__=='__main__':main()
