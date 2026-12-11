"""Gera os dados de cada gráfico dos estudos a partir das bases (rode antes `rodar.py`).

Para cada gráfico listado em referencia/graficos_por_estudo.csv grava, em dados/graficos/<estudo>/:
  <chave>.json  a especificação Plotly completa (dados + eixos), como os scripts produzem
  <chave>.csv   os dados em formato longo: uma linha por ponto, com a série, x, y e o resto do que o ponto carrega

Os gráficos marcados como `congelado` no CSV não saem de script: os números foram montados
à mão a partir de fontes fora do RIDAB (ver INSUMOS.md) e vêm de insumos/graficos_congelados.json.
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'scripts'))
OUT = ROOT / 'dados' / 'graficos'


def carrega_figs():
    figs = {}
    for n in ('hoverfigs.json', 'hoverfigs2.json', 'painelfigs.json'):
        figs.update(json.loads((ROOT / 'outputs/bases' / n).read_text(encoding='utf-8')))
    from edicao_figs import ajusta
    ajusta(figs, ROOT)
    return figs


def _lista(v):
    if isinstance(v, dict) and 'bdata' in v:   # array binário do plotly
        import base64
        import numpy as np
        return np.frombuffer(base64.b64decode(v['bdata']), dtype=v['dtype']).tolist()
    return v if isinstance(v, list) else None


def longo(spec):
    linhas = []
    for i, tr in enumerate(spec.get('data', [])):
        nome = tr.get('name') or f'série {i + 1}'
        cols = {k: _lista(tr.get(k)) for k in ('x', 'y', 'z', 'text', 'customdata', 'labels', 'values',
                                               'source', 'target', 'value')}
        if tr.get('type') == 'sankey':
            lk = tr.get('link', {})
            cols = {k: _lista(lk.get(k)) for k in ('source', 'target', 'value')}
            cols['rotulo'] = None
            nos = tr.get('node', {}).get('label', [])
            for s, t, v in zip(cols['source'] or [], cols['target'] or [], cols['value'] or []):
                linhas.append({'serie': nome, 'origem': nos[s] if s < len(nos) else s,
                               'destino': nos[t] if t < len(nos) else t, 'valor': v})
            continue
        cols = {k: v for k, v in cols.items() if v is not None}
        n = max((len(v) for v in cols.values()), default=0)
        for j in range(n):
            linha = {'serie': nome}
            for k, v in cols.items():
                x = v[j] if j < len(v) else None
                linha[k] = json.dumps(x, ensure_ascii=False) if isinstance(x, (list, dict)) else x
            linhas.append(linha)
    return linhas


def main():
    lista = list(csv.DictReader(open(ROOT / 'referencia/graficos_por_estudo.csv', encoding='utf-8')))
    figs = carrega_figs()
    cong = json.loads((ROOT / 'insumos/graficos_congelados.json').read_text(encoding='utf-8'))
    for g in lista:
        k, est = g['chave'], g['estudo']
        spec = cong[k] if g['origem'] == 'congelado' else figs[k]['spec']
        d = OUT / est
        d.mkdir(parents=True, exist_ok=True)
        (d / f'{k}.json').write_text(json.dumps(spec, ensure_ascii=False), encoding='utf-8')
        linhas = longo(spec)
        campos = list(dict.fromkeys(c for li in linhas for c in li))
        with open(d / f'{k}.csv', 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=campos)
            w.writeheader()
            w.writerows(linhas)
        print(f'{est}  {k:<28} {len(linhas):>6} linhas  ({g["origem"]})')


if __name__ == '__main__':
    main()
