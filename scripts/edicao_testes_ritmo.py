"""Testes da premissa do ritmo (05, seção "O que uma produtora precisa para sobreviver?", 10/12/2026).
Universo de retorno (864 obras), grupo econômico como no scripts/13 (CNPJ sem grupo = o próprio grupo).
A) desempenho por obra × quantas obras o grupo lançou, com controle por terço de valor por obra;
B) dentro do grupo, 1ª obra × seguintes (Wilcoxon pareado); C) intervalo entre lançamentos.
Rodar da raiz: .venv/Scripts/python.exe scripts/edicao_testes_ritmo.py (imprime tudo; não grava nada)."""
import pandas as pd, numpy as np
from scipy import stats
rng=np.random.default_rng(42)
B=pd.read_parquet('outputs/bases/base_obras.parquet')
R=B[B.universo_retorno==True].copy()
gm=pd.read_csv('outputs/bases/grupo_economico_map.csv',sep=';',dtype=str,encoding='utf-8-sig')
m=dict(zip(gm.cnpj_produtora,gm.grupo))
R['g']=R.cnpj_produtora.map(lambda c:m.get(c,c))
P=pd.read_parquet('outputs/bases/base_produtoras.parquet')
R=R.sort_values(['g','ano','cpb'])
R['n_g']=R.groupby('g').cpb.transform('nunique')
R['ordem']=R.groupby('g').cumcount()+1
R['intl']=(R.roi_internacional_0_100>0)
R['dom']=R.retorno_dom
def boot(x,f,n=4000):
    x=np.asarray(x); b=[f(rng.choice(x,len(x))) for _ in range(n)]; return np.percentile(b,[2.5,97.5])
print('== A. desempenho por obra x quantas obras o grupo lançou no período')
R['faixa']=pd.cut(R.n_g,[0,1,2,4,99],labels=['1','2','3-4','5+'])
for k,s in R.groupby('faixa',observed=True):
    agg=s.receita_ref.sum()/s.inv_total.sum()
    print(k,len(s),'grupos',s.g.nunique(),'medianaROI',round(s.dom.median(),3),boot(s.dom,np.median).round(3),
          'agregado',round(agg,2),'%intl',round(100*s.intl.mean(),1),(100*boot(s.intl,np.mean)).round(1),
          'ROIintl',round(s.roi_internacional_0_100.mean(),2),'ticket med',round(s.inv_total.median()/1e6,2))
print(stats.kruskal(*[s.dom for _,s in R.groupby('faixa',observed=True)]))
print('spearman n_g x dom',stats.spearmanr(R.n_g,R.dom))
# controlar ticket: regressão log
R['tk']=pd.qcut(R.inv_total,3,labels=['baixo','medio','alto'])
for t,s in R.groupby('tk',observed=True):
    print('ticket',t, round(s.inv_total.median()/1e6,2), [(k,len(x),round(x.dom.median(),3),round(100*x.intl.mean(),1)) for k,x in s.groupby(pd.cut(s.n_g,[0,1,4,99],labels=['1','2-4','5+']),observed=True)])
print('== B. dentro do grupo: 1a obra x obras seguintes (grupos com 2+)')
G=R[R.n_g>=2]
pr=G[G.ordem==1].set_index('g'); seg=G[G.ordem>1].groupby('g').agg(dom=('dom','median'),intl=('intl','mean'))
J=pr[['dom','intl']].join(seg,rsuffix='_seg')
print(len(J),'mediana 1a',J.dom.median(),'mediana seg',J.dom_seg.median(), 'seg>1a',(J.dom_seg>J.dom).mean())
print(stats.wilcoxon(J.dom_seg,J.dom))
print('%intl 1a',J.intl.mean(),'seg',J.intl_seg.mean())
print('== C. intervalo entre lançamentos (grupos 2+)')
G=G.copy(); G['gap']=G.groupby('g').ano.diff()
gp=G.gap.dropna(); print(len(gp),gp.describe(), (gp<=3).mean())
G['curto']=G.gap<=2
s=G.dropna(subset=['gap'])
for k,x in s.groupby('curto'): print('gap<=2' if k else 'gap>2',len(x),'mediana',round(x.dom.median(),3),'%intl',round(100*x.intl.mean(),1))
print(stats.mannwhitneyu(s[s.curto].dom,s[~s.curto].dom))
# ritmo médio dos que sustentam: grupos com 3+ obras -> anos entre primeira e última / (n-1)
r3=R[R.n_g>=3].groupby('g').agg(a0=('ano','min'),a1=('ano','max'),n=('cpb','nunique'))
r3['int']=(r3.a1-r3.a0)/(r3.n-1); print('grupos 3+',len(r3),'intervalo mediano',r3['int'].median(), r3['int'].quantile([.25,.75]).tolist())
