"""03 · ranking das produtoras que mais receberam dinheiro público (10/12/2026, pedido do Cainan).

As 20 maiores por dinheiro público recebido (FSA + renúncia captada), por grupo econômico
(grupo_economico_map.csv), filmes do universo de retorno (lançados 2014–2023 com renda medida).
Painel da esquerda: o dinheiro público, FSA e renúncia. Painel da direita: a renda doméstica
que os filmes geraram, separada pelo grupo de financiamento do filme (renúncia pura, misto,
FSA puro). Mesma renda doméstica do ROI Doméstico (receita_ref), em R$ milhões de dez/2024.
"""
from pathlib import Path
import pandas as pd

from edicao_fluxo import AZUL, ROXO, OURO, _rs

NOMES = {'CONSPIRAÇÃO': 'Conspiração', 'PARIS': 'Paris', 'GULLANE': 'Gullane', 'MIGDAL': 'Migdal',
         'CAMISA LISTRADA': 'Camisa Listrada', 'ANANÃ': 'Ananã', 'CORAÇÃO DA SELVA': 'Coração da Selva',
         'GLAZ': 'Glaz', 'BANANEIRA': 'Bananeira', 'LATINAMERICA': 'Latinamerica', 'O2 CINEMA': 'O2',
         'LEREBY': 'Lereby', 'RACCORD': 'Raccord', 'MORENA': 'Morena', 'PANORAMICA': 'Panorâmica',
         'TAMBELLINI': 'Tambellini', 'FILMES DO EQUADOR': 'Filmes do Equador', 'DEZENOVE': 'Dezenove',
         'TOTAL ENTERTAINMENT': 'Total Entertainment', 'CINÉTICA': 'Cinética'}
REN = [('Renúncia pura', 'r_rp', 'renda dos filmes de renúncia pura', OURO),
       ('Misto FSA+Renúncia', 'r_mi', 'renda dos filmes mistos', ROXO),
       ('FSA puro', 'r_fp', 'renda dos filmes de FSA puro', AZUL)]


def tabela(root):
    B = pd.read_parquet(root / 'outputs/bases/base_obras.parquet')
    R = B[B.universo_retorno == True].copy()  # noqa: E712
    G = pd.read_csv(root / 'outputs/bases/grupo_economico_map.csv', sep=';', dtype=str, encoding='utf-8-sig')
    cp = R.cnpj_produtora.astype(str).str.replace(r'\D', '', regex=True).str.zfill(14)
    R['g'] = cp.map(dict(zip(G.cnpj_produtora, G.grupo))).fillna(cp)
    rs = dict(zip(G.grupo, G.razao_social)); rs.update(dict(zip(G.cnpj_produtora, G.razao_social)))
    t = R.groupby('g').agg(n=('cpb', 'size'), fsa=('inv_fsa', 'sum'), renun=('inv_renuncia', 'sum'),
                           renda=('receita_ref', 'sum'))
    for inst, col, _, _ in REN:
        t[col] = R[R.instrumento == inst].groupby('g').receita_ref.sum()
    t = t.fillna(0)
    t[['fsa', 'renun', 'renda', 'r_rp', 'r_mi', 'r_fp']] /= 1e6
    t['pub'] = t.fsa + t.renun
    t = t.sort_values('pub', ascending=False)
    def nome(g):
        u = str(rs.get(g, g)).upper()
        return next((v for k, v in NOMES.items() if k in u), u.title()[:22])
    t['nome'] = [nome(g) for g in t.index]
    return t


def figura(root, n=20):
    t = tabela(root)
    T = t.head(n)
    tot = t[['pub', 'renda']].sum()
    s = T[['fsa', 'renun', 'pub', 'renda', 'r_rp']].sum()
    y = list(T.nome)
    hov = [f'{r.n} filmes · R$ {r.pub:.0f} mi públicos · R$ {r.renda:.0f} mi de renda' for r in T.itertuples()]
    data = []
    # as duas barras de cada produtora no mesmo eixo: em cima o dinheiro público, embaixo a renda
    for nm, col, cor in (('FSA', 'fsa', AZUL), ('renúncia captada', 'renun', OURO)):
        base = T.fsa * 0 if col == 'fsa' else T.fsa
        data.append({'type': 'bar', 'orientation': 'h', 'name': nm, 'y': y, 'x': [round(v, 1) for v in T[col]],
                     'base': [round(v, 1) for v in base], 'offsetgroup': 'pub', 'marker': {'color': cor},
                     'legendgroup': 'pub', 'legendgrouptitle': {'text': 'dinheiro público recebido'},
                     'customdata': hov, 'hovertemplate': '<b>%{y}</b><br>' + nm + ' R$ %{x:.1f} mi<br>%{customdata}<extra></extra>'})
    acc = T.fsa * 0
    for _, col, nm, cor in REN:
        data.append({'type': 'bar', 'orientation': 'h', 'name': nm.replace('renda dos filmes ', 'filmes '), 'y': y,
                     'x': [round(v, 1) for v in T[col]], 'base': [round(v, 1) for v in acc], 'offsetgroup': 'renda',
                     'marker': {'color': cor, 'opacity': 0.5, 'line': {'color': cor, 'width': 1}},
                     'legendgroup': 'renda', 'legendgrouptitle': {'text': 'renda doméstica gerada'},
                     'customdata': hov, 'hovertemplate': '<b>%{y}</b><br>' + nm + ' R$ %{x:.1f} mi<br>%{customdata}<extra></extra>'})
        acc = acc + T[col]
    spec = {'data': data, 'layout': {
        'barmode': 'group', 'height': 820, 'margin': {'l': 130, 'r': 20, 't': 10, 'b': 120},
        'xaxis': {'title': {'text': 'R$ milhões (dez/2024)', 'font': {'size': 11}}, 'tickfont': {'size': 10}},
        'yaxis': {'autorange': 'reversed', 'tickfont': {'size': 11}, 'automargin': True},
        'legend': {'orientation': 'h', 'x': 0, 'y': -0.07, 'yanchor': 'top', 'font': {'size': 10.5}},
        'bargap': 0.22, 'bargroupgap': 0.05, 'hovermode': 'closest'}}
    n_mais = int((T.renda > T.pub).sum())
    return {
        'titulo': f'As {n} produtoras que mais receberam dinheiro público e a renda que os filmes delas geraram (2014–2023)',
        'legenda': (f'As {n} produtoras, por grupo econômico, que mais receberam dinheiro público nos filmes lançados em sala de '
                    '2014 a 2023 com renda medida, em R$ milhões de dez/2024, na ordem do dinheiro recebido. Em cada uma, a barra '
                    'de cima é o FSA e a renúncia captada, e a de baixo, mais clara, é a renda doméstica dos mesmos filmes, a mesma do ROI Doméstico, '
                    'separada pelo grupo de financiamento de cada filme. Juntas, elas receberam '
                    f'{100 * s.pub / tot.pub:.0f}% do dinheiro público e geraram {100 * s.renda / tot.renda:.0f}% da renda das '
                    f'{len(t)} produtoras do período. {n_mais} delas geraram mais renda do que receberam. A renda é bruta, '
                    'antes da parte das salas, da distribuidora e dos tributos, e não é lucro.'),
        'fonte': 'RIDAB, base_obras (universo de retorno, 2014–2023) e grupo_economico_map',
        'spec': spec, 'estudo': '03',
        '_info': dict(pub=round(s.pub), renda=round(s.renda), pct_pub=round(100 * s.pub / tot.pub, 1),
                      pct_renda=round(100 * s.renda / tot.renda, 1), rp=round(s.r_rp), n_mais=n_mais,
                      resto_pub=round(tot.pub - s.pub), resto_renda=round(tot.renda - s.renda), n_grupos=len(t)),
    }


if __name__ == '__main__':
    import json
    f = figura(Path(__file__).resolve().parents[1])
    print(json.dumps({k: f[k] for k in ('titulo', 'legenda', '_info')}, ensure_ascii=False, indent=1))
