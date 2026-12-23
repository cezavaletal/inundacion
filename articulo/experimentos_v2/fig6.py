import json,glob,numpy as np,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9})
COL={'RULE_BASELINE':'#6b6b6b','RANDOM_FOREST':'#1b9e77','XGBOOST':'#d95f02','LIGHTGBM':'#1f78b4','HYBRID_RF_XGB':'#7570b3','HYBRID_CNN_LSTM':'#e7298a'}
LAB={'RANDOM_FOREST':'RF','XGBOOST':'XGB','LIGHTGBM':'LGBM','HYBRID_RF_XGB':'RF+XGB','HYBRID_CNN_LSTM':'CNN+LSTM'}
T=[('E1','E1 · prueba 2025 (10 neg.)'),('E2A','E2-A · Piura + Ramis'),('E1B','E1-B · prueba 2024 (65 neg.)'),('CTRL_E2A','Control sin interacciones · E2-A')]
fig,axs=plt.subplots(2,4,figsize=(12,5.6))
for j,(tag,tt) in enumerate(T):
    R=[json.load(open(f)) for f in sorted(glob.glob(f'resultados/{tag}/seed*.json'))]
    for i,(k,yl) in enumerate([('roc_auc','AUC-ROC'),('brier_score','Brier')]):
        ax=axs[i,j]
        for x,m in enumerate(LAB):
            v=[r['models'][m]['test_opt'][k] for r in R]
            ax.scatter(np.full(len(v),x)+np.random.default_rng(x).uniform(-.12,.12,len(v)),v,s=14,color=COL[m],alpha=.8,edgecolors='none')
            ax.plot([x-.25,x+.25],[np.mean(v)]*2,color='k',lw=1.2)
        a=R[0]['models']['RULE_BASELINE']['test_opt'][k]
        ax.axhline(a,ls='--',color=COL['RULE_BASELINE'],lw=1.1,label='AHP calibrado')
        ax.set_xticks(range(5)); ax.set_xticklabels(LAB.values(),fontsize=7.5,rotation=25)
        if j==0: ax.set_ylabel(yl)
        if i==0: ax.set_title(f'({"abcd"[j]}) {tt}\nn = {len(R)} semillas',fontsize=8.5)
        ax.grid(axis='y',lw=.3,alpha=.5)
        if i==0 and j==0: ax.legend(fontsize=7,loc='lower left',frameon=False)
fig.tight_layout(); fig.savefig('fig6_multisemilla.png',dpi=300); print('ok')
