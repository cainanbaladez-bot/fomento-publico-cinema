"""Visão geral de complementação e comercialização com barras de erro (estudo 02, 'O que não entra nessa conta').

Pedido do Cainan (comentário no artifact 02, 30/11/2026): visão geral dos dados, com barra de erro.
Barra = intervalo de 95% por bootstrap, reamostrando obras (4.000 reamostragens, semente fixa).
ROI Doméstico = soma da renda medida ÷ soma do investimento do grupo, recalculado em cada reamostragem.
ROI Internacional = média do índice 0–100 das obras. Universo: obras com FSA no universo das obras com
renda medida. "Sem os 50 maiores sucessos" tira os 50 filmes de maior renda entre as obras com FSA
(82% da renda), quase todos sem comercialização.
"""
import json

import numpy as np
import pandas as pd
from plotly.subplots import make_subplots

ROXO, AZUL, CORAL, CINZA = '#a78bfa', '#38bdf8', '#f87171', '#8a93a6'
B = 4000


def _ic(x, y, rng):
    i = rng.integers(0, len(x), (B, len(x)))
    v = x[i].sum(1) / y[i].sum(1)
    return x.sum() / y.sum(), *np.percentile(v, [2.5, 97.5])


def _icm(x, rng):
    i = rng.integers(0, len(x), (B, len(x)))
    return x.mean(), *np.percentile(x[i].mean(1), [2.5, 97.5])


def dados(root):
    b = pd.read_parquet(root / 'outputs/bases/base_obras.parquet')
    f = b[b.universo_retorno & (b.inv_fsa > 0)].copy()
    f['intl'] = f.roi_internacional_0_100.fillna(0)
    top = f.receita_ref.rank(ascending=False) <= 50
    rng = np.random.default_rng(20261130)
    linhas = []
    a = f[f.cat_nova == 'Add-on FSA (Compl./Comerc.)']
    rec = a.receita_ref.values
    linhas.append(dict(rot='51 obras só com<br>complementação ou<br>comercialização', cor=ROXO, n=len(a),
                       dom=_ic(rec, a.inv_total.values, rng), sem=None, intl=_icm(a.intl.values, rng)))
    for col, nome, cor in (('tem_complementacao', 'complementação', AZUL), ('tem_comercializacao', 'comercialização', CORAL)):
        m = f[col].fillna(False).astype(bool)
        for lab, g, c in ((f'com<br>{nome}', f[m], cor), (f'sem<br>{nome}', f[~m], CINZA)):
            o = g[~top.loc[g.index]]
            linhas.append(dict(rot=lab, cor=c, n=len(g), n_sem=len(o),
                               dom=_ic(g.receita_ref.values, g.inv_total.values, rng),
                               sem=_ic(o.receita_ref.values, o.inv_total.values, rng),
                               intl=_icm(g.intl.values, rng)))
    return linhas


def figura(root):
    """Pedido de 30/11/2026: grande perto de grande, pequeno perto de pequeno, e o valor em cada coluna.
    Painel por recorte (todos os filmes | sem os 50 maiores), cada um com a sua escala; ROI Internacional embaixo."""
    L = dados(root)

    def cat(l):  # eixo em dois níveis: linha (complementação/comercialização) e com/sem
        r = l['rot'].replace('<br>', ' ')
        if r.startswith('51 obras'):
            return ('FSA só por<br>essas linhas', '51 obras')
        com, linha = r.split(' ', 1)
        return (linha, com)

    f = make_subplots(rows=2, cols=2, specs=[[{}, {}], [{'colspan': 2}, None]], vertical_spacing=0.24,
                      horizontal_spacing=0.07, column_widths=[0.55, 0.45],
                      subplot_titles=('ROI Doméstico, todos os filmes', 'ROI Doméstico, sem os 50 maiores',
                                      'ROI Internacional (média), todos os filmes'))

    def painel(ls, key, row, col, nome, n_key='n', folga=0.0):
        ls = [l for l in ls if l.get(key)]
        v = [l[key] for l in ls]
        x = [[cat(l)[0] for l in ls], [cat(l)[1] for l in ls]]
        f.add_bar(x=x, y=[a[0] for a in v], marker=dict(color=[l['cor'] for l in ls]), showlegend=False,
                  error_y=dict(type='data', symmetric=False, array=[a[2] - a[0] for a in v],
                               arrayminus=[a[0] - a[1] for a in v], thickness=1.2, width=3, color='#475569'),
                  hovertemplate=[f"<b>{l['rot'].replace('<br>', ' ')}</b><br>{nome} {a[0]:.2f} "
                                 f"(95%: {a[1]:.2f} a {a[2]:.2f})<br>{l.get(n_key, l['n'])} obras<extra></extra>"
                                 for l, a in zip(ls, v)], row=row, col=col)
        f.add_scatter(x=x, y=[a[2] + folga for a in v], mode='text', text=[f'{a[0]:.2f}'.replace('.', ',') for a in v],
                      textposition='top center', textfont=dict(size=11, color='#1f2937'), showlegend=False,
                      hoverinfo='skip', row=row, col=col)
        return max(a[2] for a in v)

    m1 = painel(L, 'dom', 1, 1, 'ROI Doméstico', folga=0.03)
    m2 = painel(L, 'sem', 1, 2, 'ROI Doméstico sem os 50 maiores sucessos', 'n_sem', folga=0.004)
    m3 = painel(L, 'intl', 2, 1, 'ROI Internacional', folga=0.15)
    f.update_yaxes(range=[0, m1 * 1.22], row=1, col=1)
    f.update_yaxes(range=[0, m2 * 1.3], row=1, col=2)
    f.update_yaxes(range=[0, m3 * 1.22], row=2, col=1)
    f.update_xaxes(tickfont=dict(size=9.5), tickangle=0)
    f.update_annotations(x=None)
    for a, x0 in zip(f.layout.annotations, (0, 0.555, 0)):
        a.update(x=x0, xanchor='left', font_size=12)
    f.update_layout(bargap=0.3, height=520, margin=dict(l=10, r=10, t=30, b=20), hovermode='closest')
    return dict(
        secao='c2', par=24,
        titulo='Complementação e comercialização, com a incerteza de cada número',
        legenda=('Cada coluna é um grupo de obras com FSA, com o valor em cima, e a barra preta é o intervalo de 95% '
                 'por reamostragem das obras. Cada painel tem a sua escala, e o da direita tira os 50 filmes de maior renda. Com todos os filmes, quem não teve '
                 'comercialização fica em 0,50, puxado pelos sucessos. Sem os 50 maiores, a complementação não '
                 'distingue e a comercialização fica um pouco acima, no limite do que os dados separam. No ROI '
                 'Internacional a comercialização também fica acima.'),
        fonte=('RIDAB · base_obras (marcações tem_complementacao / tem_comercializacao, renda medida, investimento '
               'total, índice internacional). Bootstrap de 4.000 reamostragens das obras.'),
        spec=json.loads(f.to_json()))


def _rgba(h, a):
    h = h.lstrip('#')
    return f'rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{a})'
