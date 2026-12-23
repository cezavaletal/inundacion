import sys, os, json, time
sys.path.insert(0, os.environ.get('SIPGI_BACKEND', '../../backend'))
import pandas as pd
from app.adapters.seed_generator import generate_seed_geospatial_dataset
from app.ml.protocol_runner import execute_scientific_protocol_70_15_15
tag, mode, years = sys.argv[1], sys.argv[2], sys.argv[3]
seeds=[int(x) for x in sys.argv[4].split(',')]
out=f'resultados/{tag}'; os.makedirs(out,exist_ok=True)
df=pd.DataFrame(generate_seed_geospatial_dataset(persist_to_disk=False)['cells'])
if years!='all':
    ys=[int(y) for y in years.split(',')]; df=df[pd.to_datetime(df['obs_date']).dt.year.isin(ys)].reset_index(drop=True)
df['data_origin']='SEED_SYNTHETIC'
for sd in seeds:
    f=f'{out}/seed{sd}.json'
    if os.path.exists(f): continue
    t=time.time()
    r=execute_scientific_protocol_70_15_15(df_raw=df, split_mode=mode, seed=sd, n_optuna_trials=15, force_retrain=True, persist_optuna_sqlite=False)
    keep={'seed':sd,'secs':time.time()-t,'split':r['split_summary'],'champion':r['champion_selection']['champion_key'],
          'ranking':r['champion_selection'].get('ranking_table'),
          'models':{m['model_key']:{'test_opt':{k:v for k,v in m['metrics_test_opt'].items() if k not in('roc_curve','pr_curve')},
                     'cal':m['test_calibration_diagnostics'] and {k:v for k,v in m['test_calibration_diagnostics'].items() if k!='reliability_bins'},
                     'calibration':m['calibration'],'tau':m['optimal_threshold'],'intervals':m.get('test_predictive_intervals'),
                     'shap':m.get('shap_global_importance')} for m in r['models']},
          'stats':r['statistical_hypothesis_battery_test'],'suite_cvc':r['statistical_tests_suite'].get('champion_vs_challengers_tests')}
    json.dump(keep,open(f,'w'),default=str)
    print(tag,sd,keep['champion'],round(keep['secs']),flush=True)
