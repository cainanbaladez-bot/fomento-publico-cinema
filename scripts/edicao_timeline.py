"""Linha do tempo dos editais de produção para cinema do FSA (estudo 02, quarto teste).

Pedido do Cainan (comentário no artifact 02, 30/11/2026): mostrar os editais de
produção para cinema lançados e, de cada um, quantos filmes já têm dado e quantos
ainda precisam amadurecer.

Fonte: RIDAB `fomento_fsa` (contratos por chamada e ano do edital). Cada projeto
contratado é casado por título normalizado com um CPB (obras_investimento_fsa_pda,
base_obras, obras) e com `lancamentos_distribuidoras`. "Com renda medida" = achei
lançamento comercial com renda > 0, pelo CPB ou pelo título. O casamento por título
perde parte dos filmes antigos, então a proporção dos editais maduros é um piso.
Ficam fora: Arranjos Regionais e SAV/MinC (tratados à parte), TV/VOD, comercialização
e complementação (não são produção). 2024 entra pela ata de resultado, sem contrato.
"""
import json
import re
import unicodedata

import pandas as pd
import plotly.graph_objects as go

AZUL, AZUL2, ROXO, OURO, OURO2, VERDE, CINZA = ('#38bdf8', '#2f86c4', '#a78bfa', '#fbbf24',
                                               '#d9a441', '#34d399', '#8a93a6')

# (rótulo da linha, cor) por família de chamada, na ordem em que aparecem no tempo
LINHAS = [
    ('PRODECINE 01', 'PRODECINE 01 · bilheteria, via produtora', AZUL2),
    ('PRODECINE 05', 'PRODECINE 05 · festival', ROXO),
    ('PRODECINE 02', 'PRODECINE 02 · bilheteria, via distribuidora', AZUL),
    ('COPRO_ANT', 'PRODECINE 06 a 12 · coprodução', VERDE),
    ('CONCURSO', 'Concurso Produção para Cinema · festival', ROXO),
    ('FLUXO', 'Fluxo Contínuo Produção para Cinema · automático', OURO),
    ('SA_DC', 'Suporte Automático · desempenho comercial', OURO),
    ('SA_DA', 'Suporte Automático · desempenho artístico', OURO2),
    ('COPRO', 'Coprodução Internacional', VERDE),
    ('PROD', 'Produção Cinema', CINZA),
    ('VIA_DIST_22', 'Cinema via Distribuidora', CINZA),
    ('NOVOS', 'Cinema Novos Realizadores', CINZA),
    ('DESEMP', 'Desempenho Comercial', CINZA),
    ('VIA_DIST_23', 'Produção Cinema via Distribuidora', CINZA),
    ('DA_24', 'Produção Cinema · desempenho artístico, 2ª edição', ROXO),
]


def _n(s):
    s = unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().upper()
    return re.sub(r'[^A-Z0-9]', '', s)


def _cpb(s):
    return re.sub(r'[^0-9A-Z]', '', str(s).upper())


def _fam(c):
    if c in ('PRODECINE 01', 'PRODECINE 02', 'PRODECINE 05'):
        return c
    if re.match(r'PRODECINE (0[6-9]|1\d)$', c):
        return 'COPRO_ANT'
    if c.startswith('CONCURSO PRODUÇÃO PARA CINEMA'):
        return 'CONCURSO'
    if c == 'FLUXO CONTÍNUO PRODUÇÃO PARA CINEMA':
        return 'FLUXO'
    if c == 'SUPORTE AUTOMÁTICO - DESEMPENHO COMERCIAL CINEMA':
        return 'SA_DC'
    if c == 'SUPORTE AUTOMÁTICO - DESEMPENHO ARTÍSTICO':
        return 'SA_DA'
    if c.startswith('COPRODUÇÃO INTERNACIONAL'):
        return 'COPRO'
    return {'PRODUÇÃO CINEMA': 'PROD', 'CINEMA VIA DISTRIBUIDORA': 'VIA_DIST_22',
            'CINEMA NOVOS REALIZADORES': 'NOVOS', 'DESEMPENHO COMERCIAL': 'DESEMP',
            'PRODUÇÃO CINEMA VIA DISTRIBUIDORA': 'VIA_DIST_23'}.get(c)


def dados(root):
    R = lambda t: pd.read_parquet(root / f'data/ridab_cleaned/{t}.parquet')
    f = R('fomento_fsa')
    f['ano'] = f.ano_edital.astype(int)
    f = f[f.ano >= 2014].copy()
    f['fam'] = f.chamada_publica.astype(str).map(_fam)
    f = f[f.fam.notna()].copy()
    pda = R('obras_investimento_fsa_pda')
    ob = R('obras')
    b = pd.read_parquet(root / 'outputs/bases/base_obras.parquet')
    m1 = dict(zip(pda.titulo_original.map(_n), pda.cpb.map(_cpb)))
    m2 = dict(zip(b.titulo.map(_n), b.cpb.map(_cpb)))
    m3 = dict(zip(ob.titulo_original.map(_n), ob.cpb.map(_cpb)))
    f['k'] = f.titulo_projeto.map(_n)
    f['cpb'] = f.k.map(m1).fillna(f.k.map(m2)).fillna(f.k.map(m3))
    lan = R('lancamentos_distribuidoras')
    lan['c'] = lan.cpb_roe.map(_cpb)
    rv = pd.to_numeric(lan.renda_total.astype(str).str.replace('R$', '', regex=False).str.strip()
                       .str.replace('.', '', regex=False).str.replace(',', '.', regex=False),
                       errors='coerce')
    com = set(lan.c[rv > 0])
    tit = set(lan.titulo_original[(rv > 0) & lan.c.str.startswith('B')].map(_n))
    f['renda'] = f.cpb.isin(com) | f.k.isin(tit)
    # A chamada 'COPRODUÇÃO INTERNACIONAL' de 2019 mistura cinema e TV (séries e docs de TV paga).
    # Sai o projeto cujo título só casa com obra seriada ou destinada a TV/VOD. Sem casamento, fica.
    ob['k'] = ob.titulo_original.map(_n)
    _org = ob.organizacao_temporal.fillna('').str.upper()
    ob['cine'] = ~((_org.str.contains('SERIADA') & ~_org.str.startswith('NÃO'))
                   | ob.segmento_destinacao_inicial.fillna('').str.contains('TV|DEMANDA', regex=True))
    cine = ob.groupby('k').cine.any()
    tv = (f.chamada_publica == 'COPRODUÇÃO INTERNACIONAL') & f.k.map(cine).eq(False)
    f = f[~tv].copy()
    p = f.drop_duplicates(['ano', 'fam', 'k'])
    g = (p.groupby(['fam', 'ano'])
          .agg(n=('k', 'size'), renda=('renda', 'sum'), valor=('valor_contrato_brl', 'sum'),
               nomes=('chamada_publica', lambda s: ' · '.join(sorted(set(s)))))
          .reset_index())
    # 2024: só a ata de resultado (selecionados, sem contrato nos dados abertos)
    a = R('fsa_atas_resultados')
    a24 = a[(a.ano_chamada == 2024) & a.chamada.astype(str).str.contains('Producao Cinema', case=False)]
    if len(a24):
        g = pd.concat([g, pd.DataFrame([dict(fam='DA_24', ano=2024, n=len(a24), renda=0, valor=float('nan'),
                                             nomes=str(a24.chamada.iloc[0]))])], ignore_index=True)
    return g


GRUPO = {'PRODECINE 01': ('bilheteria', AZUL), 'PRODECINE 02': ('bilheteria', AZUL),
         'PRODECINE 05': ('festival', ROXO), 'CONCURSO': ('festival', ROXO), 'DA_24': ('festival', ROXO),
         'FLUXO': ('automático', OURO), 'SA_DC': ('automático', OURO), 'SA_DA': ('automático', OURO),
         'COPRO_ANT': ('coprodução', VERDE), 'COPRO': ('coprodução', VERDE),
         'PROD': ('linhas de 2022 e 2023', CINZA), 'VIA_DIST_22': ('linhas de 2022 e 2023', CINZA),
         'NOVOS': ('linhas de 2022 e 2023', CINZA), 'DESEMP': ('linhas de 2022 e 2023', CINZA),
         'VIA_DIST_23': ('linhas de 2022 e 2023', CINZA)}


def _rgba(h, a):
    h = h.lstrip('#')
    return f'rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{a})'


def figura(root):
    g = dados(root)
    ordem = [k for k, _, _ in LINHAS]
    rot = {k: r for k, r, _ in LINHAS}
    g['o'] = g.fam.map(ordem.index)
    g = g.sort_values(['ano', 'o'])
    f = go.Figure()
    # 2020 e 2021 sem edital de produção para cinema: faixa rachurada discreta
    ytop = float(g.groupby('ano').n.sum().max()) * 1.15
    f.add_scatter(x=[2019.62, 2021.38, 2021.38, 2019.62, 2019.62], y=[0, 0, ytop, ytop, 0], mode='lines',
                  fill='toself', fillcolor='rgba(0,0,0,0)', line=dict(width=0), showlegend=False, hoverinfo='skip',
                  fillpattern=dict(shape='/', fgcolor='rgba(138,147,166,.30)', size=9, solidity=0.12))
    f.add_annotation(x=2020.5, y=ytop * 0.5, text='governo<br>Bolsonaro', showarrow=False,
                     font=dict(size=11, color='#6b7280'), bgcolor='rgba(255,255,255,.85)', borderpad=3)
    f.add_vrect(x0=2021.5, x1=2024.6, fillcolor='rgba(138,147,166,.13)', line_width=0, layer='below')
    f.add_annotation(x=2021.6, y=1.0, yref='paper', xanchor='left', yanchor='bottom', showarrow=False,
                     text='ainda amadurecendo', font=dict(size=11))
    f.add_annotation(x=2021.4, y=1.0, yref='paper', xanchor='right', yanchor='bottom', showarrow=False,
                     text='o que o estudo mede', font=dict(size=11))
    vistos = set()
    for x in g.itertuples():
        grupo, c = GRUPO[x.fam]
        ata = x.fam == 'DA_24'
        nome = rot[x.fam]
        base_h = (f'<b>{nome}</b> · edital {x.ano}<br>' + (f'{x.n} selecionados na ata, ainda sem contrato '
                  'nos dados abertos' if ata else f'{x.n} projetos contratados · R$ {x.valor / 1e6:.0f} mi '
                  f'nominais<br>{x.renda} com renda medida ({100 * x.renda / x.n:.0f}%)'))
        if x.renda:
            f.add_bar(x=[x.ano], y=[x.renda], marker=dict(color=c, line=dict(color='#ffffff', width=0.6)),
                      name=grupo, legendgroup=grupo, showlegend=grupo not in vistos,
                      hovertemplate=base_h + '<extra></extra>')
            vistos.add(grupo)
        f.add_bar(x=[x.ano], y=[x.n - x.renda],
                  marker=dict(color=_rgba(c, .22), line=dict(color=c, width=0.8),
                              pattern=dict(shape='/', fgcolor=_rgba(c, .5), size=5) if ata else None),
                  name=grupo, legendgroup=grupo, showlegend=False, hovertemplate=base_h + '<extra></extra>')
    tot = g.groupby('ano').agg(n=('n', 'sum'), r=('renda', 'sum')).reset_index()
    f.add_scatter(x=tot.ano, y=tot.n, mode='text', showlegend=False, hoverinfo='skip',
                  text=[f'{r} de {n}' if a < 2024 else f'{n} na ata' for a, n, r in zip(tot.ano, tot.n, tot.r)],
                  textposition='top center', textfont=dict(size=10.5))
    f.add_bar(x=[None], y=[None], name='cheio: com renda medida · claro: ainda sem renda',
              marker=dict(color='rgba(0,0,0,0)'), showlegend=True, hoverinfo='skip')
    f.update_layout(barmode='stack', bargap=0.28, height=440, margin=dict(l=10, r=10, t=60, b=40),
                    hovermode='closest',
                    legend=dict(orientation='h', y=-0.16, x=0, yanchor='top', font=dict(size=11)))
    f.update_xaxes(range=[2013.4, 2024.6], dtick=1, title=None)
    f.update_yaxes(title='projetos contratados', range=[0, float(tot.n.max()) * 1.15])
    spec = json.loads(f.to_json())
    return dict(
        secao='c2', par=0,
        titulo='Os editais de produção para cinema do FSA, e quantos filmes de cada um já dá para medir',
        legenda=('Cada barra é um ano de edital, empilhada pelas chamadas de produção para cinema daquele ano, com '
                 'a cor do critério. A parte cheia são os projetos que já chegaram às salas com renda medida, a '
                 'parte clara os que ainda não. Só entram chamadas de produção para cinema, porque só cinema tem '
                 'renda de sala para medir. Da coprodução internacional de 2019, que misturava cinema e TV, tirei '
                 'os projetos de TV. Nos editais de 2014 a 2016, entre 53% e 76% dos projetos de cada '
                 'chamada já têm renda medida. Nos de 2018, entre 26% e 49%. Das chamadas de 2022 e 2023 quase '
                 'nada chegou ao mercado, e a de 2024 só tem a ata de resultado. Em 2020 e 2021, no governo '
                 'Bolsonaro, não houve edital de produção para cinema. Arranjos Regionais ficam de fora. Passe o '
                 'mouse para ver cada chamada.'),
        fonte=('RIDAB · fomento_fsa (contratos por chamada) × lancamentos_distribuidoras (renda), casados por CPB '
               'e por título · fsa_atas_resultados (2024). Casamento por título perde parte dos filmes antigos, '
               'então a proporção dos editais maduros é um piso.'),
        spec=spec)
