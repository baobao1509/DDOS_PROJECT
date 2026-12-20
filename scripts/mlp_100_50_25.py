"""Independent 100-50-25 MLP experiment, never replaces live artifacts."""
import hashlib
import json
from pathlib import Path
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.utils.class_weight import compute_class_weight
from mlp import ROOT, SEED, VALIDATION_FRACTION, select_features, prepare_data, evaluate


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    reference=ROOT/'results'
    protected=[reference/n for n in ['mlp_model.keras','mlp_scaler.joblib','mlp_features.json','mlp_results.json']]
    hashes={str(p):sha(p) for p in protected}
    # One new directory per execution; no overwrite of previous experiments.
    out=reference/'architecture_experiments'/f'mlp_100_50_25_seed{SEED}_{time.time_ns()}'
    out.mkdir(parents=True)
    train=pd.read_parquet(ROOT/'data/processed/train.parquet')
    test=pd.read_parquet(ROOT/'data/processed/test.parquet')
    features=select_features(train,test)
    x_train,y_train,dropped_train=prepare_data(train,features,'train')
    x_test,y_test,dropped_test=prepare_data(test,features,'test')
    saved_features=json.loads((reference/'mlp_features.json').read_text())
    if features!=saved_features: raise ValueError('Feature order differs from existing MLP')
    # Keep the exact trained scaler. Do not fit a new one.
    scaler=joblib.load(reference/'mlp_scaler.joblib')
    if list(scaler.feature_names_in_)!=features: raise ValueError('Scaler feature mismatch')
    x_train=scaler.transform(x_train).astype(np.float32)
    x_test=scaler.transform(x_test).astype(np.float32)
    if not np.isfinite(x_train).all() or not np.isfinite(x_test).all(): raise ValueError('Nonfinite scaled features')
    import tensorflow as tf
    np.random.seed(SEED);tf.keras.utils.set_random_seed(SEED)
    split_at=int(len(y_train)*(1-VALIDATION_FRACTION))
    for labels in [y_train[:split_at],y_train[split_at:]]:
        if len(np.unique(labels))!=2: raise ValueError('Fit/validation needs both labels')
    weights=compute_class_weight('balanced',classes=np.array([0,1]),y=y_train[:split_at])
    class_weight={i:float(w) for i,w in enumerate(weights)}
    model=tf.keras.Sequential([
        tf.keras.layers.Input(shape=(65,)),
        tf.keras.layers.Dense(100,activation='relu'),tf.keras.layers.Dropout(.2),
        tf.keras.layers.Dense(50,activation='relu'),tf.keras.layers.Dropout(.2),
        tf.keras.layers.Dense(25,activation='relu'),tf.keras.layers.Dense(1,activation='sigmoid')])
    model.compile(optimizer='adam',loss='binary_crossentropy')
    print('Train 65 → 100 → 50 → 25 → 1; threshold fixed >0.5',flush=True)
    start=time.perf_counter()
    history=model.fit(x_train,y_train,epochs=50,batch_size=1024,validation_split=VALIDATION_FRACTION,
                      shuffle=True,class_weight=class_weight,
                      callbacks=[tf.keras.callbacks.EarlyStopping(monitor='val_loss',patience=5,restore_best_weights=True)],verbose=2)
    seconds=time.perf_counter()-start
    scores=model.predict(x_test,batch_size=1024,verbose=0).ravel()
    metrics=evaluate(y_test,scores)
    cm=metrics['confusion_matrix'];metrics['accuracy']=(cm['TP']+cm['TN'])/len(y_test)
    results=dict(**metrics,architecture=[65,100,50,25,1],parameters=model.count_params(),seed=SEED,
                 threshold=.5,epochs_run=len(history.history['loss']),best_epoch=int(np.argmin(history.history['val_loss']))+1,
                 best_validation_loss=float(min(history.history['val_loss'])),fit_seconds=seconds,
                 train_rows=len(y_train),test_rows=len(y_test),validation_fraction=VALIDATION_FRACTION,
                 class_weight=class_weight,invalid_rows_dropped=dict(train=dropped_train,test=dropped_test),
                 tensorflow_version=tf.__version__,reference_artifact_hashes=hashes,
                 dataset_hashes={n:sha(ROOT/f'data/processed/{n}.parquet') for n in ['train','test']},
                 limitation='Single seed exploratory architecture comparison; test already inspected. Do not select optimal architecture using test metrics. Scaler reused as fitted on full train in original protocol.')
    model.save(out/'mlp_model.keras')
    (out/'results.json').write_text(json.dumps(results,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
    pd.DataFrame(history.history).rename_axis('epoch_index').to_csv(out/'history.csv')
    pd.DataFrame(dict(y_true=y_test,score=scores)).to_csv(out/'test_scores.csv',index=False)
    baseline=json.loads((reference/'mlp_results.json').read_text())
    baseline_cm=baseline['confusion_matrix']
    baseline['accuracy']=(baseline_cm['TP']+baseline_cm['TN'])/baseline['test_rows']
    original_model=tf.keras.models.load_model(reference/'mlp_model.keras',compile=False)
    reference_history=pd.read_csv(reference/'mlp_history.csv')
    comparison=[]
    for name,m,param,val_loss in [('128-64-32',baseline,original_model.count_params(),float(reference_history.val_loss.min())),
                                  ('100-50-25',results,model.count_params(),results['best_validation_loss'])]:
        comparison.append(dict(architecture=name,parameters=param,best_validation_loss=val_loss,
                               **{k:m[k] for k in ['accuracy','precision','recall','f1','roc_auc','pr_auc','false_block_rate']},
                               epochs_run=m['epochs_run'],fit_seconds=m['fit_seconds']))
    table=pd.DataFrame(comparison);table.to_csv(out/'comparison.csv',index=False)
    if any(sha(Path(p))!=value for p,value in hashes.items()): raise RuntimeError('Protected artifacts changed')
    print('\n'+table.to_string(index=False),flush=True)
    print('\nSaved separately:',out,flush=True)
    print('Single-seed exploration; not proof of optimal architecture. No live model replaced.',flush=True)


if __name__=='__main__': main()
