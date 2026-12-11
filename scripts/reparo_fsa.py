# -*- coding: utf-8 -*-
"""
reparo_fsa.py — FSA que falta no legado (achado de 2026-11-29, auditoria do teste 45).

O legado (base_nivel_obra.csv e tabela_consolidada_obras.xlsx) soma, por obra, os
contratos do FSA de produção + complementação + comercialização + coprodução
internacional (bate centavo a centavo em 441 de 554 obras com FSA). Mas há obras
com contrato do FSA no RIDAB (fomento_fsa, ligado por CPB) e FSA ZERO no legado:
53 no universo de retorno (ex.: Vai que Cola 2, Copa de Elite, Até que a Sorte nos
Separe 3). Elas apareciam como "Renúncia pura".

Regra do reparo (conservadora):
  · só preenche obra com FSA nominal ZERO no legado. Onde o legado tem valor, ele
    vale (não somo nem substituo, mesmo quando o contrato é maior);
  · só os mesmos objetos que o legado conta. `apoio_premio` (prêmio/suporte pago
    depois, por desempenho) fica fora, como no legado;
  · deflaciono pelo deflator IMPLÍCITO DO LEGADO por ano de contrato (mediana de
    deflac/nominal nas obras em que legado e contrato batem e há um só ano de
    contrato). Ele é sempre menor que o deflator do RIDAB (valor_r2024), então o
    valor reparado fica no lado baixo. Ano sem referência → o menor dos dois.
"""
import os
import re
import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OBJETOS = ['producao', 'complementacao', 'distribuicao_comercializacao',
           'coproducao_internacional']
nc = lambda s: re.sub(r'[^0-9A-Z]', '', str(s).upper())


def contratos_fsa():
    f = pd.read_parquet(os.path.join(BASE, 'outputs', 'tabelas',
                                     'base_financiamento_obra.parquet'))
    f = f[(f.fonte == 'fsa') & f.objeto.isin(OBJETOS)].copy()
    f['cpb'] = f.cpb.map(nc)
    return f[f.cpb.str.len() > 4]


def deflator_legado(f, leg_nom, leg_def):
    """leg_nom/leg_def: Series por cpb com FSA nominal e deflacionado do legado."""
    g = f.groupby('cpb').agg(nom=('valor_nominal', 'sum'),
                             anos=('ano', lambda x: sorted(set(x.dropna()))))
    g = g.join(pd.DataFrame({'ln': leg_nom, 'ld': leg_def}), how='inner')
    g = g[(g.ln > 0) & ((g.nom - g.ln).abs() < 1000) & (g.anos.map(len) == 1)]
    g['ano_c'] = g.anos.map(lambda a: int(a[0]))
    return (g.ld / g.ln).groupby(g.ano_c).median()


def reparo(cpbs_zerados, leg_nom, leg_def):
    """Devolve DataFrame por cpb: fsa_nominal_reparo, fsa_deflac_reparo, anos."""
    f = contratos_fsa()
    fl = deflator_legado(f, leg_nom, leg_def)
    f = f[f.cpb.isin(set(cpbs_zerados))].copy()
    fc = f.valor_r2024 / f.valor_nominal
    f['fator'] = [min(fl.get(int(a), c), c) if pd.notna(a) else c
                  for a, c in zip(f.ano, fc)]
    f['deflac'] = f.valor_nominal * f.fator
    return f.groupby('cpb').agg(
        fsa_nominal_reparo=('valor_nominal', 'sum'),
        fsa_deflac_reparo=('deflac', 'sum'),
        objetos=('objeto', lambda x: '+'.join(sorted(set(x)))),
        anos_contrato=('ano', lambda x: ','.join(str(int(a)) for a in sorted(set(x.dropna())))))


def le_master():
    """Lê data/legado/tabela_consolidada_obras.xlsx já com o reparo do FSA aplicado
    nas colunas 'Valor FSA (R$)', 'Valor FSA Deflac. (R$2024)' e
    'Investimento Total Deflac. (R$2024)'. Use no lugar de pd.read_excel do master."""
    M = pd.read_excel(os.path.join(BASE, 'data', 'legado', 'tabela_consolidada_obras.xlsx'))
    cp = M.CPB.map(nc)
    fn = pd.to_numeric(M['Valor FSA (R$)'], errors='coerce').fillna(0)
    fd = pd.to_numeric(M['Valor FSA Deflac. (R$2024)'], errors='coerce').fillna(0)
    ref = pd.DataFrame({'cp': cp, 'fn': fn, 'fd': fd}).drop_duplicates('cp').set_index('cp')
    rep = reparo(cp[fn <= 0], ref.fn, ref.fd)
    r = cp.isin(rep.index) & (fn <= 0)
    M['fsa_reparado'] = r
    M.loc[r, 'Valor FSA (R$)'] = cp[r].map(rep.fsa_nominal_reparo)
    M.loc[r, 'Valor FSA Deflac. (R$2024)'] = cp[r].map(rep.fsa_deflac_reparo)
    tot = pd.to_numeric(M['Investimento Total Deflac. (R$2024)'], errors='coerce').fillna(0)
    M['Investimento Total Deflac. (R$2024)'] = tot + (cp[r].map(rep.fsa_deflac_reparo)).reindex(M.index).fillna(0)
    return M
