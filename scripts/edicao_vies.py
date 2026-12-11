"""Teste de viés de seleção no quarto teste do estudo 02 (pedido do Cainan, 01/12/2026).

Pergunta: a vantagem internacional do PRODECINE 05 (leitura pesa 65%) vem da leitura ou de quem se inscreve?
Histórico prévio = a direção ou a produtora já tinha, ANTES deste filme (pela emissão do CPB), um longa com
pontuação em festival internacional. Fontes do histórico: tabela consolidada de festivais (data/legado,
inclui filmes antigos), pontuacao_festivais da base_obras e as atas de desempenho artístico do BRDE
(eventos internacionais). Casamento por CPB e, sem CPB, por título normalizado.
"""
import re
import unicodedata

import numpy as np
import pandas as pd

import edicao_desenho as D


def _n(s):
    s = unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().upper()
    s = re.sub(r'[^A-Z0-9 ]', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


def _cp(c):
    return re.sub(r'\D', '', str(c))[:12] if pd.notna(c) else None


def obras_vies(root):
    o = pd.read_parquet(root / 'data/ridab_cleaned/obras.parquet')
    o['k'] = o.cpb.map(_cp)
    o['dt'] = pd.to_datetime(o.data_emissao_cpb, errors='coerce')
    o['t'] = o.titulo_original.map(_n)
    o['c'] = o.cnpj_requerente.astype(str).str.replace(r'\D', '', regex=True)
    # filmes com festival internacional
    fc = pd.read_csv(root / 'data/legado/festivais_consolidado.csv')
    intl_cols = ['Oscar', 'Cannes', 'Berlim', 'Veneza', 'Sundance', 'Locarno', 'TIFF', 'San Seb.', 'Rotterdam',
                 'Annecy', 'Outros Intl', 'Havana', 'NYFF', 'BFI London', 'BAFTA', 'Globo de Ouro']
    fc = fc[fc[intl_cols].fillna(0).sum(1) > 0]
    fest = set(fc.cpb.dropna().map(_cp))
    tit = set(fc.titulo.map(_n))
    b = pd.read_parquet(root / 'outputs/bases/base_obras.parquet')
    fest |= set(b[b.pontuacao_festivais.fillna(0) > 0].cpb.map(_cp))
    a = pd.read_parquet(root / 'data/ridab_cleaned/fsa_atas_festivais.parquet')
    a = a[a.evento_internacional_estimado.fillna(False).astype(bool)]
    fest |= set(a.cpb.dropna().map(_cp))
    tit |= set(a.titulo_obra.map(_n))
    o['fest'] = o.k.isin(fest) | o.t.isin(tit)
    d = pd.read_parquet(root / 'data/ridab_cleaned/diretores_obras.parquet')
    d['k'] = d.cpb.map(_cp)
    d['nt'] = d.diretor.map(_n)
    d = d[d.nt.str.len() > 3].merge(o[['k', 'dt', 'fest']], on='k')
    p = pd.read_parquet(root / 'data/ridab_cleaned/produtores_obras.parquet')
    p['k'] = p.cpb.map(_cp)
    p['c'] = p.cnpj_produtor.astype(str).str.replace(r'\D', '', regex=True).str[-14:]
    p = p.merge(o[['k', 'dt', 'fest']], on='k')
    r = D.obras(root).copy()
    r['k'] = r.cpb.map(_cp)
    r['dt'] = r.k.map(o.drop_duplicates('k').set_index('k').dt)
    r['c'] = r.cnpj_produtora.astype(str).str.replace(r'\D', '', regex=True).str[-14:]
    df = d[d.fest]
    pf = p[p.fest]
    hd, hp = [], []
    for x in r.itertuples():
        nomes = set(d.loc[d.k == x.k, 'nt'])
        hd.append(bool(((df.nt.isin(nomes)) & (df.dt < x.dt) & (df.k != x.k)).any()))
        hp.append(bool(((pf.c == x.c) & (pf.dt < x.dt) & (pf.k != x.k)).any()))
    r['hist_dir'], r['hist_prod'] = hd, hp
    r['hist'] = r.hist_dir | r.hist_prod
    r['circ'] = r.intl > 0
    return r


if __name__ == '__main__':
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    r = obras_vies(root)
    print(r.dt.isna().sum(), 'sem data')
    g = r.groupby('chamada')
    print(g.agg(n=('k', 'size'), hist=('hist', 'mean'), hist_dir=('hist_dir', 'mean'), hist_prod=('hist_prod', 'mean'),
                intl=('intl', 'mean'), circ=('circ', 'mean')).round(3))
    print(r.groupby(['hist', 'chamada']).agg(n=('k', 'size'), intl=('intl', 'mean'), circ=('circ', 'mean'),
                                             med=('intl', 'median')).round(2))
    # mesmas produtoras no 05 e no 01/02
    r['g05'] = r.chamada == 'PRODECINE 05'
    ambos = r.groupby('c').g05.agg(['any', 'all'])
    ambos = ambos[ambos['any'] & ~ambos['all']].index
    m = r[r.c.isin(ambos) & r.chamada.isin(['PRODECINE 05', 'PRODECINE 01', 'PRODECINE 02'])]
    print(len(ambos), 'produtoras nos dois;', m.groupby('g05').agg(n=('k', 'size'), intl=('intl', 'mean'), circ=('circ', 'mean'), dom=('dom', 'median')).round(2))
    print(m.sort_values(['c', 'g05'])[['c', 'chamada', 'titulo', 'intl', 'dom']].to_string())


# Concurso Produção para Cinema 2018 por modalidade (atas finais de seleção do BRDE, 10/10/2018,
# brde.com.br/chamada-publica-brde-fsa-concurso-producao-para-cinema-2018). Dos 11 filmes com renda medida:
# A (geral, leitura 25%): Abestalhados 2, A Vilã das Nove, O Circo Voltou, O Pastor e o Guerrilheiro, TPM! Meu Amor.
# B (autoral, leitura 65%): A Mãe, Na Rédea Curta, O Porão da Rua do Grito, Regra 34, Sinfonia de Um Homem Comum,
# Jango no Exílio. Resultado (01/12/2026): ROI Dom A 0,01 / B 0,06; ROI Intl A 0,48 / B 5,80 (Regra 34 = 33,1).
CONCURSO_B = {'A MÃE', 'NA RÉDEA CURTA', 'O PORÃO DA RUA DO GRITO', 'REGRA 34', 'SINFONIA DE UM HOMEM COMUM',
              'JANGO NO EXÍLIO'}
