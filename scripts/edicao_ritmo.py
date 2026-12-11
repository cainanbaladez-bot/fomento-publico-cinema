"""05 · testes da premissa do ritmo e da capacidade do fundo (10/12/2026, pedido do Cainan).

Gráficos das subseções "Quem lança com regularidade tem resultado melhor?" e "Quantas produtoras
cabem no FSA?". Mesma régua do scripts/13: universo de retorno (864 obras) para desempenho,
universo de aplicação para estreia e dinheiro, grupo econômico (CNPJ sem grupo = o próprio grupo).
Intervalos de confiança de 95% por bootstrap (4.000 reamostragens, semente fixa).
Os números do texto saem daqui e do scripts/edicao_testes_ritmo.py (que só imprime).

figuras(root) devolve {chave: {titulo, legenda, fonte, spec, estudo}} para o edicao_figs.
Rodar direto (`python scripts/edicao_ritmo.py`) imprime os números.
"""
from pathlib import Path
import numpy as np
import pandas as pd

LAR, CINZA, AZUL, VERDE, CORAL = '#d97706', '#8a93a6', '#38bdf8', '#34d399', '#f87171'
FONTE = 'RIDAB · base_obras × grupo econômico (outputs/bases/grupo_economico_map.csv), 2014–2023'


def _v(x, d=2):
    return f'{x:.{d}f}'.replace('.', ',')


def _base(root):
    root = Path(root)
    B = pd.read_parquet(root / 'outputs/bases/base_obras.parquet')
    gm = pd.read_csv(root / 'outputs/bases/grupo_economico_map.csv', sep=';', dtype=str, encoding='utf-8-sig')
    m = dict(zip(gm.cnpj_produtora, gm.grupo))
    B['g'] = B.cnpj_produtora.map(lambda c: m.get(c, c))
    B['intl'] = B.roi_internacional_0_100 > 0
    R = B[B.universo_retorno == True].sort_values(['g', 'ano', 'cpb']).copy()  # noqa: E712
    R['n_g'] = R.groupby('g').cpb.transform('nunique')
    R['ordem'] = R.groupby('g').cumcount() + 1
    R['dom'] = R.retorno_dom
    A = B[B.universo_aplicacao == True].copy()  # noqa: E712
    A['estreou'] = A.bilheteria_obs.fillna(0) > 0
    return R, A


def _ic(x, f, n=4000, seed=42):
    x = np.asarray(x, dtype=float)
    rng = np.random.default_rng(seed)
    b = [f(rng.choice(x, len(x))) for _ in range(n)]
    return float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))


def _barra(nome, x, y, lo, hi, cor, eixo='', fmt='{:.2f}', sufixo=''):
    return {'type': 'bar', 'name': nome, 'x': x, 'y': y, 'marker': {'color': cor},
            'xaxis': 'x' + eixo, 'yaxis': 'y' + eixo,
            'error_y': {'type': 'data', 'symmetric': False, 'array': [h - v for v, h in zip(y, hi)],
                        'arrayminus': [v - l for v, l in zip(y, lo)], 'color': '#6b7280', 'thickness': 1.2, 'width': 4},
            'customdata': [fmt.format(v).replace('.', ',') + sufixo for v in y],
            'hovertemplate': nome + '<br>%{x}: %{customdata}<extra></extra>'}


# ── teste 1 · desempenho por obra × quantas obras o grupo lançou, dentro de cada terço de valor ──────────
def fig_faixa(R):
    R = R.copy()
    R['tk'] = pd.qcut(R.inv_total, 3, labels=['terço mais barato', 'terço do meio', 'terço mais caro'])
    R['fx'] = pd.cut(R.n_g, [0, 1, 4, 99], labels=['1 obra', '2 a 4', '5 ou mais'])
    terc = list(R.tk.cat.categories)
    med = R.groupby('tk', observed=True).inv_total.median() / 1e6
    xlab = [f'{t}<br>mediana R$ {_v(med[t], 1)} mi' for t in terc]
    data = []
    for fx, cor in zip(['1 obra', '2 a 4', '5 ou mais'], [CINZA, AZUL, LAR]):
        y1, l1, h1, y2, l2, h2 = [], [], [], [], [], []
        for t in terc:
            s = R[(R.tk == t) & (R.fx == fx)]
            y1.append(float(s.dom.median())); lo, hi = _ic(s.dom, np.median); l1.append(lo); h1.append(hi)
            p = 100 * s.intl.mean(); y2.append(float(p)); lo, hi = _ic(100 * s.intl, np.mean); l2.append(lo); h2.append(hi)
        b1 = _barra(f'grupo com {fx}' if fx != '1 obra' else 'grupo com 1 obra', xlab, y1, l1, h1, cor)
        b1['legendgroup'] = fx
        b2 = _barra(b1['name'], xlab, y2, l2, h2, cor, eixo='2', fmt='{:.0f}', sufixo='%')
        b2['legendgroup'] = fx; b2['showlegend'] = False
        data += [b1, b2]
    spec = {'data': data, 'layout': {
        'height': 640, 'meta': {'alto': 640}, 'barmode': 'group', 'bargap': 0.25,
        'margin': {'l': 64, 'r': 16, 't': 34, 'b': 96},
        'grid': {'rows': 2, 'columns': 1},
        'xaxis': {'domain': [0, 1], 'anchor': 'y', 'showticklabels': False},
        'yaxis': {'domain': [0.56, 1], 'title': {'text': 'ROI Doméstico mediano', 'font': {'size': 11}}, 'rangemode': 'tozero'},
        'xaxis2': {'domain': [0, 1], 'anchor': 'y2', 'tickfont': {'size': 10.5}},
        'yaxis2': {'domain': [0, 0.42], 'title': {'text': '% com circulação internacional', 'font': {'size': 11}},
                   'ticksuffix': '%', 'rangemode': 'tozero'},
        'legend': {'orientation': 'h', 'x': 0, 'y': 1.08, 'font': {'size': 11}},
        'hovermode': 'closest'}}
    return spec


# ── teste 2 · a primeira obra de quem voltou a lançar contra a de quem parou (10/12/2026, troca o pareado) ─
def fig_primeira(R, ate=2019):
    P = R[(R.ordem == 1) & (R.ano <= ate)].copy()
    P['volta'] = P.n_g >= 2
    xs = ['parou na primeira', 'voltou a lançar']
    lin = []
    for v in (False, True):
        s = P[P.volta == v]
        d = float(s.dom.median()); dl, dh = _ic(s.dom, np.median)
        i = float(100 * s.intl.mean()); il, ih = _ic(100 * s.intl, np.mean)
        lin.append(dict(n=len(s), d=d, dl=dl, dh=dh, i=i, il=il, ih=ih, inv=float(s.inv_total.median() / 1e6)))
    xl = [f'{x}<br>{l["n"]} grupos' for x, l in zip(xs, lin)]
    cores = [CINZA, LAR]
    data = []
    for k, (x, l, c) in enumerate(zip(xl, lin, cores)):
        b1 = _barra(xs[k], [x], [l['d']], [l['dl']], [l['dh']], c); b1['showlegend'] = False
        b2 = _barra(xs[k], [x], [l['i']], [l['il']], [l['ih']], c, eixo='2', fmt='{:.0f}', sufixo='%'); b2['showlegend'] = False
        data += [b1, b2]
    spec = {'data': data, 'layout': {
        'height': 400, 'bargap': 0.45, 'margin': {'l': 64, 'r': 16, 't': 34, 'b': 60},
        'xaxis': {'domain': [0, 0.45], 'anchor': 'y', 'tickfont': {'size': 10.5}},
        'yaxis': {'title': {'text': 'ROI Doméstico mediano da 1ª obra', 'font': {'size': 11}}, 'rangemode': 'tozero'},
        'xaxis2': {'domain': [0.58, 1], 'anchor': 'y2', 'tickfont': {'size': 10.5}},
        'yaxis2': {'anchor': 'x2', 'title': {'text': '% da 1ª obra com circulação internacional', 'font': {'size': 11}},
                   'ticksuffix': '%', 'rangemode': 'tozero'},
        'hovermode': 'closest'}}
    return spec, lin


# ── teste 2 · dentro do grupo, a primeira obra contra as seguintes ────────────────────────────────────────
def fig_pareado(R):
    G = R[R.n_g >= 2]
    pr = G[G.ordem == 1].set_index('g')
    seg = G[G.ordem > 1].groupby('g').dom.median()
    J = pr[['dom', 'titulo']].join(seg.rename('seg')).dropna()
    piso = 0.002
    J['x'] = J.dom.clip(lower=piso); J['y'] = J.seg.clip(lower=piso)
    mel = J.seg > J.dom
    data = [{'type': 'scatter', 'mode': 'lines', 'x': [piso, 300], 'y': [piso, 300], 'name': 'mesmo resultado',
             'line': {'color': '#9ca3af', 'dash': 'dot', 'width': 1.4}, 'hoverinfo': 'skip'}]
    for flag, nome, cor in [(True, 'as seguintes foram melhores', AZUL), (False, 'as seguintes foram piores', LAR)]:
        s = J[mel == flag]
        data.append({'type': 'scatter', 'mode': 'markers', 'name': f'{nome} ({len(s)} grupos)', 'x': s.x.round(4).tolist(),
                     'y': s.y.round(4).tolist(), 'marker': {'color': cor, 'size': 7, 'opacity': 0.75, 'line': {'width': 0.5, 'color': '#fff'}},
                     'customdata': s.titulo.tolist(),
                     'hovertemplate': '1ª obra: %{customdata}<br>ROI Doméstico da 1ª: %{x:.3f}<br>mediana das seguintes: %{y:.3f}<extra></extra>'})
    spec = {'data': data, 'layout': {
        'height': 480, 'margin': {'l': 70, 'r': 16, 't': 16, 'b': 100},
        'xaxis': {'type': 'log', 'dtick': 1, 'title': {'text': 'ROI Doméstico da primeira obra do grupo (log)', 'font': {'size': 11}},
                  'range': [np.log10(piso) - 0.1, np.log10(300)]},
        'yaxis': {'type': 'log', 'dtick': 1, 'title': {'text': 'ROI Doméstico mediano das obras seguintes (log)', 'font': {'size': 11}},
                  'range': [np.log10(piso) - 0.1, np.log10(300)]},
        'legend': {'orientation': 'h', 'x': 0, 'y': -0.16, 'yanchor': 'top', 'font': {'size': 11}},
        'hovermode': 'closest'}}
    return spec, J, mel


# ── teste 3 · o intervalo entre dois lançamentos do mesmo grupo ───────────────────────────────────────────
def _gaps(R):
    G = R[R.n_g >= 2].copy()
    G['gap'] = G.groupby('g').ano.diff()
    return G.dropna(subset=['gap'])


def fig_intervalo(R):
    s = _gaps(R)
    s['fx'] = pd.cut(s.gap, [-1, 1, 2, 3, 99], labels=['até 1 ano', '2 anos', '3 anos', '4 anos ou mais'])
    cats = list(s.fx.cat.categories)
    n = [int((s.fx == c).sum()) for c in cats]
    y, lo, hi = [], [], []
    for c in cats:
        x = s[s.fx == c].dom
        y.append(float(x.median())); a, b = _ic(x, np.median); lo.append(a); hi.append(b)
    cores = [LAR, LAR, CINZA, CINZA]
    b1 = {'type': 'bar', 'x': cats, 'y': n, 'marker': {'color': cores}, 'xaxis': 'x', 'yaxis': 'y', 'showlegend': False,
          'text': [str(v) for v in n], 'textposition': 'outside', 'textfont': {'size': 10}, 'cliponaxis': False,
          'hovertemplate': '%{x}: %{y} intervalos<extra></extra>'}
    b2 = _barra('ROI Doméstico mediano', cats, y, lo, hi, cores, eixo='2')
    b2['showlegend'] = False
    spec = {'data': [b1, b2], 'layout': {
        'height': 420, 'margin': {'l': 64, 'r': 16, 't': 20, 'b': 70},
        'xaxis': {'domain': [0, 0.45], 'anchor': 'y', 'tickfont': {'size': 10.5},
                  'title': {'text': 'anos entre um filme e o seguinte', 'font': {'size': 11}}},
        'yaxis': {'title': {'text': 'intervalos entre lançamentos', 'font': {'size': 11}}, 'rangemode': 'tozero'},
        'xaxis2': {'domain': [0.58, 1], 'anchor': 'y2', 'tickfont': {'size': 10.5},
                   'title': {'text': 'intervalo antes da obra', 'font': {'size': 11}}},
        'yaxis2': {'anchor': 'x2', 'title': {'text': 'ROI Doméstico mediano da obra seguinte', 'font': {'size': 11}}, 'rangemode': 'tozero'},
        'hovermode': 'closest'}}
    return spec, s


# ── capacidade 1 · o que cada faixa de valor por obra entrega ─────────────────────────────────────────────
FAIXAS = [(0, 1e6, 'até R$ 1 mi'), (1e6, 2e6, 'R$ 1 a 2 mi'), (2e6, 3e6, 'R$ 2 a 3 mi'), (3e6, 5e6, 'R$ 3 a 5 mi'),
          (5e6, 8e6, 'R$ 5 a 8 mi'), (8e6, 1e13, 'acima de R$ 8 mi')]


def tab_ticket(A):
    linhas = []
    for a, b, nome in FAIXAS:
        s = A[(A.inv_total > a) & (A.inv_total <= b)]
        r = s[s.universo_retorno == True]  # noqa: E712
        linhas.append({'faixa': nome, 'n': len(s), 'estreia': 100 * s.estreou.mean(),
                       'p10k': 100 * (s.publico_domestico.fillna(0) > 10000).mean(),
                       'intl': 100 * r.intl.mean(), 'roi_med': r.dom.median() if 'dom' in r else r.retorno_dom.median()})
    return pd.DataFrame(linhas)


def fig_ticket(A):
    T = tab_ticket(A)
    xl = [f'{f}<br>{n} obras' for f, n in zip(T.faixa, T.n)]
    data = []
    for col, nome, cor in [('estreia', 'chegou à sala', CINZA), ('intl', 'teve circulação internacional', AZUL),
                           ('p10k', 'passou de 10 mil espectadores', LAR)]:
        data.append({'type': 'scatter', 'mode': 'lines+markers+text', 'name': nome, 'x': xl, 'y': T[col].round(1).tolist(),
                     'line': {'color': cor, 'width': 2.6}, 'marker': {'size': 8, 'color': cor},
                     'text': [f'{v:.0f}%' for v in T[col]], 'textposition': 'top center', 'textfont': {'size': 9.5, 'color': cor},
                     'cliponaxis': False, 'hovertemplate': nome + '<br>%{x}: %{y:.1f}%<extra></extra>'})
    spec = {'data': data, 'layout': {
        'height': 440, 'margin': {'l': 60, 'r': 16, 't': 16, 'b': 110},
        'xaxis': {'tickfont': {'size': 10}, 'title': {'text': 'dinheiro público por obra (FSA + renúncia)', 'font': {'size': 11}}},
        'yaxis': {'title': {'text': '% das obras da faixa', 'font': {'size': 11}}, 'range': [0, 108], 'ticksuffix': '%'},
        'shapes': [{'type': 'rect', 'xref': 'x', 'yref': 'paper', 'x0': 2.5, 'x1': 4.5, 'y0': 0, 'y1': 1,
                    'fillcolor': 'rgba(217,119,6,0.08)', 'line': {'width': 0}, 'layer': 'below'}],
        'legend': {'orientation': 'h', 'x': 0, 'y': -0.26, 'yanchor': 'top', 'font': {'size': 11}},
        'hovermode': 'closest'}}
    return spec, T


# ── capacidade 2 · quantas empresas cabem, com os parâmetros que a base sustenta ─────────────────────────
def cenarios(A, R):
    real = A.inv_total.sum() / 10 / 1e6            # dinheiro público executado por ano no período
    r3 = R[R.n_g >= 3].groupby('g').agg(a0=('ano', 'min'), a1=('ano', 'max'), n=('cpb', 'nunique'))
    ritmo = float(((r3.a1 - r3.a0) / (r3.n - 1)).median())
    grupos = R.groupby('g').cpb.nunique()
    return {'real_mi': real, 'pai_mi': 500.0, 'ritmo': ritmo, 'ritmo_arred': 2.0, 'tk_lo': 3.0, 'tk_hi': 5.0,
            'hoje': int(len(grupos)), 'dois_mais': int((grupos >= 2).sum()), 'tres_mais': int((grupos >= 3).sum())}


def fig_capacidade(c):
    linhas = []
    for orc, nome in [(c['real_mi'], f'dinheiro que o período<br>de fato executou<br>(R$ {c["real_mi"]:.0f} mi por ano)'),
                      (c['pai_mi'], 'PAI do PRODECINE<br>(R$ 500 mi por ano)')]:
        lo = orc / c['tk_hi'] * c['ritmo_arred']; hi = orc / c['tk_lo'] * c['ritmo_arred']
        linhas.append((nome, lo, hi))
    data = []
    for nome, lo, hi in linhas:
        data.append({'type': 'scatter', 'mode': 'lines+markers+text', 'x': [lo, hi], 'y': [nome, nome], 'showlegend': False,
                     'line': {'color': LAR, 'width': 14}, 'marker': {'size': 14, 'color': LAR},
                     'text': [f'{lo:.0f}', f'{hi:.0f}'], 'textposition': ['middle left', 'middle right'],
                     'textfont': {'size': 12, 'color': LAR}, 'cliponaxis': False,
                     'hovertemplate': f'{lo:.0f} a {hi:.0f} empresas<extra></extra>'})
    refs = [(c['hoje'], f'{c["hoje"]} grupos lançaram<br>no período', CINZA),
            (c['dois_mais'], f'{c["dois_mais"]} lançaram<br>duas vezes ou mais', AZUL),
            (c['tres_mais'], f'{c["tres_mais"]} lançaram<br>três vezes ou mais', VERDE)]
    shapes, ann = [], []
    for (x, txt, cor), xa in zip(refs, ['center', 'left', 'right']):
        shapes.append({'type': 'line', 'x0': x, 'x1': x, 'y0': -0.5, 'y1': 1.5, 'line': {'color': cor, 'dash': 'dot', 'width': 2}})
        ann.append({'x': x, 'y': 1.5, 'text': txt, 'showarrow': False, 'yanchor': 'bottom', 'xanchor': xa,
                    'xshift': {'left': 4, 'right': -4}.get(xa, 0), 'align': xa if xa != 'center' else 'center',
                    'font': {'size': 10, 'color': cor}})
    spec = {'data': data, 'layout': {
        'height': 380, 'margin': {'l': 170, 'r': 30, 't': 70, 'b': 60},
        'xaxis': {'title': {'text': 'empresas que o orçamento sustenta lançando um filme a cada dois anos', 'font': {'size': 11}},
                  'range': [0, 520], 'zeroline': False},
        'yaxis': {'range': [-0.6, 1.9], 'tickfont': {'size': 10.5}},
        'shapes': shapes, 'annotations': ann, 'hovermode': 'closest'}}
    return spec


def figuras(root):
    R, A = _base(root)
    s1 = fig_faixa(R)
    s2, J, mel = fig_pareado(R)
    s2b, lin = fig_primeira(R)
    s3, gp = fig_intervalo(R)
    s4, T = fig_ticket(A)
    c = cenarios(A, R)
    s5 = fig_capacidade(c)
    curto = gp[gp.gap <= 2].dom.median(); longo = gp[gp.gap > 2].dom.median()
    return {
        'p_ritmo_faixa': {
            'titulo': 'O filme de quem lança mais vai melhor, mesmo com o mesmo valor por obra',
            'legenda': ('As 864 obras do período, separadas em três terços pelo dinheiro público que cada uma recebeu e, dentro de '
                        'cada terço, pelo número de obras que o grupo dela lançou entre 2014 e 2023. Em cima, o ROI Doméstico '
                        'mediano. Embaixo, a parte das obras que teve alguma circulação internacional. O traço em cada barra é o '
                        'intervalo de confiança de 95%. Comparar dentro do mesmo terço tira o efeito de quem lança mais também '
                        'receber mais por obra.'),
            'fonte': FONTE, 'spec': s1, 'estudo': '05'},
        'p_ritmo_pareado': {
            'titulo': 'A segunda obra do mesmo grupo costuma ir pior do que a primeira',
            'legenda': (f'Cada ponto é um dos {len(J)} grupos que lançaram duas obras ou mais no período. Na horizontal, o ROI '
                        'Doméstico da primeira obra. Na vertical, a mediana das obras seguintes do mesmo grupo. Acima da diagonal, '
                        f'as seguintes foram melhores ({int(mel.sum())} grupos). Abaixo, piores ({int((~mel).sum())}). Os pontos '
                        'que começam alto quase sempre caem, o que indica que chega à segunda obra quem foi bem na primeira. '
                        'Escala logarítmica, ROI abaixo de 0,002 aparece no piso.'),
            'fonte': FONTE, 'spec': s2, 'estudo': '05'},
        'p_ritmo_primeira': {
            'titulo': 'A primeira obra de quem voltou a lançar já ia um pouco melhor',
            'legenda': (f'Os grupos cuja primeira obra do período saiu entre 2014 e 2019, para que todos tivessem tempo de fazer a '
                        f'segunda, separados entre os que pararam na primeira ({lin[0]["n"]}) e os que voltaram a lançar '
                        f'({lin[1]["n"]}). À esquerda, o ROI Doméstico mediano da primeira obra. À direita, a parte das primeiras obras '
                        'com alguma circulação internacional. O traço é o intervalo de confiança de 95%, e os dos dois grupos se '
                        f'sobrepõem. A primeira obra de quem voltou recebeu mediana de R$ {_v(lin[1]["inv"], 1)} milhão em dinheiro '
                        f'público, contra R$ {_v(lin[0]["inv"], 1)} milhão de quem parou.'),
            'fonte': FONTE, 'spec': s2b, 'estudo': '05'},
        'p_ritmo_intervalo': {
            'titulo': 'Quem volta a lançar volta rápido, e o filme que vem logo depois vai melhor',
            'legenda': (f'À esquerda, os {len(gp)} intervalos entre dois lançamentos seguidos do mesmo grupo, em anos. À direita, o '
                        'ROI Doméstico mediano da obra que veio depois de cada intervalo, com intervalo de confiança de 95%. Até '
                        f'dois anos, a mediana é {_v(curto)}. Depois de um intervalo maior, {_v(longo)}. A janela de dez anos '
                        'encurta os intervalos, porque quem demorou mais não aparece com a segunda obra.'),
            'fonte': FONTE, 'spec': s3, 'estudo': '05'},
        'p_cap_ticket': {
            'titulo': 'O que cada faixa de valor por obra entrega',
            'legenda': ('As obras do universo de aplicação separadas pelo dinheiro público total que receberam. Para cada faixa, a '
                        'parte que chegou à sala, a que teve circulação internacional e a que passou de 10 mil espectadores. A '
                        'faixa destacada, de R$ 3 a 5 milhões, é onde quase toda obra estreia e a circulação internacional chega '
                        'ao ponto mais alto. Acima dela cresce o público, mas a circulação internacional cai.'),
            'fonte': FONTE, 'spec': s4, 'estudo': '05'},
        'p_cap_faixas': {
            'titulo': 'Quantas empresas o orçamento sustenta, com os parâmetros que a base mostra',
            'legenda': (f'Cada barra é a faixa de empresas que um orçamento sustenta com valor por obra entre R$ 3 e 5 milhões e um '
                        f'filme a cada dois anos, o ritmo dos grupos que se mantiveram no período (mediana de {_v(c["ritmo"], 1)} '
                        'ano). A de cima usa o dinheiro público que o período de fato executou no cinema, FSA e renúncia. A de '
                        'baixo, o PAI do PRODECINE. As linhas pontilhadas são o que existe hoje.'),
            'fonte': FONTE + ' · PAI do PRODECINE', 'spec': s5, 'estudo': '05'},
    }


if __name__ == '__main__':
    import sys
    root = Path(__file__).resolve().parents[1]
    R, A = _base(root)
    print(tab_ticket(A).round(2).to_string())
    c = cenarios(A, R); print(c)
    for orc in (c['real_mi'], 500):
        print(f'orç {orc:.0f}: {orc / 5 * 2:.0f} a {orc / 3 * 2:.0f} empresas (ritmo 2); ritmo 1,7: {orc / 5 * c["ritmo"]:.0f} a {orc / 3 * c["ritmo"]:.0f}')
    _, J, mel = fig_pareado(R); print('pareado', len(J), int(mel.sum()))
    print('primeira obra (até 2019)', fig_primeira(R)[1])
    _, gp = fig_intervalo(R); print('gaps', len(gp), gp.gap.value_counts().sort_index().to_dict())
    sys.exit(0)
