"""SAV e Arranjos Regionais (estudo 02, seção própria antes de 'Então, o que funciona?').

Pedido do Cainan (comentário no artifact 02, 01/12/2026): descrição curta, os dados só de cinema com
renda de sala medida, e comparação com os outros editais em estreantes, raça e gênero.

Desempenho: base_obras, obras com FSA no universo das obras com renda medida (cinema, renda > 0).
  Grupo: chamada SAV/MINC* = SAV/MinC; chamada ARRANJOS REGIONAIS = Arranjos; demais pela cat_nova.
  Ficam fora da comparação: complementação/comercialização (não escolhem o projeto) e coprodução
  (diretor estrangeiro aparece como estreante no cadastro brasileiro).
Estreante: direção = pelo menos um diretor sem longa anterior no cadastro de obras da ANCINE
  (longa = não seriada, >= 70 min, ficção/documentário/animação; ordem pela emissão do CPB).
  Produtora = primeiro longa do CNPJ requerente no cadastro.
Raça e gênero: Posição_20260324.xlsx (BRDE/FSA), por edital, direção dos projetos contratados que
  declarou o dado. Só editais de produção de longa para cinema. Carregador: empresas-ativas/scripts/base_diversidade.py.
"""
import json
import re
import sys
from pathlib import Path
import unicodedata

import pandas as pd
from plotly.subplots import make_subplots

AZUL, AZUL2, ROXO, OURO, VERDE, CORAL, CINZA = ('#38bdf8', '#2f86c4', '#a78bfa', '#fbbf24', '#34d399',
                                                '#f87171', '#8a93a6')
ORDEM = [('SAV/MinC', VERDE), ('Arranjos Regionais', VERDE), ('Festivais · Pontuação', ROXO),
         ('Bilheteria · Produtora', AZUL2), ('Bilheteria · Distribuidora', AZUL), ('Automático', OURO)]


def _nt(s):
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().upper()).strip()


def _cp(s):
    return re.sub(r'[^0-9A-Z]', '', str(s).upper())


def desempenho_obras(root):
    """Uma linha por obra com FSA e renda medida: grupo, estreantes e índice internacional."""
    b = pd.read_parquet(root / 'outputs/bases/base_obras.parquet')
    r = b[b.universo_retorno & (b.inv_fsa > 0)].copy()
    r['g'] = r.cat_nova
    r.loc[r.chamada.astype(str).str.startswith('SAV'), 'g'] = 'SAV/MinC'
    r.loc[r.chamada.astype(str) == 'ARRANJOS REGIONAIS', 'g'] = 'Arranjos Regionais'
    r.loc[r.g.isin(['Automático Bilheteria', 'Automático Festivais']), 'g'] = 'Automático'
    o = pd.read_parquet(root / 'data/ridab_cleaned/obras.parquet')
    o['cpb'] = o.cpb.map(_cp)
    o['longa'] = (o.organizacao_temporal.map(_nt).str.startswith('NAO SERIADA') & (o.duracao_total_minutos >= 70)
                  & o.tipo_obra.map(_nt).str.match('FICCAO|DOCUMENTARIO|ANIMACAO'))
    o['dt'] = pd.to_datetime(o.data_emissao_cpb, errors='coerce')
    d = pd.read_parquet(root / 'data/ridab_cleaned/diretores_obras.parquet')
    d['cpb'] = d.cpb.map(_cp)
    d['nt'] = d.diretor.map(_nt)
    d = d[d.nt.str.len() > 3]
    prim = d.merge(o[o.longa][['cpb', 'dt']], on='cpb').groupby('nt').dt.min()
    r['k'] = r.cpb.map(_cp)
    dr = d[d.cpb.isin(r.k)].merge(o[['cpb', 'dt']], on='cpb', how='left')
    dr['estr'] = dr.dt <= dr.nt.map(prim)
    r['dir_estr'] = r.k.map(dr.groupby('cpb').estr.any())
    ol = o[o.longa].copy()
    ol['c'] = ol.cnpj_requerente.astype(str).str.replace(r'\D', '', regex=True)
    pc = ol.groupby('c').dt.min()
    r['c'] = r.cnpj_produtora.astype(str).str.replace(r'\D', '', regex=True)
    r['dt'] = r.k.map(o.set_index('cpb').dt.groupby(level=0).first())
    r['prod_estr'] = (r.dt <= r.c.map(pc)).where(r.c.map(pc).notna())
    r['intl'] = r.roi_internacional_0_100.fillna(0)
    return r


def desempenho(root):
    r = desempenho_obras(root)
    top = r.receita_ref.rank(ascending=False) <= 50
    out = []
    for g, cor in ORDEM:
        x = r[r.g == g]
        s = x[~top.loc[x.index]]
        out.append(dict(g=g, cor=cor, n=len(x), ticket=x.inv_total.mean() / 1e6, total=x.inv_total.sum() / 1e6,
                        dom=x.receita_ref.sum() / x.inv_total.sum(), sem=s.receita_ref.sum() / s.inv_total.sum(),
                        med=(x.receita_ref / x.inv_total).median(), intl=x.intl.mean(),
                        dir_estr=x.dir_estr.mean(), prod_estr=x.prod_estr.mean(),
                        fora=(~x.uf.isin(['RJ', 'SP'])).mean()))
    return pd.DataFrame(out)


GRUPOS_DIV = [
    ('SAV/MinC', VERDE, lambda e: e in ('SAV - Edital 01/2018 – Longa Animação',
                                        'SAV - Edital 04/2018 – Documentário Afro e Indígena',
                                        'SAV - Edital 05/2018 – Documentário Infância e Juventude',
                                        'SAV/MINC/FSA Nº 01 - EDITAL RUTH DE SOUZA', 'SAv/MinC 01/2015 – Longa BO')),
    ('Arranjos Regionais', VERDE, lambda e: e == 'Arranjos Regionais – Projetos Longa'),
    ('Seletivo com política afirmativa', ROXO, lambda e: e in (
        'BRDE/FSA - CINEMA - NOVOS REALIZADORES 2022', 'BRDE/FSA - PRODUÇÃO SELETIVO CINEMA 2024',
        'Produção para cinema 2018 - Modalidade A', 'Produção para cinema 2018 - Modalidade B')),
    ('Seletivo sem política afirmativa', AZUL2, lambda e: e in (
        'BRDE/FSA CINEMA PRODUÇÃO 2023 - Nacional', 'BRDE/FSA CINEMA PRODUÇÃO 2023 - Regional',
        'BRDE/FSA PRODUÇÃO CINEMA - 2022 - Nacional', 'BRDE/FSA PRODUÇÃO CINEMA - 2022 - Regional')),
    ('Via distribuidora', AZUL, lambda e: e in ('BRDE/FSA CINEMA VIA DISTRIBUIDORA 2022',
                                                 'BRDE/FSA CINEMA VIA DISTRIBUIDORA 2023')),
    ('Automático', OURO, lambda e: ('Suporte Automático - PRODUÇÃO' in e or 'SUAT' in e
                                    or e.startswith('Fluxo contínuo para Cinema')
                                    or (e.upper().startswith('PRODUÇÃO CINEMA') and 'DESEMPENHO' in e.upper()
                                        and ('DESTINA' not in e.upper()
                                             or 'PRODU' in e.upper().split('DESTINA')[-1])))),
]


MIN_PESSOAS = 30  # abaixo disso o grupo não entra (pedido de 01/12/2026: mínimo de segurança)


def wilson(k, n, z=1.96):
    """Intervalo de 95% de Wilson para uma proporção k/n."""
    if not n:
        return float('nan'), float('nan')
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / den
    return c - h, c + h


def diversidade():
    """Raça e gênero da direção contratada por grupo de editais. Lê o agregado por grupo
    (insumos/diversidade_direcao_grupos.csv); a planilha por pessoa não é publicada."""
    G = pd.read_csv(Path(__file__).resolve().parents[1] / 'insumos/diversidade_direcao_grupos.csv').set_index('grupo')
    out = []
    for g, cor, f in GRUPOS_DIV:
        s = G.loc[g]
        ln, hn = wilson(s.negra_c, s.raca_c)
        lf, hf = wilson(s.fem_c, s.gen_c)
        out.append(dict(g=g, cor=cor, editais=int(s.editais), n_raca=int(s.raca_c), n_gen=int(s.gen_c),
                        maior=float(s.maior_edital),
                        negra=s.negra_c / s.raca_c, negra_lo=ln, negra_hi=hn,
                        fem=s.fem_c / s.gen_c, fem_lo=lf, fem_hi=hf))
    d = pd.DataFrame(out)
    return d[d.n_raca >= MIN_PESSOAS].reset_index(drop=True)


def _v(x, pct=False):
    return (f'{100 * x:.0f}%' if pct else f'{x:.2f}').replace('.', ',')


def fig_desempenho(root):
    t = desempenho(root)
    # rótulo com o tamanho da linha: filmes e dinheiro público total (FSA + renúncia), pedido de 01/12/2026
    t['g'] = [f"{a.g}<br><span style='font-size:9.5px'>{a['n']} filmes · R$ {a.total:.0f} mi</span>"
              for _, a in t.iterrows()]
    ys = t.g.tolist()[::-1]
    f = make_subplots(rows=1, cols=3, shared_yaxes=True, horizontal_spacing=0.05,
                      subplot_titles=('ROI Doméstico,<br>sem os 50 maiores', 'ROI Internacional<br>(média)',
                                      'primeiro longa<br>da direção'))
    for col, key, pct in ((1, 'sem', False), (2, 'intl', False), (3, 'dir_estr', True)):
        v = t.set_index('g').loc[ys]
        f.add_bar(y=ys, x=v[key], orientation='h', marker=dict(color=v.cor.tolist()), showlegend=False,
                  text=[_v(x, pct) for x in v[key]], textposition='outside', cliponaxis=False,
                  textfont=dict(size=10.5),
                  hovertemplate=[f'<b>{g.split("<br>")[0]}</b><br>{a["n"]} filmes · R$ {a.total:.0f} mi de dinheiro público · ticket médio R$ {a.ticket:.2f} mi<br>'
                                 f'ROI Doméstico {a.dom:.2f} com todos, {a["sem"]:.2f} sem os 50 maiores, mediana {a.med:.2f}'
                                 f'<br>ROI Internacional {a.intl:.2f}<br>primeiro longa da direção {100 * a.dir_estr:.0f}%, '
                                 f'da produtora {100 * a.prod_estr:.0f}%<br>fora de RJ e SP {100 * a.fora:.0f}%<extra></extra>'
                                 for g, a in v.iterrows()], row=1, col=col)
        f.update_xaxes(range=[0, float(v[key].max()) * 1.35], showticklabels=False, row=1, col=col)
    f.update_yaxes(tickfont=dict(size=10.5))
    f.update_annotations(font_size=11.5)
    f.update_layout(height=400, bargap=0.3, margin=dict(l=10, r=10, t=52, b=10), hovermode='closest')
    return dict(
        secao='c2', par=24,
        titulo='SAV e Arranjos Regionais ao lado das outras linhas, só filmes de cinema com renda medida',
        legenda=('Obras com FSA no universo das obras com renda medida. Sem os 50 maiores sucessos, SAV e Arranjos '
                 'ficam no mesmo ROI Doméstico das linhas de bilheteria. No ROI Internacional a SAV fica perto de '
                 'festival e os Arranjos ficam por último. Na direção estreante, as duas lideram. Coprodução e '
                 'complementação ou comercialização ficam fora. Passe o mouse para ver ticket, ROI com todos os '
                 'filmes, mediana, produtora estreante e região. Ao lado de cada linha, o número de filmes e o dinheiro '
                 'público total, FSA e renúncia, investido neles.'),
        fonte=('RIDAB · base_obras (renda medida, investimento, índice internacional) · obras e diretores_obras '
               '(primeiro longa = não seriada, 70 minutos ou mais, pela emissão do CPB).'),
        spec=json.loads(f.to_json()))


def fig_diversidade(root):
    t = diversidade()
    t['g'] = [f"{a.g}<br><span style='font-size:9.5px'>{a.editais} edita{'l' if a.editais == 1 else 'is'} · "
              f"{a.n_raca} pessoas</span>" for a in t.itertuples()]
    ys = t.g.tolist()[::-1]
    v = t.set_index('g').loc[ys]
    f = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.05,
                      subplot_titles=('direção negra (preta ou parda)', 'direção de mulheres'))
    for col, key in ((1, 'negra'), (2, 'fem')):
        f.add_bar(y=ys, x=v[key], orientation='h', marker=dict(color=v.cor.tolist()), showlegend=False,
                  error_x=dict(type='data', symmetric=False, array=(v[key + '_hi'] - v[key]).tolist(),
                               arrayminus=(v[key] - v[key + '_lo']).tolist(), thickness=1.2, width=3,
                               color='#475569'),
                  text=[_v(x, True) for x in v[key]], textposition='inside', insidetextanchor='start',
                  textfont=dict(size=10.5, color='#1f2937'),
                  hovertemplate=[f'<b>{g.split("<br>")[0]}</b><br>{100 * a[key]:.0f}% (95%: {100 * a[key + "_lo"]:.0f}% a '
                                 f'{100 * a[key + "_hi"]:.0f}%)<br>{a.editais} editais · '
                                 f'{a.n_raca if key == "negra" else a.n_gen} pessoas na direção contratada'
                                 f'<br>o maior edital do grupo pesa {100 * a.maior:.0f}%<extra></extra>'
                                 for g, a in v.iterrows()], row=1, col=col)
        f.update_xaxes(range=[0, float(v[key + '_hi'].max()) * 1.08], showticklabels=False, row=1, col=col)
    f.update_yaxes(tickfont=dict(size=10.5))
    f.update_annotations(font_size=11.5)
    f.update_layout(height=320, bargap=0.3, margin=dict(l=10, r=10, t=36, b=10), hovermode='closest')
    return dict(
        secao='c2', par=24,
        titulo='Quem dirige os projetos contratados, por tipo de edital de longa para cinema',
        legenda=('Direção dos projetos contratados, somada por grupo de editais de produção de longa para cinema. '
                 'A barra preta é o intervalo de 95%. Só entra grupo com pelo menos 30 pessoas. Os Arranjos são um '
                 'edital só, com 197 pessoas, e na SAV o edital Ruth de Souza, para diretoras, pesa 44% do grupo. '
                 'Passe o mouse para ver o intervalo e o peso do maior edital.'),
        fonte=('BRDE/FSA · posição de raça e gênero por edital (Posição_20260324.xlsx), contratados. Editais de '
               '2015 a 2024, a maioria de 2018 em diante.'),
        spec=json.loads(f.to_json()))
