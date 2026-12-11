"""Perfis das empresas proponentes nas duas linhas de bilheteria (estudo 02, primeiro teste).

Pedido do Cainan (comentário no artifact 02, 01/12/2026): no lugar das barras com e sem os grandes
sucessos (p_roi_picos), algo que mostre os diferentes perfis de distribuidoras e produtoras.
Uma bolha por empresa proponente: eixo x = ROI Doméstico da carteira dela na linha (renda ÷ dinheiro
público), eixo y = ROI Internacional (média do índice 0–100), tamanho = dinheiro público.
Proponente: na linha via distribuidora, a proponente do contrato (fomento_fsa, PRODECINE 02, casado
pelo título); na via produtora, a produtora da obra (cnpj_produtora).
"""
import json
import re
import unicodedata

import numpy as np
import pandas as pd
import plotly.graph_objects as go

AZUL, AZUL2 = '#38bdf8', '#2f86c4'
PISO = 0.005
NOMES = {'Sm': 'SM Distribuidora', 'Freespirit': 'FreeSpirit', 'Wmix': 'WMIX', 'H2O': 'H2O',
         'Distribuidora De S/A Riofilme': 'RioFilme', 'De S/A Riofilme': 'RioFilme', 'Antonio Fernandes': 'Antonio Fernandes'}  # eixo log: carteira sem renda medida fica encostada no piso


def _n(s):
    s = unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().upper()
    return re.sub(r'[^A-Z0-9]', '', s)


def _curto(s):
    s = re.sub(r'\s*(-\s*)?(LTDA|EIRELI|S/A|S\.A\.|ME|EPP)\b.*$', '', str(s).strip(), flags=re.I)
    s = re.sub(r'\b(DISTRIBUIDORA DE FILMES|DISTRIBUIDORA|PRODUÇÕES ARTÍSTICAS E CINEMATOGRÁFICAS|'
               r'PRODUÇÕES CINEMATOGRÁFICAS|PRODUCOES CINEMATOGRAFICAS|PRODUÇÕES|FILMES|AUDIOVISUAL SERVIÇOS)\b',
               '', s, flags=re.I)
    return re.sub(r'\s+', ' ', s).strip(' .,-').title() or str(s).title()


def dados(root):
    b = pd.read_parquet(root / 'outputs/bases/base_obras.parquet')
    r = b[b.universo_retorno & (b.inv_fsa > 0)].copy()
    r['intl'] = r.roi_internacional_0_100.fillna(0)
    r['k'] = r.titulo.map(_n)
    f = pd.read_parquet(root / 'data/ridab_cleaned/fomento_fsa.parquet')
    f = f[f.chamada_publica.astype(str).str.startswith('PRODECINE 02')].copy()
    f['k'] = f.titulo_projeto.map(_n)
    f = f.drop_duplicates('k')[['k', 'razao_social_proponente', 'cnpj_proponente']]
    d = r[r.cat_nova == 'Bilheteria · Distribuidora'].merge(f, on='k', how='left')
    d['emp'] = d.razao_social_proponente.fillna('proponente não identificada')
    d['linha'] = 'Distribuidora'
    g = pd.read_csv(root / 'outputs/bases/grupo_economico_map.csv', sep=';', dtype=str)
    nome = dict(zip(g.cnpj_produtora.str.replace(r'\D', '', regex=True), g.razao_social))
    p = r[r.cat_nova == 'Bilheteria · Produtora'].copy()
    p['emp'] = p.cnpj_produtora.astype(str).str.replace(r'\D', '', regex=True).map(nome).fillna(p.cnpj_produtora)
    p['linha'] = 'Produtora'
    x = pd.concat([d, p])
    e = (x.groupby(['linha', 'emp'])
          .apply(lambda g: pd.Series(dict(n=len(g), inv=g.inv_total.sum(), rec=g.receita_ref.sum(),
                                          intl=g.intl.mean(), top=g.sort_values('receita_ref').titulo.iloc[-1])))
          .reset_index())
    e['dom'] = e.rec / e.inv
    return e, d.razao_social_proponente.notna().sum(), len(d)


def obras(root):
    """Um registro por filme das duas linhas de bilheteria, com a proponente."""
    b = pd.read_parquet(root / 'outputs/bases/base_obras.parquet')
    r = b[b.universo_retorno & (b.inv_fsa > 0)].copy()
    r['intl'] = r.roi_internacional_0_100.fillna(0)
    r['k'] = r.titulo.map(_n)
    f = pd.read_parquet(root / 'data/ridab_cleaned/fomento_fsa.parquet')
    f = f[f.chamada_publica.astype(str).str.startswith('PRODECINE 02')].copy()
    f['k'] = f.titulo_projeto.map(_n)
    prop = dict(zip(f.drop_duplicates('k').k, f.drop_duplicates('k').razao_social_proponente))
    g = pd.read_csv(root / 'outputs/bases/grupo_economico_map.csv', sep=';', dtype=str)
    nome = dict(zip(g.cnpj_produtora.str.replace(r'\D', '', regex=True), g.razao_social))
    r = r[r.cat_nova.isin(['Bilheteria · Distribuidora', 'Bilheteria · Produtora'])].copy()
    prod = r.cnpj_produtora.astype(str).str.replace(r'\D', '', regex=True).map(nome)
    r['emp'] = np.where(r.cat_nova == 'Bilheteria · Distribuidora', r.k.map(prop), prod)
    r['emp'] = r.emp.fillna('proponente não identificada')
    r['dom'] = r.receita_ref / r.inv_total
    return r


PISO_X, PISO_Y = 0.001, 0.1  # eixos log: sem renda medida / sem circulação ficam no piso


def _y(a):
    """Filme sem circulação internacional vai para uma faixa no piso, espalhado na vertical para não se sobrepor."""
    j = np.random.default_rng(7).uniform(-0.17, 0.17, len(a))
    return np.where(a.intl > 0, a.intl, PISO_Y * 10 ** j)


_MIN = {'da', 'de', 'do', 'das', 'dos', 'e', 'a', 'o', 'as', 'os', 'pra', 'por', 'um', 'uma', 'em', 'no', 'na', 'que', 'com'}


def titulo_bonito(s):
    """Caixa de título em português: palavras curtas em minúscula, menos a primeira."""
    p = str(s).strip().lower().split()
    return ' '.join(w if (i and w in _MIN) else w[:1].upper() + w[1:] for i, w in enumerate(p))


def rotula(f, r, largura=594, altura=400, dom_min=1.0, intl_min=15.0):
    """Rótulo nos filmes de ROI Doméstico > dom_min ou ROI Internacional > intl_min (pedido do Cainan, 01/12/2026).
    r precisa da coluna ypl (o y desenhado, com o jitter da faixa sem circulação). Fixa os eixos para que a conta em
    pixels bata com o desenho (largura e altura = área de plotagem no desktop) e posiciona de forma gulosa: tenta
    direções e distâncias com seta curta e só aceita a que não encosta em outro rótulo nem em ponto rotulado.
    Se não couber, o filme fica só no hover."""
    xs = np.log10(np.maximum(r.dom.fillna(0), PISO_X)); ys = np.log10(r.ypl)
    x0, x1 = np.log10(PISO_X) - .2, xs.max() + .25
    y0, y1 = np.log10(PISO_Y) - .45, ys.max() + .2
    f.update_xaxes(range=[x0, x1]); f.update_yaxes(range=[y0, y1])
    a = r[(r.dom.fillna(0) > dom_min) | (r.intl > intl_min)].copy()
    a['lx'] = np.log10(np.maximum(a.dom.fillna(0), PISO_X)); a['ly'] = np.log10(a.ypl)
    a['px'] = (a.lx - x0) / (x1 - x0) * largura; a['py'] = (y1 - a.ly) / (y1 - y0) * altura
    a = a.sort_values('inv_total', ascending=False)
    caixas = [(p - 6, q - 6, p + 6, q + 6) for p, q in zip(a.px, a.py)]
    ang = np.deg2rad([90, 60, 120, 30, 150, 0, 180, 270, 240, 300, 210, 330, 45, 135, 225, 315])
    for _, x in a.iterrows():
        txt = titulo_bonito(x.titulo); w = len(txt) * 5.0 + 6; h = 13
        for dist in (18, 28, 40, 54, 70, 90, 115):
            ok = False
            for an in ang:
                dx, dy = np.cos(an) * dist, -np.sin(an) * dist * .8
                cx = x.px + dx + np.sign(round(dx, 3)) * w / 2 * (abs(dx) > 1)
                cy = x.py + dy
                b = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
                if b[0] < 0 or b[2] > largura or b[1] < 0 or b[3] > altura:
                    continue
                if any(not (b[2] < c[0] or b[0] > c[2] or b[3] < c[1] or b[1] > c[3]) for c in caixas):
                    continue
                caixas.append(b); ok = True
                f.add_annotation(x=x.lx, y=x.ly, text=txt, ax=cx - x.px, ay=cy - x.py,
                                 showarrow=True, arrowhead=0, arrowwidth=0.6, arrowcolor='#94a3b8', standoff=3,
                                 font=dict(size=9, color='#334155'), bgcolor='rgba(255,255,255,0.75)', borderpad=1)
                break
            if ok:
                break


def figura(root):
    r = obras(root)
    f = go.Figure()
    for cat, nome, cor, simb in (('Bilheteria · Produtora', 'Produtora propõe', '#2563eb', 'circle'),
                                 ('Bilheteria · Distribuidora', 'Distribuidora propõe', '#f97316', 'circle')):
        a = r[r.cat_nova == cat]
        r.loc[a.index, 'ypl'] = _y(a)
        f.add_scatter(
            x=np.maximum(a.dom.fillna(0), PISO_X), y=r.loc[a.index, 'ypl'], mode='markers',
            name=f'{nome} ({len(a)} filmes)',
            marker=dict(size=np.sqrt(a.inv_total / 1e6) * 3 + 3, color=cor, symbol=simb, opacity=0.7,
                        line=dict(color='#ffffff', width=0.6)),
            customdata=np.stack([a.titulo, a.emp, a.inv_total / 1e6, a.dom.fillna(0), a.intl], -1),
            hovertemplate=('<b>%{customdata[0]}</b><br>%{customdata[1]}<br>R$ %{customdata[2]:.1f} mi de dinheiro público'
                           '<br>ROI Doméstico %{customdata[3]:.2f} · ROI Internacional %{customdata[4]:.1f}<extra></extra>'))
    rotula(f, r, altura=520 - 30 - 48 - 20)
    f.update_xaxes(type='log', title_text='ROI Doméstico do filme (escala log)',
                   tickvals=[0.001, 0.01, 0.1, 1, 10], ticktext=['sem renda', '0,01', '0,1', '1', '10'])
    f.update_yaxes(type='log', title_text='ROI Internacional do filme (0–100, escala log)',
                   tickvals=[0.1, 1, 10, 100], ticktext=['sem circulação', '1', '10', '100'])
    f.update_layout(height=520, separators=',.', hovermode='closest',
                    legend=dict(orientation='h', y=1.08, x=0, yanchor='top'), margin=dict(l=70, r=16, t=30, b=48))
    n0 = int((r.intl == 0).sum())
    return dict(
        secao='c2', par=24, titulo='Distribuidora e produtora, filme a filme, nas duas linhas de bilheteria',
        legenda=('Cada ponto é um filme, com o tamanho do dinheiro público que recebeu. Laranja é filme proposto por '
                 'distribuidora, azul por produtora. À direita, mais renda no Brasil por real, no alto, mais circulação '
                 f'internacional. Os dois eixos estão em escala log. A faixa de baixo junta os {n0} filmes sem nenhuma circulação internacional, '
                 'e a coluna da esquerda os que não têm renda medida. Os filmes de distribuidora se concentram à direita, '
                 'e os dois perfis aparecem como duas nuvens, uma à direita e embaixo, a dos sucessos domésticos, e outra no '
                 'alto, a dos filmes que circulam. Passe o mouse para ver o filme e a proponente.'),
        fonte='RIDAB · base_obras (renda medida, investimento, ROI Internacional) · fomento_fsa (proponente do PRODECINE 02)',
        spec=json.loads(f.to_json()))
