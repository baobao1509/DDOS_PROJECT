"""Small predeclared architecture search. Select on validation only, test winner once."""
import json
from pathlib import Path
import time
import joblib
import numpy as np
import pandas as pd
from sklearn.utils.class_weight import compute_class_weight
from mlp import ROOT, SEED, VALIDATION_FRACTION, select_features, prepare_data, evaluate
from mlp_100_50_25 import sha

CANDIDATES = [(64,32), (100,50,25), (128,64,32), (128,64)]


def main():
    reference=ROOT/'results'
    protected=[reference/n for n in ['mlp_model.keras','mlp_scaler.joblib','mlp_features.json','mlp_results.json']]
    bindings={str(p):sha(p) for p in protected}
    out=reference/'architecture_experiments'/f'search_seed{SEED}_{time.time_ns()}'
    out.mkdir(parents=True)
    protocol=dict(candidates=CANDIDATES,selection='lowest validation BCE; tie: fewer parameters',seed=SEED,
                  epochs=50,batch_size=1024,patience=5,dropout=.2,validation_fraction=VALIDATION_FRACTION,
                  protected_hashes=bindings,limitation='Exploratory single-seed search; prior test results already inspected. No fresh holdout claim.')
    (out/'protocol.json').write_text(json.dumps(protocol,indent=2)+'\n')
    train=pd.read_parquet(ROOT/'data/processed/train.parquet')
    # Only schema is used from test at feature selection; no test scores during search.
    test_schema=pd.read_parquet(ROOT/'data/processed/test.parquet').iloc[:0]
    features=select_features(train,test_schema)
    x,y,_=prepare_data(train,features,'train')
    scaler=joblib.load(reference/'mlp_scaler.joblib')
    if list(scaler.feature_names_in_)!=features:raise ValueError('Feature order mismatch')
    x=scaler.transform(x).astype(np.float32)
    if not np.isfinite(x).all():raise ValueError('Invalid scaled train')
    split=int(len(y)*(1-VALIDATION_FRACTION))
    if any(len(np.unique(part))!=2 for part in [y[:split],y[split:]]):raise ValueError('Missing class')
    weights=compute_class_weight('balanced',classes=np.array([0,1]),y=y[:split])
    class_weight={i:float(w) for i,w in enumerate(weights)}
    import tensorflow as tf
    rows=[]
    for widths in CANDIDATES:
        tf.keras.backend.clear_session();np.random.seed(SEED);tf.keras.utils.set_random_seed(SEED)
        layers=[tf.keras.layers.Input(shape=(65,))]
        for i,width in enumerate(widths):
            layers.append(tf.keras.layers.Dense(width,activation='relu'))
            if i<len(widths)-1:layers.append(tf.keras.layers.Dropout(.2))
        layers.append(tf.keras.layers.Dense(1,activation='sigmoid'))
        model=tf.keras.Sequential(layers);model.compile(optimizer='adam',loss='binary_crossentropy')
        name='-'.join(map(str,widths));print('SEARCH',name,flush=True)
        start=time.perf_counter()
        history=model.fit(x,y,epochs=50,batch_size=1024,validation_split=VALIDATION_FRACTION,shuffle=True,
                          class_weight=class_weight,verbose=0,
                          callbacks=[tf.keras.callbacks.EarlyStopping(monitor='val_loss',patience=5,restore_best_weights=True)])
        model.save(out/f'{name}.keras')
        pd.DataFrame(history.history).to_csv(out/f'{name}_history.csv',index=False)
        row=dict(architecture=name,parameters=model.count_params(),best_validation_loss=float(min(history.history['val_loss'])),
                 best_epoch=int(np.argmin(history.history['val_loss']))+1,epochs_run=len(history.history['loss']),fit_seconds=time.perf_counter()-start)
        rows.append(row);print(json.dumps(row),flush=True)
        pd.DataFrame(rows).to_csv(out/'validation_search.csv',index=False)
    winner=min(rows,key=lambda r:(r['best_validation_loss'],r['parameters']))
    # Persist selection BEFORE accessing any held-out test scores.
    (out/'selected.json').write_text(json.dumps(winner,indent=2)+'\n')
    print('SELECTED by validation:',winner['architecture'],flush=True)
    model=tf.keras.models.load_model(out/f"{winner['architecture']}.keras",compile=False)
    test=pd.read_parquet(ROOT/'data/processed/test.parquet')
    x_test,y_test,_=prepare_data(test,features,'test')
    x_test=scaler.transform(x_test).astype(np.float32)
    if not np.isfinite(x_test).all():raise ValueError('Invalid scaled test')
    scores=model.predict(x_test,batch_size=1024,verbose=0).ravel()
    metrics=evaluate(y_test,scores);cm=metrics['confusion_matrix'];metrics['accuracy']=(cm['TP']+cm['TN'])/len(y_test)
    result=dict(selected=winner,test_metrics=metrics,threshold=.5,protocol=protocol,tensorflow_version=tf.__version__)
    (out/'winner_test_results.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    pd.DataFrame(dict(y_true=y_test,score=scores)).to_csv(out/'winner_test_scores.csv',index=False)
    baseline=json.loads((reference/'mlp_results.json').read_text());bcm=baseline['confusion_matrix']
    baseline['accuracy']=(bcm['TP']+bcm['TN'])/baseline['test_rows']
    comparison=[]
    for name,m in [('128-64-32 (saved demo)',baseline),(winner['architecture']+' (validation winner)',metrics)]:
        comparison.append(dict(architecture=name,**{k:m[k] for k in ['accuracy','precision','recall','f1','roc_auc','pr_auc','false_block_rate']}))
    table=pd.DataFrame(comparison);table.to_csv(out/'test_comparison.csv',index=False)
    if any(sha(Path(p))!=h for p,h in bindings.items()):raise RuntimeError('Protected artifact changed')
    print(table.to_string(index=False),flush=True);print('OUTPUT:',out,flush=True)
    print('Best only among predefined candidates for one seed; not a globally optimal model.',flush=True)


if __name__=='__main__':main()
