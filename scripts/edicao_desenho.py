"""Desenho da primeira fase por chamada, empresa por empresa (estudo 02, terceiro teste).

Pedido do Cainan (comentário no artifact 02, 01/12/2026): no lugar da tabela por chamada, uma
dispersão no formato do gráfico de perfis do primeiro teste. Uma bolha por empresa proponente dentro
de cada chamada seletiva com renda medida (PRODECINE 01, 02, 05 e Concurso Produção para Cinema 2018),
x = ROI Doméstico da carteira (log), y = ROI Internacional (média 0–100), tamanho = dinheiro público.
Proponente: PRODECINE 02 = proponente do contrato (fomento_fsa, casado por título); nas outras, a produtora.
"""
import json

import numpy as np
import pandas as pd
import plotly.graph_objects as go

import edicao_perfis as P

CHAMADAS = [  # chamada, rótulo da legenda, cor
    ('PRODECINE 02', 'PRODECINE 02 · distribuidora, leitura 30%', '#f97316'),
    ('PRODECINE 01', 'PRODECINE 01 · produtora, leitura 35%', '#2563eb'),
    ('PRODECINE 05', 'PRODECINE 05 · festival, leitura 65%', '#9333ea'),
    ('CONCURSO PRODUÇÃO PARA CINEMA', 'Concurso 2018 · leitura 25% ou 65%', '#16a34a'),
]
CATS = ['Bilheteria · Distribuidora', 'Bilheteria · Produtora', 'Festivais · Pontuação']


def dados(root):
    b = pd.read_parquet(root / 'outputs/bases/base_obras.parquet')
    r = b[b.universo_retorno & (b.inv_fsa > 0) & b.cat_nova.isin(CATS)].copy()
    r = r[r.chamada.isin([c for c, _, _ in CHAMADAS])]
    r['intl'] = r.roi_internacional_0_100.fillna(0)
    r['k'] = r.titulo.map(P._n)
    f = pd.read_parquet(root / 'data/ridab_cleaned/fomento_fsa.parquet')
    f = f[f.chamada_publica.astype(str).str.startswith('PRODECINE 02')].copy()
    f['k'] = f.titulo_projeto.map(P._n)
    prop = dict(zip(f.drop_duplicates('k').k, f.drop_duplicates('k').razao_social_proponente))
    g = pd.read_csv(root / 'outputs/bases/grupo_economico_map.csv', sep=';', dtype=str)
    nome = dict(zip(g.cnpj_produtora.str.replace(r'\D', '', regex=True), g.razao_social))
    prod = r.cnpj_produtora.astype(str).str.replace(r'\D', '', regex=True)
    r['emp'] = np.where(r.chamada == 'PRODECINE 02', r.k.map(prop), prod.map(nome).fillna(r.cnpj_produtora))
    r = r[r.emp.notna()]
    e = (r.groupby(['chamada', 'emp'])
          .apply(lambda x: pd.Series(dict(n=len(x), inv=x.inv_total.sum(), rec=x.receita_ref.sum(), intl=x.intl.mean(),
                                          top=x.sort_values('receita_ref').titulo.iloc[-1])))
          .reset_index())
    e['dom'] = e.rec / e.inv
    return e


SIMB = {'PRODECINE 02': 'diamond', 'PRODECINE 01': 'circle', 'PRODECINE 05': 'square', 'CONCURSO PRODUÇÃO PARA CINEMA': 'triangle-up'}


def obras(root):
    b = pd.read_parquet(root / 'outputs/bases/base_obras.parquet')
    r = b[b.universo_retorno & (b.inv_fsa > 0) & b.cat_nova.isin(CATS)].copy()
    r = r[r.chamada.isin([c for c, _, _ in CHAMADAS])]
    r['intl'] = r.roi_internacional_0_100.fillna(0)
    r['dom'] = r.receita_ref / r.inv_total
    return r


def figura(root):
    r = obras(root)
    f = go.Figure()
    for c, rot, cor in CHAMADAS:
        a = r[r.chamada == c]
        r.loc[a.index, 'ypl'] = P._y(a)
        f.add_scatter(
            x=np.maximum(a.dom.fillna(0), P.PISO_X), y=r.loc[a.index, 'ypl'], mode='markers', name=f'{rot} ({len(a)} filmes)',
            marker=dict(size=np.sqrt(a.inv_total / 1e6) * 3 + 3, color=cor, opacity=0.72,
                        line=dict(color='#ffffff', width=0.6)),
            customdata=np.stack([a.titulo, a.inv_total / 1e6, a.dom.fillna(0), a.intl], -1),
            hovertemplate=(f'<b>%{{customdata[0]}}</b><br>{rot}<br>R$ %{{customdata[1]:.1f}} mi de dinheiro público'
                           '<br>ROI Doméstico %{customdata[2]:.2f} · ROI Internacional %{customdata[3]:.1f}<extra></extra>'))
    P.rotula(f, r, altura=580 - 96 - 48 - 20)
    f.update_xaxes(type='log', title_text='ROI Doméstico do filme (escala log)',
                   tickvals=[0.001, 0.01, 0.1, 1, 10], ticktext=['sem renda', '0,01', '0,1', '1', '10'])
    f.update_yaxes(type='log', title_text='ROI Internacional do filme (0–100, escala log)',
                   tickvals=[0.1, 1, 10, 100], ticktext=['sem circulação', '1', '10', '100'])
    f.update_layout(height=580, separators=',.', hovermode='closest',
                    legend=dict(orientation='v', y=1.0, x=0, yanchor='bottom', font=dict(size=10)),
                    margin=dict(l=70, r=16, t=96, b=48))
    return dict(
        secao='c2', par=24, titulo='As chamadas que liam todo mundo na primeira fase, filme a filme',
        legenda=('Cada ponto é um filme, com o tamanho do dinheiro público que recebeu. A cor é a chamada, e a '
                 'legenda traz o peso da leitura do projeto na nota da primeira fase. À direita, mais renda no Brasil por '
                 'real, no alto, mais circulação internacional, com os dois eixos em escala log. A faixa de baixo junta os filmes '
                 'sem nenhuma circulação internacional, e a coluna da esquerda os que não têm renda medida. Nos extremos, o '
                 'PRODECINE 05, com leitura de 65%, fica mais no alto, e o PRODECINE 02, com leitura de 30%, mais à '
                 'direita. Passe o mouse para ver o filme.'),
        fonte='Editais PRODECINE 01, 02 e 05 (2012–2016) e Concurso Produção para Cinema 2018, BRDE · RIDAB · base_obras',
        spec=json.loads(f.to_json()))
