"""Fluxo do financiamento dos filmes lançados (estudo 03, abertura).

Pedido do Cainan (comentário no artifact 03, 04/12/2026): ser mais didático, deixar
claro que o estudo parte das obras lançadas e olha como foram financiadas, com um
gráfico de fluxo antes de tudo.

Sankey em R$ milhões (dez/2024), três colunas:
  filmes lançados (universo de retorno, 864) → grupo pela fonte do dinheiro
  (só FSA, FSA e renúncia, só renúncia; coluna `instrumento` da base_obras)
  → fonte (FSA = inv_fsa, renúncia fiscal = inv_renuncia).
O número de filmes vai no rótulo de cada nó. Mesmos números da primeira tabela do 03.

figura_renda(): o caminho inverso (comentário do Cainan, 04/12/2026): de que grupo de
financiamento saiu a renda doméstica (receita_ref = bilheteria + outras janelas), para
ficar claro que a maior parte veio dos filmes só com renúncia.

figura_captacao(): quem pôs a renúncia e quem captou (comentário do Cainan, 04/12/2026).
Fonte: planilha da ANCINE "Valores captados por projeto incentivado e por investidor,
2007 a 2019" (snapshot do RIDAB em dados-audiovisual-br), uma linha por projeto, investidor
e data, com o valor por mecanismo. Projeto → CPB por `obras_fomento_indireto` (SALIC só
com dígitos), só obras do universo de retorno. Deflator IPCA dez/2024 pelo ano da captação.
Cobre 539 das 629 obras com renúncia e R$ 1,50 bi dos R$ 1,60 bi (o resto é captação de
2020 em diante ou projeto sem ligação). Investidor agrupado por nome (CAT_INV); produtora =
proponente do projeto, por grupo econômico (grupo_economico_map.csv); a renda de cada filme
vai para o proponente que mais captou para ele.
"""
import pandas as pd

CINZA, AZUL, ROXO, OURO = '#8a93a6', '#38bdf8', '#6c7bf7', '#fbbf24'
GRUPOS = [('FSA puro', 'FSA puro', AZUL), ('Misto FSA+Renúncia', 'Misto FSA+Renúncia', ROXO),
          ('Renúncia pura', 'Renúncia pura', OURO)]   # nomes canônicos, "pura" e não "só" (Cainan, 08/12/2026)


def _rs(v):  # R$ milhões → texto
    return (f'R$ {v / 1000:.2f} bilhão' if v >= 1000 else f'R$ {v:.0f} milhões').replace('.', ',')


def _rgba(h, a):
    h = h.lstrip('#')
    return f'rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{a})'


def figura(root):
    B = pd.read_parquet(root / 'outputs/bases/base_obras.parquet')
    R = B[B.universo_retorno == True]  # noqa: E712
    fsa, ren = R.inv_fsa.sum() / 1e6, R.inv_renuncia.sum() / 1e6
    tot = fsa + ren
    lab = [f'<b>{len(R)} filmes lançados</b><br>{_rs(tot).replace("bilhão", "bilhões")}']
    cor = [CINZA]
    src, tgt, val, lcor, cd = [], [], [], [], []
    for inst, nome, c in GRUPOS:
        d = R[R.instrumento == inst]
        v = d.inv_total.sum() / 1e6
        lab.append(f'<b>{nome}</b><br>{len(d)} filmes · {_rs(v)}')
        cor.append(c)
        src.append(0); tgt.append(len(lab) - 1); val.append(v); lcor.append(_rgba(c, .35))
        cd.append(f'{len(d)} filmes')
    i_fsa, i_ren = len(lab), len(lab) + 1
    lab += [f'<b>FSA</b><br>{_rs(fsa)}', f'<b>Renúncia fiscal</b><br>{_rs(ren)}']
    cor += [AZUL, OURO]
    for k, (inst, nome, c) in enumerate(GRUPOS, start=1):
        d = R[R.instrumento == inst]
        for col, alvo, cc in (('inv_fsa', i_fsa, AZUL), ('inv_renuncia', i_ren, OURO)):
            v = d[col].sum() / 1e6
            if v > 0:
                src.append(k); tgt.append(alvo); val.append(v); lcor.append(_rgba(cc, .35))
                cd.append(nome)
    spec = {
        'data': [{
            'type': 'sankey', 'arrangement': 'fixed', 'valueformat': ',.0f', 'valuesuffix': ' mi',
            'node': {'label': lab, 'color': cor, 'pad': 22, 'thickness': 16,
                     'line': {'width': 0},
                     'x': [0.001, 0.5, 0.5, 0.5, 0.999, 0.999],
                     'y': [0.5, 0.07, 0.43, 0.87, 0.21, 0.71],
                     'hovertemplate': '%{label}<extra></extra>'},
            'link': {'source': src, 'target': tgt, 'value': val, 'color': lcor,
                     'hovertemplate': 'R$ %{value} de dinheiro público<extra></extra>'},
        }],
        'layout': {'height': 420, 'margin': {'l': 10, 'r': 10, 't': 34, 'b': 10}, 'font': {'size': 12},
                   'annotations': [
                       {'x': 0, 'y': 1.07, 'xref': 'paper', 'yref': 'paper', 'xanchor': 'left',
                        'showarrow': False, 'text': '1. os filmes', 'font': {'size': 11}},
                       {'x': 0.5, 'y': 1.07, 'xref': 'paper', 'yref': 'paper', 'xanchor': 'center',
                        'showarrow': False, 'text': '2. o grupo, pela fonte do dinheiro', 'font': {'size': 11}},
                       {'x': 1, 'y': 1.07, 'xref': 'paper', 'yref': 'paper', 'xanchor': 'right',
                        'showarrow': False, 'text': '3. de onde saiu o dinheiro', 'font': {'size': 11}}]},
    }
    mfsa = R.loc[R.instrumento == 'Misto FSA+Renúncia', 'inv_fsa'].sum() / 1e6
    mren = R.loc[R.instrumento == 'Misto FSA+Renúncia', 'inv_renuncia'].sum() / 1e6
    return {
        'titulo': 'Como foram financiados os filmes lançados de 2014 a 2023',
        'legenda': ('Pela fonte do dinheiro, os filmes se dividem em três grupos, FSA puro, renúncia pura e misto. '
                    f'São os {len(R)} longas lançados em sala de 2014 a 2023 com dinheiro público e renda medida. '
                    'A largura de cada faixa é o dinheiro público, em R$ milhões de dez/2024. '
                    'Da esquerda para a direita, o conjunto dos filmes, o grupo de cada filme pela fonte do '
                    'dinheiro e a fonte. Os filmes do grupo misto levaram '
                    f'{_rs(mfsa)} do FSA e {_rs(mren)} de renúncia.'),
        'fonte': 'RIDAB, base_obras (universo de retorno, 2014–2023)',
        'spec': spec,
        'estudo': '03',
    }



def figura_renda(root):
    B = pd.read_parquet(root / 'outputs/bases/base_obras.parquet')
    R = B[B.universo_retorno == True]  # noqa: E712
    tot = R.receita_ref.sum() / 1e6
    ordem = [GRUPOS[2], GRUPOS[1], GRUPOS[0]]  # maior renda em cima
    lab, cor, val, lcor = [], [], [], []
    for inst, nome, c in ordem:
        d = R[R.instrumento == inst]
        v = d.receita_ref.sum() / 1e6
        lab.append(f'<b>{nome}</b><br>{len(d)} filmes · {_rs(v)} de renda ({100 * v / tot:.0f}%)'.replace('.', ','))
        cor.append(c); val.append(v); lcor.append(_rgba(c, .35))
    lab.append(f'<b>Renda doméstica</b><br>{_rs(tot).replace("bilhão", "bilhões")}')
    cor.append(CINZA)
    # posição vertical: centro de cada bloco, proporcional à renda
    ys, acc, pad = [], 0.0, 0.04
    esp = 1 - pad * 2
    for v in val:
        h = esp * v / tot
        ys.append(min(max(acc + h / 2, 0.02), 0.98)); acc += h + pad
    spec = {
        'data': [{
            'type': 'sankey', 'arrangement': 'fixed', 'valueformat': ',.0f', 'valuesuffix': ' mi',
            'node': {'label': lab, 'color': cor, 'pad': 22, 'thickness': 16, 'line': {'width': 0},
                     'x': [0.001, 0.001, 0.001, 0.999], 'y': ys + [0.5],
                     'hovertemplate': '%{label}<extra></extra>'},
            'link': {'source': [0, 1, 2], 'target': [3, 3, 3], 'value': val, 'color': lcor,
                     'hovertemplate': 'R$ %{value} de renda doméstica<extra></extra>'},
        }],
        'layout': {'height': 380, 'margin': {'l': 10, 'r': 10, 't': 34, 'b': 10}, 'font': {'size': 12},
                   'annotations': [
                       {'x': 0, 'y': 1.08, 'xref': 'paper', 'yref': 'paper', 'xanchor': 'left',
                        'showarrow': False, 'text': '1. o grupo, pela fonte do dinheiro', 'font': {'size': 11}},
                       {'x': 1, 'y': 1.08, 'xref': 'paper', 'yref': 'paper', 'xanchor': 'right',
                        'showarrow': False, 'text': '2. a renda doméstica que gerou', 'font': {'size': 11}}]},
    }
    bil = R.bilheteria_obs.sum() / 1e6
    rp = R[R.instrumento == 'Renúncia pura']
    pinv = 100 * rp.inv_total.sum() / R.inv_total.sum()
    pren = 100 * rp.receita_ref.sum() / R.receita_ref.sum()
    return {
        'titulo': 'De onde saiu a renda doméstica dos filmes lançados de 2014 a 2023',
        'legenda': (f'Os mesmos {len(R)} longas do gráfico anterior. A largura de cada faixa é a renda doméstica, '
                    f'em R$ milhões de dez/2024. São {_rs(bil).replace("bilhão", "bilhões")} de bilheteria, e o resto vem '
                    'das outras janelas no Brasil. Os filmes de renúncia pura receberam '
                    f'{pinv:.0f}% do dinheiro público e geraram {pren:.0f}% da renda.'),
        'fonte': 'RIDAB, base_obras (universo de retorno, 2014–2023)',
        'spec': spec,
        'estudo': '03',
    }



XLSX_INV = ('insumos/ancine/'
            'valores-captados-por-projeto-incentivado-e-por-investidor-em-reais-r-2007-a-2019.xlsx')
_EST = (r'BNDES|PETROBR|BB ADMIN|BANCO DO BRASIL|CAIXA ECON|SABESP|ELETROBR|FINAME|ESTADO DO RIO GRANDE|'
        r'BANRISUL|CEMIG|CORREIOS|BANCO DO NORDESTE|BANCO DA AMAZ|FURNAS|COPEL|ITAIPU|CHESF|ELETRONORTE|'
        r'SANEPAR|INFRAERO|SERPRO|BADESUL|BRDE')
_MAJ = (r'FOX|TWENTIETH|TCF |BUENA VISTA|DISNEY|WARNER|PARAMOUNT|VIACOM|UNIVERSAL|UNITED INTERNATIONAL '
        r'PICTURES|SONY|COLUMBIA|METRO.GOLDWYN|MGM|HBO|TURNER')
# (categoria, do setor audiovisual?, cor)
CAT_INV = [('Grupo Globo', True, '#2f86c4'), ('Majors estadunidenses', True, '#6c7bf7'),
           ('Telecine', True, '#a78bfa'), ('Outras distribuidoras e programadoras', True, '#7dd3fc'),
           ('Estatais', False, '#d9a441'), ('Outras empresas', False, '#fbbf24'), ('Funcines', False, '#f5d58a')]
CURTO = {'GULLANE': 'Gullane', 'CONSPIRA': 'Conspiração', 'CAMISA LISTRADA': 'Camisa Listrada',
         'MIGDAL': 'Migdal', 'LATINAMERICA': 'LatinAmerica', 'PARIS PRODU': 'Paris',
         'CORAÇÃO DA SELVA': 'Coração da Selva', 'ANANÃ': 'Ananã', 'QUEROSENE': 'Querosene',
         'O2 CINEMA': 'O2', 'TAMBELLINI': 'Tambellini', 'LEREBY': 'Lereby', 'GLAZ': 'Glaz'}


def _cat_inv(nome, mec):
    import re
    n = str(nome).upper()
    if 'GLOBO COMUNICA' in n or 'GLOBOSAT' in n:
        return 'Grupo Globo'
    if 'TELECINE' in n:
        return 'Telecine'
    if re.search(_MAJ, n):
        return 'Majors estadunidenses'
    if mec == 'funcines' or 'FUNCINE' in n:
        return 'Funcines'
    if mec in ('a3', 'a3a', 'a39'):
        return 'Outras distribuidoras e programadoras'
    if re.search(_EST, n):
        return 'Estatais'
    return 'Outras empresas'


def captacao(root):
    """Uma linha por projeto × investidor × mecanismo, ligada à obra (R$ dez/2024)."""
    import re
    nc = lambda s: re.sub(r'[^0-9A-Z]', '', str(s).upper())
    sal = lambda s: re.sub(r'\D', '', re.sub(r'\.0$', '', str(s))).lstrip('0')
    X = pd.read_excel(root / XLSX_INV, header=2)
    X.columns = ['ano', 'salic', 'projeto', 'prop', 'cnpj_prop', 'uf_prop', 'inv', 'cnpj_inv', 'uf_inv',
                 'data', 'rouanet', 'a1', 'a1a', 'a3', 'a3a', 'a39', 'funcines']
    X['ano'] = pd.to_datetime(X.ano, errors='coerce').dt.year
    mec = ['rouanet', 'a1', 'a1a', 'a3', 'a3a', 'a39', 'funcines']
    for m in mec:
        X[m] = pd.to_numeric(X[m], errors='coerce').fillna(0)
    L = X.melt(id_vars=['ano', 'salic', 'prop', 'cnpj_prop', 'inv'], value_vars=mec, var_name='mec', value_name='v')
    L = L[L.v > 0].copy()
    L['k'] = L.salic.map(sal)
    rid = root / 'data/ridab_cleaned'
    D = pd.read_parquet(rid / 'deflator_ipca.parquet')[['ano', 'fator_real_2024']]
    L = L.merge(D, on='ano', how='left')
    L['r'] = L.v * L.fator_real_2024
    O = pd.read_parquet(rid / 'obras_fomento_indireto.parquet')
    O['k'] = O.numero_salic.map(sal)
    O['cpbn'] = O.cpb.map(nc)
    O = O[(O.k != '') & (O.cpbn.str.len() > 4)].drop_duplicates(['k', 'cpbn'])
    B = pd.read_parquet(root / 'outputs/bases/base_obras.parquet')
    R = B[B.universo_retorno == True].copy()  # noqa: E712
    R['cpbn'] = R.cpb.map(nc)
    L = L.merge(O[['k', 'cpbn']], on='k')
    L = L[L.cpbn.isin(set(R.cpbn))].copy()
    L['cat'] = [_cat_inv(n, m) for n, m in zip(L.inv, L.mec)]
    G = pd.read_csv(root / 'outputs/bases/grupo_economico_map.csv', sep=';', dtype=str, encoding='utf-8-sig')
    L['cp'] = L.cnpj_prop.astype(str).str.replace(r'\D', '', regex=True).str.zfill(14)
    L['g'] = L.cp.map(dict(zip(G.cnpj_produtora, G.grupo))).fillna(L.cp)
    return L, R


def figura_captacao(root, n_prod=10):
    L, R = captacao(root)
    tot = L.r.sum() / 1e6
    # dono de cada filme = proponente que mais captou para ele; renda vai para ele
    dono = (L.groupby(['cpbn', 'g']).r.sum().reset_index().sort_values('r')
            .drop_duplicates('cpbn', keep='last').set_index('cpbn').g)
    Rf = R[R.cpbn.isin(dono.index)].assign(g=lambda d: d.cpbn.map(dono))
    P = pd.DataFrame({'cap': L.groupby('g').r.sum() / 1e6, 'renda': Rf.groupby('g').receita_ref.sum() / 1e6,
                      'n': Rf.groupby('g').size()}).fillna(0).sort_values('cap', ascending=False)
    nome = L.groupby('g').prop.agg(lambda s: s.value_counts().index[0])

    def curto(g):
        n = str(nome[g]).upper()
        return next((v for k, v in CURTO.items() if k in n), str(nome[g]).title()[:24])
    top = list(P.index[:n_prod])
    L['gg'] = L.g.where(L.g.isin(top), 'outras')
    cat = L.groupby('cat').r.sum() / 1e6
    setor = sum(cat.get(c, 0) for c, s, _ in CAT_INV if s)
    lab = [f'<b>Do setor audiovisual</b><br>{_rs(setor)} ({100 * setor / tot:.0f}%)',
           f'<b>De fora do setor</b><br>{_rs(tot - setor)} ({100 * (tot - setor) / tot:.0f}%)']
    cor = ['#2f86c4', '#d9a441']
    xs, ys = [0.001, 0.001], [0.27, 0.78]
    src, tgt, val, lcor = [], [], [], []
    idx = {}
    for c, s, cc in CAT_INV:
        v = cat.get(c, 0)
        idx[c] = len(lab)
        lab.append(f'<b>{c}</b><br>{_rs(v)}')
        cor.append(cc); xs.append(0.42)
        src.append(0 if s else 1); tgt.append(idx[c]); val.append(v); lcor.append(_rgba(cc, .35))
    resto = P.drop(top)
    for g in top + ['outras']:
        idx[g] = len(lab)
        if g == 'outras':
            lab.append(f'<b>Outras {len(resto)} produtoras</b><br>{_rs(resto.cap.sum())} captados'
                       f' · renda {_rs(resto.renda.sum())}')
        else:
            lab.append(f'<b>{curto(g)}</b> · {_rs(P.cap[g])} · renda {_rs(P.renda[g])}')
        cor.append('#8a93a6'); xs.append(0.999)
    F = L.groupby(['cat', 'gg']).r.sum() / 1e6
    corcat = {c: cc for c, _, cc in CAT_INV}
    for (c, g), v in F.items():
        if v > 0.05:
            src.append(idx[c]); tgt.append(idx[g]); val.append(v); lcor.append(_rgba(corcat[c], .30))
    # posição vertical fixa: categorias pela ordem, produtoras pela ordem, proporcional ao valor
    def empilha(vals, pad=0.025):
        esp = 1 - pad * (len(vals) - 1)
        out, acc = [], 0.0
        for v in vals:
            h = esp * v / sum(vals)
            out.append(min(max(acc + h / 2, 0.01), 0.99)); acc += h + pad
        return out
    ys += empilha([cat.get(c, 0) for c, _, _ in CAT_INV])
    ys += empilha([P.cap[g] for g in top] + [resto.cap.sum()], pad=0.012)
    spec = {
        'data': [{
            'type': 'sankey', 'arrangement': 'fixed', 'valueformat': ',.0f', 'valuesuffix': ' mi',
            'node': {'label': lab, 'color': cor, 'pad': 6, 'thickness': 14, 'line': {'width': 0},
                     'x': xs, 'y': ys, 'hovertemplate': '%{label}<extra></extra>'},
            'link': {'source': src, 'target': tgt, 'value': val, 'color': lcor,
                     'hovertemplate': '%{source.label} → %{target.label}<br>R$ %{value}<extra></extra>'},
        }],
        'layout': {'height': 520, 'margin': {'l': 10, 'r': 10, 't': 34, 'b': 10}, 'font': {'size': 11},
                   'annotations': [
                       {'x': 0, 'y': 1.06, 'xref': 'paper', 'yref': 'paper', 'xanchor': 'left',
                        'showarrow': False, 'text': '1. de onde vem', 'font': {'size': 11}},
                       {'x': 0.42, 'y': 1.06, 'xref': 'paper', 'yref': 'paper', 'xanchor': 'center',
                        'showarrow': False, 'text': '2. quem investiu', 'font': {'size': 11}},
                       {'x': 1, 'y': 1.06, 'xref': 'paper', 'yref': 'paper', 'xanchor': 'right',
                        'showarrow': False, 'text': '3. quem captou, quanto, e a renda dos filmes',
                        'font': {'size': 11}}]},
    }
    t = P.head(n_prod)
    info = dict(tot=tot, setor=setor, n_obras=L.cpbn.nunique(), n_ren=int((R.inv_renuncia > 0).sum()),
                base=R.inv_renuncia.sum() / 1e6, n_prod=len(P), cap10=t.cap.sum() / P.cap.sum(),
                renda10=t.renda.sum() / P.renda.sum(), renda_tot=P.renda.sum(), cat=cat.to_dict(),
                top=[(curto(g), P.cap[g], P.renda[g], int(P.n[g])) for g in top],
                top_renda=[(curto(g), P.cap[g], P.renda[g]) for g in P.sort_values('renda', ascending=False).index[:10]])
    return {
        'titulo': 'Quem pôs a renúncia fiscal nos filmes e quais produtoras captaram',
        'legenda': (f'Os {info["n_obras"]} filmes com renúncia lançados de 2014 a 2023 cuja captação a ANCINE publica '
                    f'por investidor, de 2007 a 2019. Somam {_rs(tot)}, de {_rs(info["base"])} de renúncia desses '
                    'filmes, em R$ milhões de dez/2024. Investidor agrupado pelo nome. Do setor audiovisual são o Grupo '
                    'Globo, as majors estadunidenses, a Telecine e as demais distribuidoras e programadoras que investiram '
                    'pelos artigos 3º e 3º-A da Lei do Audiovisual e 39 da MP 2.228-1. De fora do setor são as empresas '
                    'que investiram pelos artigos 1º e 1º-A, que qualquer empresa pode usar, e os Funcines. Produtora é a proponente do projeto, por grupo econômico. A renda '
                    'é a renda doméstica dos filmes de cada produtora.'),
        'fonte': 'ANCINE, valores captados por projeto incentivado e por investidor (2007–2019), e RIDAB, base_obras',
        'spec': spec,
        'estudo': '03',
        '_info': info,
    }



INV_CURTO = [('PARAMOUNT', 'Paramount'), ('VIACOM', 'Paramount'), ('GLOBOSAT', 'Globo'), ('GLOBO', 'Globo'),
             ('UNIVERSAL', 'Universal'), ('UNITED INTERNATIONAL', 'UIP'), ('BUENA VISTA', 'Disney'),
             ('DISNEY', 'Disney'), ('TWENTIETH', 'Fox'), ('TCF', 'Fox'), ('FOX', 'Fox'), ('WARNER', 'Warner'),
             ('SONY', 'Sony'), ('COLUMBIA', 'Sony'), ('TELECINE', 'Telecine'), ('BB ADMIN', 'Banco do Brasil'),
             ('BANCO DO BRASIL', 'Banco do Brasil'), ('BNDES', 'BNDES'), ('CONSTELLATION', 'Constellation'),
             ('PROSCENIUM', 'Proscenium'), ('BRASIL PREV', 'Brasilprev'), ('FREEWAY', 'Freeway'),
             ('COLGATE', 'Colgate'), ('SUZANO', 'Suzano'), ('INVESTMAGE', 'Funcine Investmage'),
             ('FUNCINE', 'Funcine'), ('SARAVA', 'Saravá'), ('PASTIFICIO SELMI', 'Selmi'), ('CAIXA', 'Caixa')]
PROD_CURTO = dict(CURTO, **{'A FABRICA': 'A Fábrica', 'GLAZ': 'Glaz', 'MORENA': 'Morena', 'ATITUDE': 'Atitude',
                            'QUINTAL': 'Quintal Digital', 'CASÉ': 'Casé', 'CINÉTICA': 'Cinética',
                            'FORMATA': 'Formata', 'PARIS': 'Paris'})


def _inv_curto(n):
    u = str(n).upper()
    return next((v for k, v in INV_CURTO if k in u), str(n).split()[0].title())


MEC_PART = ('a1', 'a3', 'a3a', 'a39', 'funcines')  # investimento com participação nos direitos (1º-A, patrocínio, fora)
INV_EXTRA = [('INTERNATIONAL DISTRIBUTION', 'International Distribution'), ('INVESTMAGE', 'Funcines'),
             ('FUNCINE', 'Funcines')]


def figura_top20(root, n=20):
    """Os 20 filmes de maior renda e quem tinha participação nessa renda (04/12/2026).

    Não é Sankey: cada empresa aparece uma vez, com a renda inteira dos filmes em que tinha
    participação (a mesma renda conta para a produtora e para cada sócio). Sócio = produtora,
    FSA e investidor pelos artigos 1º, 3º, 3º-A, 39 e Funcines; 1º-A (patrocínio) fica fora.
    """
    import re
    import numpy as np
    L, R = captacao(root)
    t = R.sort_values('receita_ref', ascending=False).head(n).copy().reset_index(drop=True)
    G = pd.read_csv(root / 'outputs/bases/grupo_economico_map.csv', sep=';', dtype=str, encoding='utf-8-sig')
    cp = t.cnpj_produtora.astype(str).str.replace(r'\D', '', regex=True).str.zfill(14)
    t['g'] = cp.map(dict(zip(G.cnpj_produtora, G.grupo))).fillna(cp)
    rs = dict(zip(G.cnpj_produtora, G.razao_social))
    nomes = L[['cpbn', 'prop']].drop_duplicates('cpbn').set_index('cpbn').prop
    def prod(r):
        u = str(nomes.get(r.cpbn, rs.get(r.g, r.g))).upper()
        return next((v for k, v in PROD_CURTO.items() if k in u), u.title()[:22])
    t['prod'] = [prod(r) for r in t.itertuples()]
    FIXO = {'ATÉ QUE A SORTE NOS SEPARE 3': 'Até que a Sorte nos Separe 3', 'VAI QUE COLA - O FILME': 'Vai que Cola',
            'TURMA DA MÔNICA - LAÇOS': 'Turma da Mônica, Laços', 'OS CARAS DE PAU': 'Os Caras de Pau',
            'D.P.A. - DETETIVES DO PRÉDIO AZUL': 'Detetives do Prédio Azul', 'NOSSO LAR 2 - OS MENSAGEIROS': 'Nosso Lar 2',
            'CARROSSEL - O FILME': 'Carrossel', 'MINHA MÃE É UMA PEÇA 3': 'Minha Mãe é uma Peça 3',
            'MINHA MÃE É UMA PEÇA 2': 'Minha Mãe é uma Peça 2', 'MINHA VIDA EM MARTE': 'Minha Vida em Marte',
            'LOUCAS PRA CASAR': 'Loucas pra Casar', 'DE PERNAS PRO AR 3': 'De Pernas pro Ar 3',
            'MEU PASSADO ME CONDENA 2': 'Meu Passado me Condena 2',
            'CARROSSEL 2 - O SUMIÇO DE MARIA JOAQUINA': 'Carrossel 2', 'MINHA IRMÃ E EU': 'Minha Irmã e Eu',
            'O CANDIDATO HONESTO': 'O Candidato Honesto', 'É FADA!': 'É Fada!', 'OS PARÇAS': 'Os Parças',
            'S.O.S. MULHERES AO MAR 2': 'S.O.S. Mulheres ao Mar 2',
            'DETETIVES DO PRÉDIO AZUL 2 - O MISTÉRIO ITALIANO': 'Detetives do Prédio Azul 2'}
    t['tit'] = [FIXO.get(x, str(x).title()) for x in t.titulo]

    def inv(nm):
        u = str(nm).upper()
        return next((v for k, v in INV_EXTRA if k in u), None) or _inv_curto(nm)
    X = L[L.cpbn.isin(t.cpbn) & L.mec.isin(MEC_PART)].copy()
    X['e'] = X.inv.map(inv)
    # participações: (filme, empresa, tipo)
    part = [(r.cpbn, r.prod, 'produtora') for r in t.itertuples()]
    part += [(r.cpbn, 'FSA', 'fsa') for r in t.itertuples() if r.inv_fsa > 0]
    part += [(c, e, 'investidor') for c, e in X[['cpbn', 'e']].drop_duplicates().itertuples(index=False)]
    P = pd.DataFrame(part, columns=['cpbn', 'e', 'tipo']).drop_duplicates(['cpbn', 'e'])
    renda = dict(zip(t.cpbn, t.receita_ref / 1e6))
    cine = dict(zip(t.cpbn, 0.5 * t.bilheteria_obs / 1e6))      # metade da bilheteria: salas
    resto = {c: renda[c] - cine[c] for c in renda}               # o que fica com produtora, distribuidora e sócios
    P['v'] = P.cpbn.map(resto)
    # salas: metade da bilheteria repartida pelo público de cada grupo exibidor (ANCINE)
    import re as _re
    nc = lambda z: _re.sub(r'[^0-9A-Z]', '', str(z).upper())
    D = pd.read_parquet(root / 'data/ridab_cleaned/bilheteria_diaria_exibidora_filme_ano.parquet')
    D['cpbn'] = D.cpb_roe.map(nc)
    D = D[D.cpbn.isin(t.cpbn)].copy()
    S = pd.read_parquet(root / 'data/ridab_cleaned/salas_exibicao_complexos.parquet')
    S['c'] = S.cnpj_exibidor.astype(str).str.replace(r'\D', '', regex=True)
    gm = S.drop_duplicates('c').set_index('c').nome_grupo_exibidor
    D['grp'] = D.cnpj_exibidor.astype(str).str.replace(r'\D', '', regex=True).str.zfill(14).map(gm).fillna('sem grupo')
    D['grp'] = D.grp.replace({'NÃO PERTENCE A NENHUM GRUPO EXIBIDOR': 'sem grupo'})
    sh = D.groupby(['cpbn', 'grp']).publico_total.sum()
    sh = sh / sh.groupby(level=0).transform('sum')
    Sv = (sh * pd.Series(cine).reindex(sh.index.get_level_values(0)).values).rename('v').reset_index()
    top5 = list(Sv.groupby('grp').v.sum().drop('sem grupo', errors='ignore').sort_values(ascending=False).index[:5])
    NOME_GRP = {'CINEMARK': 'Cinemark', 'CINÉPOLIS': 'Cinépolis', 'KINOPLEX': 'Kinoplex', 'ARAÚJO': 'Araújo',
                'CINESYSTEM': 'Cinesystem', 'UCI': 'UCI', 'MOVIECOM': 'Moviecom', 'UCI RIBEIRO': 'UCI Ribeiro'}
    Sv['e'] = [('Salas ' + NOME_GRP.get(g, g.title())) if g in top5 else 'Salas, outras redes' for g in Sv.grp]
    Sv = Sv.groupby(['cpbn', 'e']).v.sum().reset_index()
    sem = [c for c in t.cpbn if c not in set(Sv.cpbn)]
    # os filmes sem público por exibidora ficam sem a faixa das salas (pedido do Cainan, 05/12/2026)
    Sv['tipo'] = 'salas'
    # produtoras pequenas juntas (cada filme tem uma só produtora, então a soma não duplica)
    _tp = P[P.tipo == 'produtora'].groupby('e').v.sum()
    _peq = list(_tp[_tp < 30].index)
    if len(_peq) > 1:
        P.loc[P.e.isin(_peq), 'e'] = f'Outras {len(_peq)} produtoras'
    # investidores pequenos juntos; vários podem estar no mesmo filme, então conta o filme uma vez
    _ti = P[P.tipo == 'investidor'].groupby('e').v.sum()
    _pi = list(_ti[_ti < 30].index)
    if len(_pi) > 1:
        P.loc[P.e.isin(_pi), 'e'] = f'Outros {len(_pi)} investidores'
        P = P.drop_duplicates(['cpbn', 'e'])
    tot_all = pd.concat([P.groupby('e').v.sum(), Sv.groupby('e').v.sum()]).sort_values(ascending=False)
    _agr = [e for e in tot_all.index if e.startswith(('Outras ', 'Outros ', 'Salas, '))]
    tot = tot_all.reindex([e for e in tot_all.index if e not in _agr] + _agr)
    sal_tot, resto_tot = sum(cine.values()), sum(resto.values())   # salas inclui os 5 sem dado por rede
    PS = pd.concat([P[['cpbn', 'e', 'tipo', 'v']], Sv[['cpbn', 'e', 'tipo', 'v']]])
    tipo = PS.drop_duplicates('e').set_index('e').tipo
    val = {(c, e): v for c, e, v in PS[['cpbn', 'e', 'v']].itertuples(index=False)}
    ordem_f = list(t.cpbn)
    COR = {'produtora': '#8a93a6', 'fsa': AZUL, 'investidor': ROXO, 'salas': '#a855f7'}

    gap = 6.0
    # coluna direita: empresas empilhadas, segmentos na ordem dos filmes
    yR, segs, acc = {}, {}, 0.0
    for e in tot.index:
        yR[e] = (acc, acc + tot[e])
        a = acc
        for c in ordem_f:
            if (c, e) in val:
                segs[(c, e)] = (a, a + val[(c, e)]); a += val[(c, e)]
        acc += tot[e] + gap
    HR = acc - gap
    gapL = max(gap, (0.72 * HR - sum(renda.values())) / (len(t) - 1))   # filmes espaçados para os rótulos
    HL = sum(renda.values()) + gapL * (len(t) - 1)
    off = (HR - HL) / 2
    yL, acc = {}, off
    for c in ordem_f:
        yL[c] = (acc, acc + renda[c]); acc += renda[c] + gapL

    x0, x1 = 0.035, 0.965
    s = np.linspace(0, 1, 40)
    bx = x0 + (x1 - x0) * (3 * s ** 2 - 2 * s ** 3)   # curva suave
    bez = 3 * s ** 2 - 2 * s ** 3
    data = []
    for c in ordem_f:
        f0, f1 = yL[c]
        cs = f0 + resto[c]
        for e in tot.index:
            if (c, e) not in segs:
                continue
            b0, b1 = segs[(c, e)]
            if tipo[e] == 'salas':
                a0 = cs; a1 = cs + (b1 - b0); cs = a1
            else:
                a0, a1 = f0, f0 + resto[c]
            top = a0 + (b0 - a0) * bez
            bot = a1 + (b1 - a1) * bez
            data.append({'type': 'scatter', 'x': list(bx) + list(bx[::-1]), 'y': list(top) + list(bot[::-1]),
                         'fill': 'toself', 'mode': 'lines', 'line': {'width': 0},
                         'fillcolor': _rgba(COR[tipo[e]], .32), 'hoverinfo': 'skip', 'showlegend': False})
    shapes, ann = [], []
    for r in t.itertuples():
        a0, a1 = yL[r.cpbn]
        shapes.append({'type': 'rect', 'x0': 0, 'x1': x0, 'y0': a0, 'y1': a1, 'line': {'width': 0},
                       'fillcolor': AZUL if r.inv_fsa > 0 else OURO})
        ann.append({'x': x0 + 0.005, 'y': (a0 + a1) / 2, 'xanchor': 'left', 'showarrow': False,
                    'text': f'<b>{r.tit}</b> · {_rs(renda[r.cpbn])}', 'font': {'size': 10}})
    for e in tot.index:
        a0, a1 = yR[e]
        shapes.append({'type': 'rect', 'x0': x1, 'x1': 1, 'y0': a0, 'y1': a1, 'line': {'width': 0},
                       'fillcolor': COR[tipo[e]]})
        ann.append({'x': x1 - 0.005, 'y': (a0 + a1) / 2, 'xanchor': 'right', 'showarrow': False,
                    'text': f'<b>{e}</b> · {_rs(tot[e])}', 'font': {'size': 10}})
    # pontos invisíveis para o hover
    hx, hy, ht = [], [], []
    for e in tot.index:
        fs = [t.loc[t.cpbn == c, 'tit'].iloc[0] for c in ordem_f if (c, e) in segs]
        hx.append(0.98); hy.append(sum(yR[e]) / 2)
        ht.append(f'<b>{e}</b><br>{_rs(tot[e])}' + (' da metade da bilheteria' if tipo[e] == 'salas' else
                  ' de renda dos filmes em que tinha participação') + '<br>' + '<br>'.join(fs))
    data.append({'type': 'scatter', 'x': hx, 'y': hy, 'mode': 'markers', 'marker': {'size': 14, 'opacity': 0},
                 'text': ht, 'hovertemplate': '%{text}<extra></extra>', 'showlegend': False})
    for nome, cc in (('produtora', COR['produtora']), ('FSA', AZUL), ('investidor pelos artigos 1º, 3º, 3º-A, 39 ou Funcines', ROXO),
                     ('salas de cinema', COR['salas'])):
        data.append({'type': 'scatter', 'x': [None], 'y': [None], 'mode': 'markers', 'name': nome,
                     'marker': {'size': 10, 'symbol': 'square', 'color': cc}})
    alto = 1150
    spec = {'data': data, 'layout': {
        'height': alto, 'meta': {'alto': alto}, 'margin': {'l': 6, 'r': 6, 't': 40, 'b': 6},
        'xaxis': {'visible': False, 'range': [0, 1], 'fixedrange': True},
        'yaxis': {'visible': False, 'range': [HR + 4, -4], 'fixedrange': True},
        'shapes': shapes, 'annotations': ann, 'hovermode': 'closest',
        'legend': {'orientation': 'h', 'x': 0, 'y': 1.0, 'yanchor': 'bottom', 'font': {'size': 10.5}}}}
    info = dict(renda=t.receita_ref.sum() / 1e6, tot=tot.round(1).to_dict(), tipos=tipo.to_dict(),
                X={f'{a}|{b}': v for (a, b), v in (X.groupby(['e', 'mec']).r.sum() / 1e6).round(2).items()}, HR=HR, alto=alto)
    return {
        'titulo': f'Os {n} filmes de maior renda do período, as salas e os sócios que participaram dessa renda',
        'legenda': ('Renda doméstica em R$ milhões de dez/2024. À esquerda, cada filme, em dourado os de renúncia '
                    'pura e em azul os que também tiveram FSA. Metade da bilheteria fica com as salas de '
                    'cinema, pela regra usual, repartida entre os grupos exibidores pelo público de cada um. Cinco '
                    'filmes, Loucas pra Casar, Vai que Cola, Meu Passado me Condena 2, Os Caras de Pau e S.O.S. '
                    'Mulheres ao Mar 2, não estão na tabela de público por exibidora da ANCINE, e a metade das salas '
                    'deles, R$ 132 milhões, fica fora do gráfico. O resto da renda, a outra metade da bilheteria '
                    'mais o pouco que veio de outras janelas, fica com produtora, distribuidora e investidores. Nos '
                    f'{n} filmes a divisão ficou quase meio a meio, cerca de {_rs(sal_tot)} para as salas e '
                    f'{_rs(resto_tot)} para o restante. Cada sócio aparece uma vez, com esse resto somado '
                    'dos filmes em que tinha participação nos direitos, como produtora, como FSA ou como investidor '
                    'pelos artigos 1º, 3º e 3º-A da Lei do Audiovisual, pelo 39 da MP 2.228-1 ou por Funcines. Patrocínio '
                    'pelo artigo 1º-A fica de fora. O mesmo resto conta inteiro para todos os sócios do filme, '
                    'porque a divisão entre eles não é pública, e por isso a soma da coluna da direita passa da renda '
                    'total. Investidores com menos de R$ 30 milhões e produtoras com menos '
                    'de R$ 30 milhões aparecem juntos, contando cada filme uma vez. Não é lucro nem o que cada empresa recebeu, é a renda da qual '
                    'ela participou. Esse resto ainda é bruto, antes dos impostos sobre o ingresso, da comissão da '
                    'distribuidora e dos gastos de lançamento, então o que chega de fato a produtoras e investidores é '
                    'menor. Os investidores vêm da planilha da ANCINE de captação por investidor, que vai até '
                    '2019, então captação posterior não aparece.'),
        'fonte': 'RIDAB, base_obras, bilheteria por exibidora e cadastro de salas, e ANCINE, valores captados por projeto incentivado e por investidor (2007–2019)',
        'spec': spec, 'estudo': '03', '_info': info,
    }


if __name__ == '__main__':
    from pathlib import Path
    import json
    f = figura(Path(__file__).resolve().parents[1])
    print(json.dumps({k: f[k] for k in ('titulo', 'legenda')}, ensure_ascii=False, indent=1))
    print(f['spec']['data'][0]['node']['label'])
    import plotly.io as pio, plotly.graph_objects as go, os
    out = os.path.join(os.environ.get('TEMP', '.'), 'p_fluxo.png')
    pio.write_image(go.Figure(f['spec']), out, width=760, height=420, scale=2)
    print(out)
    g = figura_renda(Path(__file__).resolve().parents[1])
    print(g['legenda'], g['spec']['data'][0]['node']['label'])
    h = figura_captacao(Path(__file__).resolve().parents[1])
    print(json.dumps(h['_info'], ensure_ascii=False, indent=0, default=float))
    pio.write_image(go.Figure(h['spec']), out.replace('.png', '_capt.png'), width=820, height=520, scale=2)
    k = figura_top20(Path(__file__).resolve().parents[1])
    print(json.dumps(k['_info'], ensure_ascii=False, default=float))
    pio.write_image(go.Figure(k['spec']), out.replace('.png', '_top20.png'), width=820, height=k['_info']['alto'], scale=2)
    pio.write_image(go.Figure(g['spec']), out.replace('.png', '_renda.png'), width=760, height=380, scale=2)
