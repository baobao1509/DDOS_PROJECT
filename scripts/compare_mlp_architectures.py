"""Evaluate previously trained architectures on the same test, frozen threshold .5.

Does not train, tune thresholds, change selection or replace the live model.
"""
import argparse
import json
from pathlib import Path
import os
import tempfile

os.environ.setdefault('MPLCONFIGDIR',str(Path(tempfile.gettempdir())/'ddos-matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import joblib
import numpy as np
import pandas as pd
from mlp import ROOT, prepare_data, evaluate
from mlp_100_50_25 import sha


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--search-dir',type=Path,required=True,help='Completed search with protocol.json and selected.json')
    args=parser.parse_args();directory=args.search_dir.resolve()
    protocol=json.loads((directory/'protocol.json').read_text())
    selection=json.loads((directory/'selected.json').read_text())
    validation=pd.read_csv(directory/'validation_search.csv')
    expected=['-'.join(map(str,w)) for w in protocol['candidates']]
    if set(expected)!=set(validation.architecture):raise ValueError('Incomplete architecture search')
    best=validation.sort_values(['best_validation_loss','parameters']).iloc[0].architecture
    if best!=selection['architecture']:raise ValueError('Saved selection differs from validation ranking')
    for p,h in protocol['protected_hashes'].items():
        if sha(Path(p))!=h:raise ValueError('Protected reference artifact differs: '+p)
    out=ROOT/'results/architecture_comparison'/directory.name;out.mkdir(parents=True,exist_ok=True)
    features=json.loads((ROOT/'results/mlp_features.json').read_text())
    scaler=joblib.load(ROOT/'results/mlp_scaler.joblib')
    if list(scaler.feature_names_in_)!=features:raise ValueError('Scaler/features mismatch')
    frame=pd.read_parquet(ROOT/'data/processed/test.parquet')
    x,y,dropped=prepare_data(frame,features,'test')
    if dropped:raise ValueError('Do not silently change evaluation population')
    x=scaler.transform(x).astype(np.float32)
    if not np.isfinite(x).all():raise ValueError('Invalid scaled input')
    import tensorflow as tf
    rows=[];scores_out=pd.DataFrame(dict(record_position=np.arange(len(y)),y_true=y))
    hashes={};original_shapes={}
    for name in expected:
        path=directory/f'{name}.keras';hashes[name]=sha(path)
        model=tf.keras.models.load_model(path,compile=False)
        actual=[layer.units for layer in model.layers if isinstance(layer,tf.keras.layers.Dense)]
        if actual!=[int(v) for v in name.split('-')]+[1] or tuple(model.input_shape[1:])!=(65,):
            raise ValueError('Architecture mismatch: '+name)
        history=pd.read_csv(directory/f'{name}_history.csv')
        v=validation[validation.architecture==name].iloc[0]
        if not np.isclose(history.val_loss.min(),v.best_validation_loss,rtol=0,atol=1e-10):raise ValueError('Validation log mismatch')
        score=model.predict(x,batch_size=1024,verbose=0).ravel()
        if len(score)!=len(y) or not np.isfinite(score).all() or ((score<0)|(score>1)).any():raise ValueError('Invalid model output')
        scores_out[name]=score
        metrics=evaluate(y,score);cm=metrics.pop('confusion_matrix')
        rows.append(dict(architecture=name,selected_by_validation=name==best,parameters=model.count_params(),
                         best_validation_loss=float(v.best_validation_loss),accuracy=(cm['TP']+cm['TN'])/len(y),
                         **metrics,**cm,threshold=.5,test_records=len(y),epochs_run=int(v.epochs_run)))
    table=pd.DataFrame(rows);table.to_csv(out/'architecture_metrics.csv',index=False)
    scores_out.to_csv(out/'test_scores.csv',index=False)
    columns=['architecture','accuracy','precision','recall','f1','false_block_rate']
    display=table[columns].copy()
    for col in columns[1:]:display[col]=display[col].map(lambda v:f'{v*100:.4f}%'.replace('.',','))
    def md(df):
        return '\n'.join(['| '+' | '.join(df.columns)+' |','| '+' | '.join(['---']*len(df.columns))+' |']+
                         ['| '+' | '.join(map(str,row))+' |' for row in df.itertuples(index=False,name=None)])
    report=['# So sánh kiến trúc MLP','',md(display),'',
            f'Kiến trúc đã chọn bằng validation: **{best}**. Lựa chọn được giữ nguyên sau khi đánh giá test.',
            '',md(table[['architecture','parameters','best_validation_loss','selected_by_validation']].astype(str)),
            '', 'Cùng 65 features, scaler và toàn bộ test.parquet; ngưỡng cố định score > 0.5. PR-AUC = average precision.',
            'Các model được tải từ cùng lượt search, không trộn policy V1/V2/V3 hoặc ngưỡng khác nhau. Không retrain.',
            'Một seed 42, test đã được xem trước: đây là thí nghiệm thăm dò, không phải holdout mới hay bằng chứng tối ưu tuyệt đối.',
            'Scaler gốc fit trên toàn train trước validation split; validation có tham gia thống kê chuẩn hóa. Giữ nguyên để đối chiếu, cần split trước scaler cho nghiên cứu chặt chẽ hơn.',
            'False Block Rate = số BENIGN bị BLOCK / tổng BENIGN; càng thấp càng tốt. BLOCK khi score > 0.5.',
            'Model demo 128–64–32 không được thay thế; không mang ngưỡng live sang model khác.',
            '', '## Tái lập','```bash',f'.venv/bin/python scripts/compare_mlp_architectures.py --search-dir {directory.relative_to(ROOT)}','```']
    (out/'report.md').write_text('\n'.join(report)+'\n')
    fig,ax=plt.subplots(figsize=(13,3.4));fig.patch.set_facecolor('white');ax.axis('off')
    celltable=ax.table(cellText=display.values.tolist(),colLabels=['Kiến trúc lớp ẩn','Accuracy ↑','Precision ↑','Recall ↑','F1-score ↑','False Block Rate ↓'],
                       cellLoc='center',loc='center',colWidths=[.20,.15,.15,.15,.15,.20])
    celltable.auto_set_font_size(False);celltable.set_fontsize(11);celltable.scale(1,2.1)
    for (r,c),cell in celltable.get_celld().items():
        cell.set_edgecolor('#444444');cell.set_linewidth(.7)
        cell.set_facecolor('#edf2f6' if r==0 else 'white')
        if r==0:cell.set_text_props(weight='bold')
    # Highlight best raw metric values, including ties; FBR is minimized.
    for column_index, metric in enumerate(columns[1:], start=1):
        optimum = table[metric].min() if metric == 'false_block_rate' else table[metric].max()
        for row_index, value in enumerate(table[metric]):
            if np.isclose(value, optimum, rtol=0, atol=1e-12):
                celltable[row_index + 1, column_index].set_text_props(weight='bold')
    ax.set_title('So sánh các kiến trúc MLP',fontsize=16,pad=8)
    fig.text(.5,.035,f'Test CIC-DDoS2019: {len(y):,} record | ngưỡng 0,5 | seed 42 | In đậm: tốt nhất theo chiều mũi tên',ha='center',fontsize=10)
    fig.tight_layout(rect=[0,.08,1,1])
    for ext in ['png','svg','pdf']:fig.savefig(out/f'architecture_comparison.{ext}',dpi=300,bbox_inches='tight',facecolor='white')
    plt.close(fig)
    for name,h in hashes.items():
        if sha(directory/f'{name}.keras')!=h:raise RuntimeError('Candidate changed during evaluation')
    manifest=dict(search_directory=str(directory),selected_by_validation=best,model_sha256=hashes,
                  test_sha256=sha(ROOT/'data/processed/test.parquet'),scaler_sha256=sha(ROOT/'results/mlp_scaler.joblib'),
                  features_sha256=sha(ROOT/'results/mlp_features.json'),tensorflow_version=tf.__version__,threshold=.5)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(table.to_string(index=False));print('OUTPUT:',out)


if __name__=='__main__':main()
