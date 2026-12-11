"""Matriz completa do estudo 02 ('Então, o que funciona?'), pedido de 01/12/2026.

Substitui o p_matriz_criterio antigo (5 réguas). Linhas = réguas, colunas = categorias de chamada.
Universo: obras com FSA no universo das obras com renda medida (cinema, renda de sala > 0).
Cor = posição relativa dentro da régua (0 = menor, 1 = maior); o valor está escrito na célula.

Réguas:
- tamanho: filmes, dinheiro público total e ticket médio (FSA + renúncia, deflacionado)
- renda: ROI Doméstico com todos e sem os 50 maiores sucessos (entre as obras com FSA); espectadores por R$ milhão
- internacional: ROI Internacional (média 0–100); filmes com festival internacional em número absoluto
  (pontuacao_festivais > 0; a tabela consolidada por festival casa com poucos filmes do período);
  países com VOD no exterior (média por filme)
- crítica: índice de 1 a 5, média das obras com nota (cobertura no hover)
- entrada: primeiro longa da direção; primeiro longa da produtora; fora de RJ e SP
- diversidade: direção negra e de mulheres entre contratados, por edital (BRDE/FSA, Posição_20260324.xlsx),
  só onde existe edital da mesma linha com o dado; nas outras, 'sem dado'.
"""
import json
import re
import unicodedata

import numpy as np
import pandas as pd
import plotly.graph_objects as go

import edicao_sav as S

COLS = [('SAV/MinC', 'SAV/MinC'), ('Arranjos Regionais', 'Arranjos<br>Regionais'),
        ('Festivais · Pontuação', 'Festival'), ('Bilheteria · Produtora', 'Bilheteria<br>produtora'),
        ('Bilheteria · Distribuidora', 'Bilheteria<br>distribuidora'), ('Automático', 'Automático'),
        ('Coprodução Intl', 'Coprodução'), ('Add-on FSA (Compl./Comerc.)', 'Comple-<br>mentação e<br>comerciali-<br>zação')]
FEST = ['Cannes', 'Berlim', 'Veneza', 'Sundance', 'Locarno', 'TIFF', 'San Seb.', 'Rotterdam', 'Annecy', 'Havana',
        'NYFF', 'BFI London']


def _tn(s):
    s = unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().upper()
    s = re.sub(r'[^A-Z0-9 ]', ' ', s)
    s = re.sub(r'^(O|A|OS|AS)\s+', '', s.strip())
    return re.sub(r'\s+', ' ', s).strip()


def _div_extra():
    """Raça e gênero para coprodução e complementação/comercialização, do agregado por grupo."""
    from pathlib import Path
    G = pd.read_csv(Path(__file__).resolve().parents[1] / 'insumos/diversidade_direcao_grupos.csv').set_index('grupo')
    out = {}
    for g in ('Coprodução Intl', 'Add-on FSA (Compl./Comerc.)'):
        s = G.loc[g]
        out[g] = (s.negra_c / s.raca_c, s.fem_c / s.gen_c, int(s.raca_c))
    return out


def dados(root):
    b = pd.read_parquet(root / 'outputs/bases/base_obras.parquet')
    r = b[b.universo_retorno & (b.inv_fsa > 0)].copy()
    r['g'] = r.cat_nova
    r.loc[r.chamada.astype(str).str.startswith('SAV'), 'g'] = 'SAV/MinC'
    r.loc[r.chamada.astype(str) == 'ARRANJOS REGIONAIS', 'g'] = 'Arranjos Regionais'
    r.loc[r.g.isin(['Automático Bilheteria', 'Automático Festivais']), 'g'] = 'Automático'
    # a tabela consolidada por festival casa com poucos filmes do período; uso a pontuação de festival
    # internacional da base (componente de 70% do ROI Internacional): filme com pontuação > 0
    r['n_fest'] = (r.pontuacao_festivais.fillna(0) > 0).astype(int)
    top = r.receita_ref.rank(ascending=False) <= 50
    # estreantes por obra (mesma regra da seção SAV e Arranjos)
    e = S.desempenho_obras(root)
    r = r.merge(e[['cpb', 'dir_estr', 'prod_estr']], on='cpb', how='left')
    top = top.values
    dv = {d.g: (d.negra, d.fem, d.n_raca) for d in S.diversidade().itertuples()}
    dv.update(_div_extra())
    linhas = []
    for g, _ in COLS:
        m = (r.g == g).values
        x = r[m]
        s = x[~top[m]]
        crit = x.critica_indice_1_5.where(x.critica_indice_1_5 > 0)
        neg, fem, nd = dv.get(g, (np.nan, np.nan, 0))
        if nd < S.MIN_PESSOAS:  # mínimo de segurança: grupo pequeno não entra
            neg, fem = np.nan, np.nan
        linhas.append(dict(
            g=g, n=len(x), total=x.inv_total.sum() / 1e6, ticket=x.inv_total.mean() / 1e6,
            dom=x.receita_ref.sum() / x.inv_total.sum(), sem=s.receita_ref.sum() / s.inv_total.sum(),
            esp=x.publico_domestico.sum() / (x.inv_total.sum() / 1e6),
            intl=x.roi_internacional_0_100.fillna(0).mean(), fest=x.n_fest.sum(),
            vod=x.vod_n_paises.fillna(0).mean(), crit=crit.mean(), crit_cob=crit.notna().mean(),
            # coprodução: diretor estrangeiro aparece como estreante no cadastro brasileiro
            dir_estr=np.nan if g == 'Coprodução Intl' else x.dir_estr.mean(), prod_estr=x.prod_estr.mean(), fora=(~x.uf.isin(['RJ', 'SP'])).mean(),
            negra=neg, fem=fem, n_div=nd))
    return pd.DataFrame(linhas)


REGUAS = [  # chave, rótulo, formato
    ('n', 'filmes com renda medida', lambda v: f'{v:.0f}'),
    ('total', 'dinheiro público total (R$ mi)', lambda v: f'{v:.0f}'),
    ('ticket', 'ticket médio (R$ mi)', lambda v: f'{v:.2f}'),
    ('dom', 'ROI Doméstico, todos os filmes', lambda v: f'{v:.2f}'),
    ('sem', 'ROI Doméstico, sem os 50 maiores', lambda v: f'{v:.2f}'),
    ('esp', 'espectadores por R$ milhão', lambda v: f'{v:,.0f}'.replace(',', '.')),
    ('intl', 'ROI Internacional (média)', lambda v: f'{v:.2f}'),
    ('fest', 'filmes com festival internacional', lambda v: f'{v:.0f}'),
    ('vod', 'países com VOD no exterior (média por filme)', lambda v: f'{v:.2f}'),
    ('crit', 'crítica (1 a 5)', lambda v: f'{v:.2f}'),
    ('dir_estr', 'primeiro longa da direção', lambda v: f'{100 * v:.0f}%'),
    ('prod_estr', 'primeiro longa da produtora', lambda v: f'{100 * v:.0f}%'),
    ('fora', 'fora de RJ e SP', lambda v: f'{100 * v:.0f}%'),
    ('negra', 'direção negra (por edital)', lambda v: f'{100 * v:.0f}%'),
    ('fem', 'direção de mulheres (por edital)', lambda v: f'{100 * v:.0f}%'),
]


def figura(root):
    t = dados(root)
    xs = [c for _, c in COLS]
    z, txt, hov = [], [], []
    for k, rot, fmt in REGUAS:
        v = t[k].astype(float).values
        ok = ~np.isnan(v)
        lo, hi = (v[ok].min(), v[ok].max()) if ok.any() else (0, 1)
        z.append([(x - lo) / (hi - lo) if (ok[i] and hi > lo) else None for i, x in enumerate(v)])
        txt.append([fmt(x).replace('.', ',') if k not in ('esp',) and ok[i] else (fmt(x) if ok[i] else 'sem dado')
                    for i, x in enumerate(v)])
        hv = []
        for i, a in t.iterrows():
            extra = ''
            if k == 'crit':
                extra = f'<br>{100 * a.crit_cob:.0f}% dos filmes têm nota'
            if k in ('negra', 'fem'):
                extra = (f'<br>{a.n_div:.0f} pessoas na direção contratada com o dado' if a.n_div
                         else '<br>não há edital desta linha com o dado')
            hv.append(f'<b>{xs[i].replace("<br>", " ").replace("- ", "")}</b><br>{rot}: {txt[-1][i]}{extra}<extra></extra>')
        hov.append(hv)
    f = go.Figure(go.Heatmap(z=z, x=xs, y=[r for _, r, _ in REGUAS], text=txt, texttemplate='%{text}',
                             textfont=dict(size=10), colorscale=[[0, '#eef2f7'], [1, '#7c9cc4']], zmin=0, zmax=1,
                             showscale=False, xgap=2, ygap=2, hovertemplate=hov, hoverongaps=False))
    f.update_xaxes(side='top', tickfont=dict(size=9), tickangle=0)
    f.update_yaxes(autorange='reversed', tickfont=dict(size=10))
    f.update_layout(height=520, margin=dict(l=10, r=10, t=72, b=10))
    return dict(
        secao='c2', titulo='A matriz do sistema, cada categoria de chamada em todas as réguas',
        legenda=('Cada coluna é uma linha de chamada, só com filmes de cinema que têm renda de sala medida, e cada '
                 'linha é uma régua. A cor marca a posição dentro da régua, do menor (claro) ao maior (escuro), e o '
                 'valor está escrito na célula. Nenhuma coluna fica escura em tudo. Raça e gênero vêm dos editais, '
                 'não das obras, e só aparecem onde existe edital da mesma linha com o dado e pelo menos 30 pessoas. '
                 'Festival conta os filmes com pontuação em festival internacional. Passe o mouse para ver cobertura da crítica e '
                 'quantas pessoas entram em raça e gênero.'),
        fonte=('RIDAB · base_obras, obras e diretores_obras · tabela consolidada de festivais · BRDE/FSA, posição de '
               'raça e gênero por edital (Posição_20260324.xlsx).'),
        spec=json.loads(f.to_json()))
