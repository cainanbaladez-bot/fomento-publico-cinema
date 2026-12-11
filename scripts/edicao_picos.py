"""Distribuidora e produtora, com e sem os grandes sucessos (estudo 02, segundo teste).

Pedido do Cainan (comentário no artifact 02, 01/12/2026): a curva de concentração (p_pareto)
não fazia sentido no segundo teste. Troca por ROI Doméstico das duas linhas de bilheteria em
três recortes: todos os filmes, sem os 50 filmes de maior renda entre as obras com FSA, e a
mediana por filme (renda ÷ investimento de cada obra).
"""
import json

import pandas as pd
import plotly.graph_objects as go

LINHAS = [('Bilheteria · Distribuidora', '#38bdf8'), ('Bilheteria · Produtora', '#2f86c4')]
REC = ['Com todos os filmes', 'Sem os 50 filmes<br>de maior renda do estudo', 'Mediana por filme']


def dados(root):
    b = pd.read_parquet(root / 'outputs/bases/base_obras.parquet')
    r = b[b.universo_retorno & (b.inv_fsa > 0)].copy()
    top = r.receita_ref.rank(ascending=False) <= 50
    out = {}
    for g, _ in LINHAS:
        x = r[r.cat_nova == g]
        s = x[~top.loc[x.index]]
        out[g] = (len(x), [x.receita_ref.sum() / x.inv_total.sum(), s.receita_ref.sum() / s.inv_total.sum(),
                           (x.receita_ref / x.inv_total).median()])
    return out


def figura(root):
    d = dados(root)
    f = go.Figure()
    for g, cor in LINHAS:
        n, v = d[g]
        f.add_bar(x=REC, y=v, name=f'{g} ({n} filmes)', marker_color=cor,
                  text=[f'{a:.2f}'.replace('.', ',') for a in v], textposition='outside', cliponaxis=False,
                  textfont=dict(size=11), hovertemplate=f'<b>{g}</b><br>%{{x}}<br>ROI Doméstico %{{y:.2f}}<extra></extra>')
    top = max(max(v) for _, v in d.values())
    f.update_yaxes(title_text='ROI Doméstico', range=[0, top * 1.16], tickformat='.1f')
    f.update_layout(barmode='group', bargap=0.35, bargroupgap=0.08, separators=',.', height=380,
                    legend=dict(orientation='h', y=1.13, x=0, yanchor='top'), margin=dict(l=58, r=16, t=10, b=44))
    (dd, vd), (dp, vp) = d[LINHAS[0][0]], d[LINHAS[1][0]]
    f2 = lambda a: f'{a:.2f}'.replace('.', ',')
    return dict(
        secao='c2', par=24, titulo='Distribuidora e produtora, com e sem os grandes sucessos',
        legenda=(f'ROI Doméstico das duas linhas de bilheteria em três recortes. Com todos os filmes, a distribuidora '
                 f'fica bem à frente, {f2(vd[0])} contra {f2(vp[0])}. Sem os 50 filmes de maior renda do estudo, a '
                 f'diferença quase some, {f2(vd[1])} contra {f2(vp[1])}. Na mediana, o filme típico de cada linha, as '
                 f'duas ficam praticamente empatadas, {f2(vd[2])} contra {f2(vp[2])}. Quem abre a vantagem da '
                 'distribuidora é um grupo pequeno de filmes muito grandes.'),
        fonte='RIDAB · base_obras (universo das obras com renda medida)',
        spec=json.loads(f.to_json()))
