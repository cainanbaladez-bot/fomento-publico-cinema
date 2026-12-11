"""Ajustes dos gráficos da EDIÇÃO (scripts/44), sem mexer nos JSON do site.

Pedido do Cainan (comentário no artifact do estudo 02, 30/11/2026):
- usar sempre as métricas canônicas, com o nome delas: **ROI Doméstico**
  (receita de referência ÷ FSA+renúncia) e **ROI Internacional** (o índice 0–100
  `roi_internacional_0_100`, média das obras, sem circulação internacional = 0). O "% com sinal
  internacional" só entra como complemento.
- nenhum rótulo cortado com "…" nos gráficos.

Os gráficos de origem (scripts/23 e 24) usavam "retorno internacional por R$ milhão";
aqui esses painéis são refeitos com a média do índice, lida de outputs/bases/base_obras.
Uso: `from edicao_figs import ajusta; ajusta(FIGS, ROOT)` antes do parse.
"""
import base64
import copy
import re

import numpy as np
import pandas as pd

ROI_DOM = 'ROI Doméstico'
ROI_INT = 'ROI Internacional'


def _arr(v):
    """Plotly typed array (bdata) ou lista -> np.array."""
    if isinstance(v, dict) and 'bdata' in v:
        a = np.frombuffer(base64.b64decode(v['bdata']), dtype=np.dtype(v['dtype']))
        if 'shape' in v:
            a = a.reshape([int(x) for x in str(v['shape']).split(',')])
        return a
    return np.array(v)


def _base(root):
    b = pd.read_parquet(root / 'outputs/bases/base_obras.parquet')
    r = b[b.universo_retorno].copy()
    r['intl'] = r.roi_internacional_0_100.fillna(0)
    return b, r


def _dom(g):
    return g.receita_ref.sum() / g.inv_total.sum()


# trocas exatas (antes das regras gerais): nomes dos grupos do estudo 04, a conta do FSA
# no estudo 03 e o universo. Desde 30/11/2026 o texto não fala mais em "retorno".
TROCAS = [
    ('Pequeno Porte com algum retorno', 'Pequeno porte com algum ROI'),
    ('Pequeno Porte sem retorno', 'Pequeno porte sem ROI'),
    ('Fomento Baixo Retorno', 'Fomento de baixo ROI'),
    ('Retorno Doméstico', 'Alto ROI Doméstico'),
    ('Retorno Internacional', 'Alto ROI Internacional'),
    ('Duplo Retorno', 'Duplo ROI'),
    ('duplo retorno', 'duplo ROI'),
    ('O retorno do FSA como o próprio FSA mede', 'O que volta para o FSA, como o próprio FSA mede'),
    ('retorno financeiro recolhido no ano', 'valor recolhido pelo FSA no ano'),
    ('retorno ÷ desembolso do ano (%)', 'recolhido ÷ desembolso do ano (%)'),
    ('Comparar retorno entre instrumentos', 'Comparar ROI Doméstico entre instrumentos'),
    ('universo de retorno', 'universo das obras com renda medida'),
    ('conta de retorno', 'conta dos dois ROIs'),
    ('grupos de alto retorno', 'grupos de alto ROI'),
    ('faixa de retorno', 'faixa de ROI Doméstico'),
    ('o retorno do ano', 'o ROI Doméstico do ano'),
    ('retorno (×)', 'ROI Doméstico (×)'),
    ('algum sinal internacional', 'alguma circulação internacional'),
    ('índice internacional', 'ROI Internacional'),
]


def _termos(s):
    if not isinstance(s, str):
        return s
    for x, y in TROCAS:
        s = s.replace(x, y)
    s = re.sub(r'[Rr]etorno doméstico', ROI_DOM, s)
    s = re.sub(r'[Rr]etorno internacional', ROI_INT, s)
    s = re.sub(r'sinal intl|sinal internacional', 'circulação internacional', s)
    s = s.replace('comparação de retorno', 'comparação de ROI').replace('retorno agregado', 'ROI agregado')
    return s


def _norm(x):
    import unicodedata
    return ''.join(c for c in unicodedata.normalize('NFKD', str(x)) if not unicodedata.combining(c)).upper().strip()


def _descorta(o, cheios):
    """Troca qualquer string terminada em '…' pelo nome inteiro que começa igual
    (sem diferenciar acento e caixa), devolvido no mesmo estilo do rótulo cortado."""
    if isinstance(o, str) and o.endswith('…'):
        p = o[:-1].rstrip()
        np_ = _norm(p)
        c = sorted({k for k in cheios if k.startswith(np_)}, key=len)
        if not c:
            NAO_ACHEI.add(o)
            return o
        cheio = cheios[c[0]]
        if p == p.upper():
            return cheio.upper() if any(ord(ch) > 127 for ch in p) else _norm(cheio)
        if p == p.title():
            return cheio.title()
        return cheio
    if isinstance(o, list):
        return [_descorta(x, cheios) for x in o]
    if isinstance(o, dict):
        return {k: _descorta(v, cheios) for k, v in o.items()}
    return o


NAO_ACHEI = set()


def _walk_text(o):
    if isinstance(o, str):
        return _termos(o)
    if isinstance(o, list):
        return [_walk_text(x) for x in o]
    if isinstance(o, dict):
        return {k: (v if k in ('bdata', 'dtype', 'shape') else _walk_text(v)) for k, v in o.items()}
    return o


ADDON = 'Add-on FSA (Compl./Comerc.)'


def _separa_addon(s, por_cat):
    """Pedido de 01/12/2026: separar complementação de comercialização no h_criterio.
    As 51 obras só com add-on viram três barras sem dupla contagem: só complementação,
    só comercialização e as que tiveram as duas (marcações tem_complementacao / tem_comercializacao)."""
    a = por_cat.get(ADDON)
    if a is None:
        return
    c = a.tem_complementacao.fillna(False).astype(bool)
    m = a.tem_comercializacao.fillna(False).astype(bool)
    partes = [('Só complementação', a[c & ~m], '#f87171'), ('Só comercialização', a[m & ~c], '#fb923c'),
              ('Complementação e comercialização', a[c & m], '#fca5a5')]
    d0, d1 = s['data'][0], s['data'][1]
    i = d0['y'].index(ADDON)
    cd0 = _arr(d0['customdata']).tolist() if isinstance(d0['customdata'], dict) else list(d0['customdata'])
    cd1 = list(d1['customdata'])
    x0 = list(_arr(d0['x'])) if isinstance(d0['x'], dict) else list(d0['x'])
    x1 = list(d1['x'])
    ys, c0, c1, xx0, xx1, cor = [], [], [], [], [], []
    for nome, g, k in partes:
        ys.append(nome); cor.append(k)
        xx0.append(float(_dom(g))); xx1.append(float(g.intl.mean()))
        c0.append([len(g), g.inv_total.sum() / 1e6, g.inv_total.mean() / 1e6])
        c1.append([100 * (g.intl > 0).mean(), len(g)])
    for d, xs, xn, cd, cn in ((d0, x0, xx0, cd0, c0), (d1, x1, xx1, cd1, c1)):
        d['y'] = d['y'][:i] + ys + d['y'][i + 1:]
        d['x'] = [float(v) for v in xs[:i]] + xn + [float(v) for v in xs[i + 1:]]
        d['customdata'] = [list(map(float, v)) for v in cd[:i]] + cn + [list(map(float, v)) for v in cd[i + 1:]]
        mc = d['marker']['color']
        d['marker']['color'] = mc[:i] + cor + mc[i + 1:]


def _tira_addon(s):
    """Tira a barra Add-on (complementação/comercialização) do h_criterio, nos dois painéis."""
    for d in s['data'][:2]:
        ys = list(d['y'])
        if ADDON not in ys:
            continue
        i = ys.index(ADDON)
        n = len(ys)
        for c in ('x', 'y', 'customdata', 'text'):
            if c in d and d[c] is not None and not isinstance(d[c], str):
                a = _arr(d[c]) if isinstance(d[c], dict) else d[c]
                a = a.tolist() if hasattr(a, 'tolist') else list(a)
                if len(a) == n:
                    d[c] = a[:i] + a[i + 1:]
        mc = (d.get('marker') or {}).get('color')
        if isinstance(mc, list) and len(mc) == n:
            d['marker']['color'] = mc[:i] + mc[i + 1:]


ARR = 'Arranjos Regionais'


def _fora_arranjos(FIGS):
    """Arranjos Regionais saem dos gráficos do estudo 02 (pedido de 30/11/2026: o recorte
    do texto exclui SAV e Arranjos, que terão avaliação à parte)."""
    def filtra(t, keep):
        for c in ('x', 'y', 'customdata', 'text'):
            if c in t and t[c] is not None and not isinstance(t[c], str):
                a = _arr(t[c]) if isinstance(t[c], dict) else t[c]
                t[c] = [v for v, k in zip(list(a.tolist() if hasattr(a, 'tolist') else a), keep) if k]
        m = t.get('marker') or {}
        if isinstance(m.get('color'), list):
            m['color'] = [v for v, k in zip(m['color'], keep) if k]

    v = FIGS.get('h_criterio')
    if v:
        for t in v['spec']['data']:
            filtra(t, [y != ARR for y in t['y']])
        v['titulo'] = v['titulo'].replace('as oito categorias', 'as sete categorias').replace('as sete categorias', 'as seis categorias')
    for k in ('h_anatomia', 'h_dinheiro', 'p_pareto'):
        v = FIGS.get(k)
        if v:
            v['spec']['data'] = [t for t in v['spec']['data'] if t.get('name') != ARR]
    v = FIGS.get('h_intl_publico')
    if v:
        t = v['spec']['data'][0]
        keep = [(cd[0] != ARR) for cd in t['customdata']]
        filtra(t, keep)
        v['legenda'] = v['legenda'].replace('As 18 obras', f'As {sum(keep)} obras').replace(
            'que as financiou.', 'que as financiou, sem Arranjos Regionais. Em cinza, obras sem chamada do FSA.')
    v = FIGS.get('p_matriz_criterio')
    if v:
        h = v['spec']['data'][0]
        keep = [y != ARR for y in h['y']]
        z = _arr(h['z']).astype(float)
        h['y'] = [y for y, k in zip(h['y'], keep) if k]
        h['text'] = [r for r, k in zip(h['text'], keep) if k]
        z = z[np.array(keep)]
        for j in range(z.shape[1]):  # cor = posição relativa na coluna, refeita sem a linha
            col = np.array([float(re.sub(r'[^0-9,.-]', '', r[j]).replace('.', '').replace(',', '.'))
                            if '.' in r[j] and r[j].count('.') == 1 and len(r[j].split('.')[1]) == 3 and '×' not in r[j]
                            else float(re.sub(r'[^0-9.-]', '', r[j])) for r in h['text']])
            z[:, j] = 1.0 if col.max() == col.min() else (col - col.min()) / (col.max() - col.min())
        h['z'] = z.tolist()


def ajusta(FIGS, root):
    b, r = _base(root)
    cats = sorted(r.cat_nova.dropna().unique(), key=len, reverse=True)
    nomes = list(cats) + list(b.titulo.dropna().astype(str))
    pr = pd.read_parquet(root / 'outputs/bases/base_produtoras.parquet')
    nomes += list(pr.grupo.dropna().astype(str))
    for arq in ('produtoras_independentes', 'atividades_economicas_agentes_regulares', 'obras'):
        f = root / f'data/ridab_cleaned/{arq}.parquet'
        if f.exists():
            t = pd.read_parquet(f)
            for col in ('razao_social', 'titulo_original', 'titulo_brasil', 'titulo'):
                if col in t.columns:
                    nomes += list(t[col].dropna().astype(str))
    cheios = {}
    for n in sorted(set(nomes), key=len):
        cheios.setdefault(_norm(n), n)
    por_cat = {c: g for c, g in r.groupby('cat_nova')}

    # ---- h_criterio: painel direito vira ROI Internacional (média do índice)
    v = FIGS.get('h_criterio')
    if v:
        s = v['spec']
        d1 = s['data'][1]
        ys = [c if c in por_cat else next(k for k in por_cat if k.startswith(c.rstrip('…'))) for c in d1['y']]
        d1['x'] = [float(por_cat[c].intl.mean()) for c in ys]
        cd = _arr(d1['customdata'])
        d1['customdata'] = cd.tolist()
        d1['hovertemplate'] = ('<b>%{y}</b><br>' + ROI_INT + ' %{x:.2f} (índice 0–100, média das obras)'
                               '<br>%{customdata[0]:.1f}%% das %{customdata[1]:.0f} obras com algum ponto<extra></extra>')
        s['layout']['annotations'][0]['text'] = ROI_DOM + ' (renda ÷ investimento público)'
        s['layout']['annotations'][1]['text'] = ROI_INT + ' (média, 0–100)'
        v['legenda'] = ('Cada barra é uma categoria de chamada, com as obras do universo de retorno repartidas entre elas. '
                        'À esquerda, o ROI Doméstico, renda no Brasil por real público investido. À direita, o ROI '
                        'Internacional, o índice de circulação de 0 a 100, em média por obra. Bilheteria e festivais não '
                        'competem pela mesma régua, e cada critério entrega naquilo que pontuou.')
        # 01/12/2026: Cainan pediu para tirar complementação/comercialização daqui (têm seção própria);
        # _separa_addon fica no arquivo, sem uso.
        _tira_addon(s)
        v['titulo'] = v['titulo'].replace('as sete categorias', 'as seis categorias')
        v['legenda'] += (' Complementação e comercialização ficam de fora, porque escolhem projetos que já passaram por '
                         'outra seleção, e têm seção própria mais adiante.')

    # ---- h_anatomia: eixo vertical vira ROI Internacional
    v = FIGS.get('h_anatomia')
    if v:
        s = v['spec']
        for t in s['data']:
            c = t['name']
            if c in por_cat:
                t['y'] = [float(por_cat[c].intl.mean())]
                t['text'] = [c]
                # dois pontos quase sobrepostos: separar os rótulos
                t['textposition'] = {'Arranjos Regionais': 'bottom center', 'Automático Bilheteria': 'top right'}.get(c, 'top center')
                t['hovertemplate'] = (f'<b>{c}</b><br>{ROI_DOM} %{{x:.2f}} · {ROI_INT} %{{y:.2f}}'
                                      '<br>%{customdata[0]:.0f} obras · R$ %{customdata[1]:.0f} mi · '
                                      '%{customdata[2]:.1f}%% com alguma circulação internacional<extra></extra>')
        s['layout']['xaxis']['title']['text'] = ROI_DOM + ' (×)'
        s['layout']['yaxis']['title']['text'] = ROI_INT + ' (índice 0–100, média)'
        v['legenda'] = _termos(v['legenda'])

    # ---- h_automatismo: painel 2 vira ROI Internacional
    v = FIGS.get('h_automatismo')
    if v:
        s = v['spec']
        sel = r[r.cat_nova.isin(['Bilheteria · Distribuidora', 'Bilheteria · Produtora', 'Festivais · Pontuação'])]
        aut = r[r.cat_nova.fillna('').str.startswith('Automático')]
        s['data'][1]['y'] = [float(sel.intl.mean()), float(aut.intl.mean())]
        s['data'][1]['text'] = [f'{x:.2f}' for x in s['data'][1]['y']]
        s['layout']['annotations'][1]['text'] = ROI_INT + ' (média)'

    # ---- h_addon: mesmo recorte do texto (obras com FSA) e painel 2 = ROI Internacional
    v = FIGS.get('h_addon')
    if v:
        s = v['spec']
        f = r[r.inv_fsa > 0]
        # 30/11/2026 (auditoria): a razão agregada é puxada pelos 50 maiores sucessos, quase
        # todos sem comercialização. O painel 1 mostra o ROI Doméstico sem eles; o hover traz
        # a razão com todos e a mediana por filme.
        top = f.receita_ref.rank(ascending=False) <= 50
        doms, ints, cds = [], [], []
        for col in ('tem_complementacao', 'tem_comercializacao'):
            m = f[col].fillna(False).astype(bool)
            for g in (f[m], f[~m]):
                o = g[~top.loc[g.index]]
                doms.append(float(_dom(o))); ints.append(float(g.intl.mean()))
                cds.append([len(g), float(g.inv_total.mean() / 1e6), float(_dom(g)),
                            float((g.receita_ref / g.inv_total).median()), len(o)])
        s['data'][0]['y'] = doms; s['data'][0]['customdata'] = cds
        s['data'][1]['y'] = ints; s['data'][1]['customdata'] = cds
        s['data'][0]['text'] = [f'{x:.2f}' for x in doms]
        s['data'][1]['text'] = [f'{x:.2f}' for x in ints]
        s['data'][0]['hovertemplate'] = ('<b>%{x}</b><br>' + ROI_DOM + ' sem os 50 maiores sucessos %{y:.2f} '
                                         '(%{customdata[4]:.0f} obras)<br>com todos %{customdata[2]:.2f} · '
                                         'mediana por filme %{customdata[3]:.2f}<extra></extra>')
        s['data'][1]['hovertemplate'] = '<b>%{x}</b><br>' + ROI_INT + ' %{y:.2f} · %{customdata[0]:.0f} obras<extra></extra>'
        s['layout']['annotations'][0]['text'] = ROI_DOM + ', sem os 50 maiores sucessos'
        s['layout']['annotations'][1]['text'] = ROI_INT + ' (média)'
        v['legenda'] = ('Obras com FSA no universo das obras com renda medida. No ROI Doméstico ficam de fora os 50 '
                        'filmes de maior receita, que somam 82% da receita e quase nunca tiveram comercialização. Com '
                        'todos, a comparação fica 0,15 contra 0,50 e só mede a ausência dos sucessos. Sem eles, a '
                        'complementação não distingue e a comercialização fica um pouco acima. A comercialização também '
                        'tem ROI Internacional maior. É leitura sobre para onde a distribuição pública foi, não sobre o '
                        'efeito dela. Passe o mouse para ver a razão com todos os filmes e a mediana.')

    # ---- p_matriz_criterio: coluna "internacional por R$ mi" vira ROI Internacional
    v = FIGS.get('p_matriz_criterio')
    if v:
        s = v['spec']
        h = s['data'][0]
        ys = [c if c in por_cat else next(k for k in por_cat if k.startswith(c.rstrip('…'))) for c in h['y']]
        z = _arr(h['z']).astype(float).copy()
        xs = h['x']
        j = next(i for i, x in enumerate(xs) if 'R$ mi' in x and 'internac' in x)
        vals = np.array([por_cat[c].intl.mean() for c in ys])
        z[:, j] = (vals - vals.min()) / (vals.max() - vals.min())
        h['z'] = z.tolist()
        h['text'] = [row[:j] + [f'{vals[i]:.2f}'] + row[j + 1:] for i, row in enumerate(h['text'])]
        xs[j] = ROI_INT
        xs[[i for i, x in enumerate(xs) if 'doméstico' in x][0]] = ROI_DOM
        v['legenda'] = _termos(v['legenda'])

    # ---- h_intl_instrumento (estudo 03): barras viram ROI Internacional por instrumento
    v = FIGS.get('h_intl_instrumento')
    if v:
        s = v['spec']
        bar = s['data'][0]
        g = {k: x for k, x in r.groupby('instrumento')}
        nome = {'Renúncia pura': 'Renúncia pura', 'Misto FSA+Renúncia': 'Misto FSA+Renúncia', 'FSA puro': 'FSA puro'}
        vals = [float(g[nome[x]].intl.mean()) for x in bar['x']]
        pct = [float(100 * (g[nome[x]].intl > 0).mean()) for x in bar['x']]
        bar['y'] = vals
        bar['text'] = [f'{x:.2f}' for x in vals]
        bar['customdata'] = pct
        bar['name'] = ROI_INT + ' (média, 0–100)'
        bar['hovertemplate'] = ROI_INT + ' %{y:.2f} · %{customdata:.1f}%% das obras com circulação internacional<extra></extra>'
        s['layout']['yaxis']['title']['text'] = ROI_INT + ' (média, 0–100)'
        s['layout']['yaxis']['range'] = [0, max(vals) * 1.25]
        v['legenda'] = ('As barras são o ROI Internacional das obras de cada instrumento, a média do índice de 0 a 100. '
                        'A linha pontilhada é o ROI Doméstico do mesmo grupo. A renúncia pura lidera a renda de sala e '
                        'fica por último no internacional, com 1,35, contra 2,87 do misto e 2,57 do FSA puro. É o mesmo dinheiro '
                        'público comprando coisas diferentes, com quem decide o investimento mudando junto.')

    _fora_arranjos(FIGS)

    # ---- 02, quarto teste: linha do tempo dos editais de produção para cinema (30/11/2026)
    from edicao_timeline import figura as _timeline
    FIGS['p_timeline_editais'] = _timeline(root)
    from edicao_addon import figura as _addon  # visão geral com barras de erro (30/11/2026)
    FIGS['h_addon'] = _addon(root)
    import edicao_sav as _sav  # seção SAV e Arranjos Regionais (01/12/2026)
    FIGS['p_sav_desempenho'] = _sav.fig_desempenho(root)
    FIGS['p_sav_diversidade'] = _sav.fig_diversidade(root)
    from edicao_matriz import figura as _matriz  # matriz completa (01/12/2026)
    FIGS['p_matriz_criterio'] = _matriz(root)
    from edicao_picos import figura as _picos  # troca o p_pareto no segundo teste (01/12/2026)
    FIGS['p_roi_picos'] = _picos(root)
    from edicao_perfis import figura as _perfis  # perfis das proponentes no lugar do p_roi_picos (01/12/2026)
    FIGS['p_perfis_bilheteria'] = _perfis(root)
    from edicao_desenho import figura as _desenho  # terceiro teste, no lugar da tabela por chamada (01/12/2026)
    FIGS['p_desenho_chamadas'] = _desenho(root)
    from edicao_fluxo import figura as _fluxo  # 03, abertura: fluxo do financiamento (04/12/2026)
    FIGS['p_fluxo_financiamento'] = _fluxo(root)
    from edicao_fluxo import figura_renda as _fluxo_renda  # 03: o caminho inverso, a renda (04/12/2026)
    FIGS['p_fluxo_renda'] = _fluxo_renda(root)
    from edicao_fluxo import figura_captacao as _fluxo_capt  # 03: quem pôs a renúncia e quem captou (04/12/2026)
    FIGS['p_fluxo_captacao'] = _fluxo_capt(root)
    FIGS['p_fluxo_captacao'].pop('_info', None)
    from edicao_fluxo import figura_top20 as _top20  # 03: os 20 filmes de maior renda e com quem ela ficou (04/12/2026)
    FIGS['p_fluxo_top20'] = _top20(root)
    FIGS['p_fluxo_top20'].pop('_info', None)
    from edicao_ranking import figura as _ranking  # 03: ranking das produtoras, dinheiro × renda por grupo (10/12/2026)
    FIGS['p_ranking_produtoras'] = _ranking(root)
    FIGS['p_ranking_produtoras'].pop('_info', None)
    from edicao_raca import figuras as _raca  # 06: raça no audiovisual, da apresentação da Cinemateca Negra (10/12/2026)
    FIGS.update(_raca(root))
    from edicao_ritmo import figuras as _ritmo  # 05: testes do ritmo e da capacidade (10/12/2026)
    FIGS.update(_ritmo(root))

    # ---- todos: termos canônicos e nada cortado
    for k, v in FIGS.items():
        v['spec']['data'] = _descorta(v['spec']['data'], cheios)
        v['spec'] = _walk_text(v['spec'])
        for c in ('titulo', 'legenda', 'fonte'):
            v[c] = _termos(v.get(c))
        L = v['spec'].get('layout', {})
        for ax in [a for a in L if re.match(r'^[xy]axis\d*$', a)]:
            L[ax]['automargin'] = True
    return FIGS
