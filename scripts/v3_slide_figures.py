"""Four simple V3 presentation figures from verified evaluation/real timing CSVs."""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scientific_figures import ROOT, plt, sns, export, curves, sha, validate


def generate(runtime_dir):
    source=ROOT/'results/version_comparison';out=ROOT/'results/figures/v3';out.mkdir(parents=True,exist_ok=True)
    records=pd.read_csv(source/'scored_records.csv');policies=json.loads((source/'thresholds.json').read_text())
    validate(records,policies)
    if policies['V3']['status']!='evaluated':raise ValueError('No evaluated V3 policy')
    for name,value in policies['model_bindings'].items():
        if sha(ROOT/'results'/name)!=value:raise ValueError('Model artifact mismatch')
    if sha(ROOT/'data/processed/test.parquet')!=policies['test_sha256']:raise ValueError('Test data mismatch')
    records=records[records.partition=='evaluation'].copy()
    scores=records.score.to_numpy();y=records.y.to_numpy();p=policies['V3']
    actions=np.where(scores>p['t_block'],'BLOCK',np.where(scores>p['t_limit'],'LIMIT','PASS'))
    records['action']=actions;records.to_csv(out/'evaluation_source.csv',index=False)
    sns.set_theme(style='whitegrid',font='DejaVu Sans',context='paper',font_scale=1.2,
                  rc={'figure.facecolor':'white','axes.facecolor':'white','svg.fonttype':'none','pdf.fonttype':42})
    predicted=actions=='BLOCK'
    from sklearn.metrics import confusion_matrix
    matrix=confusion_matrix(y,predicted,labels=[0,1])
    labels=np.array([['TN — đúng BENIGN','FP — chặn nhầm'],['FN — chưa BLOCK','TP — chặn đúng']])
    annotations=np.array([[f'{labels[i,j]}\n{matrix[i,j]:,}' for j in range(2)] for i in range(2)])
    fig,ax=plt.subplots(figsize=(8,5.6),layout='constrained')
    # Color by row-normalized rate; annotations retain exact counts.
    normalized=matrix/matrix.sum(axis=1,keepdims=True)
    sns.heatmap(normalized,annot=annotations,fmt='',cmap='Blues',vmin=0,vmax=1,cbar_kws={'label':'Tỷ lệ trong mỗi nhãn thật'},
                xticklabels=['Không BLOCK','BLOCK'],yticklabels=['BENIGN','ATTACK'],ax=ax)
    ax.set(xlabel='Quyết định V3',ylabel='Nhãn thực tế',title=f'V3 — Ma trận nhầm lẫn (n={len(records):,})')
    fig.supxlabel('PASS/LIMIT = không BLOCK; FN có thể đã bị LIMIT. CIC offline, ngưỡng Docker đã đóng băng.',fontsize=9)
    export(fig,'v3_confusion_matrix',out)
    counts=[];fig,axes=plt.subplots(1,2,figsize=(11,4.7),layout='constrained')
    colors=['#31865b','#d69c20','#b64545']
    for ax,label,name in zip(axes,[0,1],['BENIGN','ATTACK']):
        values=[int(((y==label)&(actions==a)).sum()) for a in ['PASS','LIMIT','BLOCK']]
        rates=np.array(values)/(y==label).sum()*100
        ax.bar(['PASS','LIMIT','BLOCK'],rates,color=colors,width=.6)
        for i,(n,rate) in enumerate(zip(values,rates)):
            ax.text(i,rate+2,f'{rate:.4f}%\n(n={n:,})',ha='center',fontsize=10)
            counts.append(dict(true_label=name,action=['PASS','LIMIT','BLOCK'][i],count=n,percent=rate))
        ax.set(ylim=(0,115),ylabel='Tỷ lệ trong từng nhãn (%)',title=f'{name} (n={sum(values):,})')
        ax.grid(axis='x',visible=False)
    fig.suptitle('V3 — Xử lý traffic bình thường và tấn công')
    fig.supxlabel('CIC offline evaluation; ngưỡng V3 học từ Docker lab và giữ cố định.',fontsize=9)
    export(fig,'v3_action_rates',out);pd.DataFrame(counts).to_csv(out/'action_rates.csv',index=False)
    timing=pd.read_csv(runtime_dir/'runtime_metrics.csv');run=json.loads((runtime_dir/'run.json').read_text())
    if run['status']!='COMPLETED':raise ValueError('Timing run incomplete')
    if run['policies']['V3']['version']!=p['version']:raise ValueError('Timing and offline V3 version mismatch')
    trials=pd.read_csv(runtime_dir/'trials.csv');trials=trials[trials.version=='V3']
    if not (trials.cleanup_status=='OK').all():raise ValueError('Timing cleanup failure')
    selected=timing[(timing.version=='V3')&(timing.first_action=='ALL')]
    fig,axes=plt.subplots(1,3,figsize=(11,4.1),layout='constrained')
    for ax,metric,name in zip(axes,['detection_delay_ms','mitigation_ms','end_to_end_response_ms'],['Phát hiện','Cài luật','Tổng phản ứng']):
        row=selected[selected.metric==metric].iloc[0];value=float(row.mean_ms)
        ax.bar([name],[value],width=.4,color='#337ca0')
        ax.set(ylim=(0,value*1.3),ylabel='Thời gian trung bình (ms)')
        ax.text(0,value*1.04,f'{value:,.2f} ms',ha='center',fontsize=12)
        ax.grid(axis='x',visible=False)
    fig.suptitle(f"V3 — Thời gian phản ứng trung bình ({int(selected.iloc[0].successful)} lượt thành công)")
    fig.supxlabel('Docker lab; đến LIMIT/BLOCK đầu tiên. Ba ô dùng thang trục dọc riêng; đọc giá trị, không so chiều cao cột.',fontsize=9)
    export(fig,'v3_response_time_mean',out);selected.to_csv(out/'runtime_source.csv',index=False)
    roc,pr,metrics=curves(records)
    fig,axes=plt.subplots(1,2,figsize=(11,4.6),layout='constrained')
    axes[0].plot(roc.fpr,roc.tpr,lw=2,label=f"ROC-AUC = {metrics['roc_auc']:.6f}")
    axes[0].set(xlabel='FPR — tỷ lệ báo nhầm BENIGN',ylabel='TPR / Recall',title='ROC',xlim=(0,1),ylim=(0,1.02))
    axes[1].step(pr.recall,pr.precision,where='post',lw=2,label=f"AP = {metrics['pr_auc_average_precision']:.6f}")
    axes[1].set(xlabel='Recall — tỷ lệ phát hiện ATTACK',ylabel='Precision — độ chính xác cảnh báo',title='Precision–Recall',xlim=(0,1),ylim=(0,1.02))
    for ax in axes:ax.legend(loc='lower left',fontsize=9)
    fig.suptitle(f'V3 — Khả năng phân biệt của MLP trên CIC evaluation (n={len(records):,})')
    fig.supxlabel('Tính từ score liên tục, quét ngưỡng; không phải độ chính xác live hay bằng chứng lợi ích riêng của adapt.',fontsize=9)
    export(fig,'v3_roc_pr',out)
    roc.to_csv(out/'roc_points.csv',index=False);pr.to_csv(out/'pr_points.csv',index=False)
    pd.DataFrame(matrix,index=['BENIGN','ATTACK'],columns=['not_block','block']).to_csv(out/'confusion_source.csv')
    (out/'manifest.json').write_text(json.dumps(dict(metrics=metrics,policy=p,runtime_run=run['run_id'],
        sources={str(path):sha(path) for path in [source/'scored_records.csv',source/'thresholds.json',runtime_dir/'runtime_metrics.csv',runtime_dir/'trials.csv']},
        notes=['Four figures use V3 labels only. ROC/PR measures shared MLP scores, not a benefit unique to adaptive thresholds.',
               'Offline figures use CIC evaluation excluding calibration; runtime is real Docker lab.']),indent=2,ensure_ascii=False)+'\n')
    print(out);print(json.dumps(metrics,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime-dir',type=Path,default=ROOT/'results/response_time_benchmark/timing_1796364654349787362_b07f20bd')
    generate(parser.parse_args().runtime_dir)
