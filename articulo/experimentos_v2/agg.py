import json, glob, numpy as np, collections, sys
M=['RULE_BASELINE','RANDOM_FOREST','XGBOOST','LIGHTGBM','HYBRID_RF_XGB','HYBRID_CNN_LSTM']
K=['roc_auc','pr_auc','f1_score','recall','specificity','brier_score']
OUT={}
for tag in ['E1','E2A','E1B','CTRL_E1','CTRL_E2A']:
    fs=sorted(glob.glob(f'resultados/{tag}/seed*.json'))
    if not fs: continue
    R=[json.load(open(f)) for f in fs]; o={'n':len(R),'split':{k:R[0]['split'][k] for k in ('train_count','val_count','test_count','train_pos_rate','val_pos_rate','test_pos_rate','train_dates','val_dates','test_dates')}}
    o['champions']=dict(collections.Counter(r['champion'] for r in R))
    o['models']={}
    for m in M:
        d={}
        for k in K: v=np.array([r['models'][m]['test_opt'][k] for r in R],float); d[k]=(round(v.mean(),4),round(v.std(ddof=1),4) if len(v)>1 else 0, round(v.min(),4), round(v.max(),4))
        v=np.array([r['models'][m]['cal']['ece'] for r in R],float); d['ece']=(round(v.mean(),4),round(v.std(ddof=1),4) if len(v)>1 else 0)
        cov=[ (r['models'][m]['intervals'] or {}).get('empirical_group_coverage') for r in R]; cov=[c for c in cov if c is not None]
        if cov: d['coverage90']=(round(np.mean(cov),3),round(min(cov),3),round(max(cov),3))
        d['cal_methods']=dict(collections.Counter(r['models'][m]['calibration'].get('selected_method') for r in R))
        o['models'][m]=d
    # champion metrics per seed
    ch={k:np.array([r['models'][r['champion']]['test_opt'][k] for r in R]) for k in K}
    o['champion_metrics']={k:(round(v.mean(),4),round(v.std(ddof=1),4) if len(v)>1 else 0) for k,v in ch.items()}
    # tests vs baseline
    sig_delong=[];sig_dm=[];sig_mc=[];pd_=[]
    for r in R:
        L=r['stats']['models_vs_baseline_corrected']
        sig_delong.append(sum(x['significant_holm_005'] for x in L)); sig_dm.append(sum(x['dm_brier_p_holm']<0.05 for x in L)); pd_.append(max(x['p_holm_bonferroni'] for x in L))
        sig_mc.append(sum(x['mcnemar_p_value']<0.05 for x in L))
    o['vs_ahp']={'delong_sig_models_per_seed':sig_delong,'dm_brier_sig_models_per_seed':sig_dm,'mcnemar_sig_raw_per_seed':sig_mc,
       'delong_pholm_min_max':(min(min(x['p_holm_bonferroni'] for x in r['stats']['models_vs_baseline_corrected']) for r in R),max(pd_))}
    fr=[r['stats']['friedman_omnibus'] for r in R]
    o['friedman']=[(f.get('applicable'),f.get('iman_davenport_f'),f.get('iman_davenport_p_value')) for f in fr]
    # champion vs challengers DM holm min
    cvc=[min([x['diebold_mariano_brier'].get('p_holm_adjusted',1) for x in r['suite_cvc']] or [1]) for r in R]
    o['champ_vs_chall_min_dm_pholm']=(round(min(cvc),4),round(max(cvc),4))
    # brier diff champion - AHP
    bd=np.array([r['models'][r['champion']]['test_opt']['brier_score']-r['models']['RULE_BASELINE']['test_opt']['brier_score'] for r in R])
    o['brier_diff_champ_minus_ahp']=(round(bd.mean(),4),round(bd.std(ddof=1),4) if len(bd)>1 else 0,round(bd.min(),4),round(bd.max(),4))
    # SHAP top-4 of champion
    top=collections.Counter(); first=collections.Counter()
    for r in R:
        s=r['models'][r['champion']]['shap'] or []
        if s:
            first[s[0]['variable']]+=1
            for x in s[:4]: top[x['variable']]+=1
    o['shap_first']=dict(first); o['shap_top4']=dict(top.most_common(8))
    OUT[tag]=o
json.dump(OUT,open('summary.json','w'),indent=1)
for t,o in OUT.items():
    print('=====',t,o['n'],o['champions'],o['split']['test_count'],o['split']['test_pos_rate'])
    for m,d in o['models'].items(): print(f"{m:16s}",' '.join(f"{k}={d[k][0]}±{d[k][1]}" for k in K+['ece']), d.get('coverage90',''))
    print('champ',o['champion_metrics']); print('vsAHP',o['vs_ahp']); print('fried',o['friedman'][:3]); print('cvc',o['champ_vs_chall_min_dm_pholm'],'bd',o['brier_diff_champ_minus_ahp']); print('shap',o['shap_first'],o['shap_top4'])
