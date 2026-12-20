"""Headless scientific figures from real saved MLP scores and frozen thresholds.

No inference, training or threshold selection occurs in this module.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile

os.environ.setdefault('MPLCONFIGDIR', str(Path(tempfile.gettempdir())/'ddos-matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.metrics import roc_curve, precision_recall_curve, roc_auc_score, average_precision_score

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate(records, thresholds):
    required={'record_position','partition','y','family','score'}
    if not required <= set(records): raise ValueError(f'Missing columns: {required-set(records)}')
    if records.empty or records.record_position.duplicated().any(): raise ValueError('Empty or duplicate score records')
    if not records.y.isin([0,1]).all(): raise ValueError('Labels must be BENIGN=0, ATTACK=1')
    if not records.partition.isin(['calibration','evaluation']).all(): raise ValueError('Unknown partition')
    values=records.score.to_numpy(dtype=float)
    if not np.isfinite(values).all() or ((values<0)|(values>1)).any(): raise ValueError('Invalid MLP scores')
    if not (records.loc[records.partition=='calibration','y']==0).all(): raise ValueError('Calibration contains ATTACK')
    for part in ['calibration','evaluation']:
        subset=records[records.partition==part]
        if len(subset)!=thresholds[part]['records']: raise ValueError(f'{part} count mismatch')
        for label,name in [(0,'BENIGN'),(1,'ATTACK')]:
            if int((subset.y==label).sum())!=thresholds[part][name]: raise ValueError(f'{part} label counts mismatch')
    for v in ['V2','V3']:
        if v=='V3' and thresholds.get(v,{}).get('status')!='evaluated': continue
        policy=thresholds[v]
        if not 0<=policy['t_limit']<=policy['t_block']<=1: raise ValueError('Invalid frozen thresholds')


def curves(records):
    y=records.y.to_numpy();scores=records.score.to_numpy()
    if len(np.unique(y))!=2: raise ValueError('ROC/PR require both classes')
    fpr,tpr,cutoff=roc_curve(y,scores,drop_intermediate=False)
    precision,recall,pr_cutoff=precision_recall_curve(y,scores,drop_intermediate=False)
    return (pd.DataFrame(dict(fpr=fpr,tpr=tpr,threshold=cutoff)),
            pd.DataFrame(dict(recall=recall,precision=precision,threshold=np.r_[pr_cutoff,np.nan])),
            dict(roc_auc=float(roc_auc_score(y,scores)),pr_auc_average_precision=float(average_precision_score(y,scores)),
                 records=len(records),BENIGN=int((y==0).sum()),ATTACK=int((y==1).sum())))


def histogram(records, edges):
    rows=[]
    for label,name in [(0,'BENIGN'),(1,'ATTACK')]:
        values=records.loc[records.y==label,'score'].to_numpy()
        counts,_=np.histogram(values,bins=edges)
        for lo,hi,n in zip(edges[:-1],edges[1:],counts):
            rows.append(dict(label=name,bin_left=lo,bin_right=hi,count=int(n),class_size=len(values),
                             probability=float(n/len(values)),density=float(n/(len(values)*(hi-lo)))))
    return pd.DataFrame(rows)


def export(fig, stem, output):
    for extension in ['png','svg','pdf']:
        fig.savefig(output/f'{stem}.{extension}',dpi=300,facecolor='white',bbox_inches='tight')
    plt.close(fig)


def draw_regions(ax, lo, hi, limit, block):
    colors=['#edf5ee','#fff4d6','#fbecec']
    for left,right,color in [(lo,min(limit,hi),colors[0]),(max(lo,limit),min(block,hi),colors[1]),(max(lo,block),hi,colors[2])]:
        if left<right: ax.axvspan(left,right,color=color,zorder=0)
    ax.axvline(limit,color='#886000',linestyle='--',linewidth=1.6,label=f'P95 = {limit:.8g}')
    ax.axvline(block,color='#a12424',linestyle=':',linewidth=1.8,label=f'P99 = {block:.8g}')
    ax.set_xlim(lo,hi)


def generate(input_directory, output):
    input_directory=Path(input_directory);output=Path(output);output.mkdir(parents=True,exist_ok=True)
    source=input_directory/'scored_records.csv';policy_path=input_directory/'thresholds.json'
    records=pd.read_csv(source);thresholds=json.loads(policy_path.read_text());validate(records,thresholds)
    # Verify saved scores against the immutable dataset identity/labels and artifact hashes.
    dataset=ROOT/'data/processed/test.parquet'
    if sha(dataset)!=thresholds['test_sha256']: raise ValueError('Dataset hash mismatch')
    for name,expected in thresholds['model_bindings'].items():
        if sha(ROOT/'results'/name)!=expected: raise ValueError(f'Model/scaler/features hash mismatch: {name}')
    reference=pd.read_parquet(dataset,columns=['y','family'])
    positions=records.record_position.to_numpy()
    if not np.array_equal(positions,np.arange(len(reference))): raise ValueError('Score rows must cover the full test in original order')
    if not np.array_equal(records.y,reference.y) or not np.array_equal(records.family,reference.family):
        raise ValueError('Saved labels/family differ from test records')
    records.to_csv(output/'source_scores.csv',index=False)
    (output/'source_thresholds.json').write_text(json.dumps(thresholds,indent=2,ensure_ascii=False)+'\n')
    sns.set_theme(style='whitegrid',context='paper',font='DejaVu Sans',font_scale=1.15,
                  rc={'axes.facecolor':'white','figure.facecolor':'white','grid.alpha':.25,'svg.fonttype':'none','pdf.fonttype':42})
    metrics={};files=[]
    for scope,subset in [('test',records),('evaluation',records[records.partition=='evaluation'])]:
        roc,pr,metric=curves(subset);metrics[scope]=metric
        roc.to_csv(output/f'roc_{scope}_points.csv',index=False)
        pr.to_csv(output/f'pr_{scope}_points.csv',index=False)
        fig,axes=plt.subplots(1,2,figsize=(11.8,4.5),layout='constrained')
        axes[0].plot(roc.fpr,roc.tpr,color='#24679b',lw=2,label=f"ROC-AUC = {metric['roc_auc']:.6f}")
        axes[0].set(xlabel='False positive rate',ylabel='True positive rate (recall)',title='ROC curve',xlim=(0,1),ylim=(0,1.02))
        axes[1].step(pr.recall,pr.precision,where='post',color='#24679b',lw=2,
                     label=f"PR-AUC (AP) = {metric['pr_auc_average_precision']:.6f}")
        axes[1].set(xlabel='Recall',ylabel='Precision',title='Precision–recall curve',xlim=(0,1),ylim=(0,1.02))
        for ax in axes: ax.legend(loc='lower left',fontsize=9)
        fig.suptitle(f"MLP — CIC-DDoS2019 {scope} (n={len(subset):,})\nSingle score model shared by V1 / V2 / V3",fontsize=12)
        stem=f'roc_pr_{scope}';export(fig,stem,output);files.append(stem)
    policies=[('V2',thresholds['V2'])]
    if thresholds.get('V3',{}).get('status')=='evaluated': policies.append(('V3',thresholds['V3']))
    pd.DataFrame([dict(version=name,t_limit=p['t_limit'],t_block=p['t_block'],
                       calibration_source='CIC offline BENIGN' if name=='V2' else p.get('calibration_source','Docker live BENIGN'))
                  for name,p in policies]).to_csv(output/'plotted_thresholds.csv',index=False)
    subset=records[records.partition=='evaluation']
    zoom_hi=min(1,max(p['t_block'] for _,p in policies)*1.8)
    if zoom_hi==0: zoom_hi=.05
    edges_full=np.linspace(0,1,101);edges_zoom=np.linspace(0,zoom_hi,121)
    full=histogram(subset,edges_full);zoom=histogram(subset,edges_zoom)
    full.to_csv(output/'score_histogram_evaluation.csv',index=False)
    zoom.to_csv(output/'score_histogram_threshold_zoom.csv',index=False)
    palette=sns.color_palette('colorblind',2)
    fig,axes=plt.subplots(len(policies),2,figsize=(12,4.3*len(policies)),squeeze=False,layout='constrained')
    for row,(name,p) in enumerate(policies):
        for col,(data,edges) in enumerate([(full,edges_full),(zoom,edges_zoom)]):
            ax=axes[row,col];draw_regions(ax,float(edges[0]),float(edges[-1]),p['t_limit'],p['t_block'])
            for color,label in zip(palette,['BENIGN','ATTACK']):
                part=data[data.label==label]
                ax.stairs(part.density.to_numpy(),edges,color=color,linewidth=1.6,label=label,zorder=3)
            ax.set(xlabel='MLP score',ylabel='Within-class probability density',
                   title=f"{name}: {'full range' if col==0 else 'threshold zoom'}")
            ax.ticklabel_format(axis='x',style='plain',useOffset=False)
            ax.legend(fontsize=8,loc='upper right')
        subtitle='P95/P99 from CIC BENIGN calibration (fixed)' if name=='V2' else 'Frozen live-adapt policy; Docker calibration → CIC evaluation'
        axes[row,0].set_title(axes[row,0].get_title()+'\n'+subtitle,fontsize=10)
    fig.suptitle(f'MLP scores on the SAME CIC evaluation records (n={len(subset):,})\nEach class normalized separately; zoom uses the original class denominator',fontsize=12)
    fig.legend(handles=[Patch(facecolor=c,label=n) for c,n in zip(['#edf5ee','#fff4d6','#fbecec'],['PASS: score ≤ P95','LIMIT: P95 < score ≤ P99','BLOCK: score > P99'])],loc='outside lower center',ncol=3,fontsize=9)
    export(fig,'score_distribution_thresholds',output);files.append('score_distribution_thresholds')
    metadata=dict(generated_at=datetime.now(timezone.utc).isoformat(),source_scores=str(source),source_scores_sha256=sha(source),
                  source_thresholds_sha256=sha(policy_path),metrics=metrics,figures=files,backend=matplotlib.get_backend(),dpi=300,
                  normalization='count / (total class records * bin width); zoom NOT conditionally renormalized',
                  threshold_selection='none; frozen thresholds read from evaluation artifacts',
                  notes=['Full test curves include calibration records; evaluation curves exclude calibration and match comparison metrics.',
                         'PR-AUC label denotes sklearn average precision, not trapezoidal integration.',
                         'V2 vs V3 shows frozen pre/post policy positions; calibration cohorts/domains differ, not a paired same-domain adaptation study.',
                         'V3 P95/P99 refer to Docker calibration scores, not quantiles recalculated on plotted evaluation scores.'])
    (output/'figure_manifest.json').write_text(json.dumps(metadata,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
    print('Figures:',output)
    print(json.dumps(metrics,indent=2))
    return metadata


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input-dir',type=Path,default=ROOT/'results/version_comparison')
    p.add_argument('--output-dir',type=Path,default=ROOT/'results/figures')
    args=p.parse_args();generate(args.input_dir,args.output_dir)


if __name__=='__main__':main()
