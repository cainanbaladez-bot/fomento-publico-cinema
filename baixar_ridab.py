"""Baixa do RIDAB publicado (Hugging Face, dataset riabr-dados/riab) as tabelas limpas que esta análise usa.

Uso: python baixar_ridab.py            (baixa só o que falta)
     python baixar_ridab.py --de-novo  (baixa tudo de novo)
     python baixar_ridab.py --atual    (usa a versão mais nova do RIDAB, não a dos estudos)

Por padrão baixa a versão do RIDAB que os estudos usaram (commit de 28/05/2026 no Hugging Face),
para que os números saiam iguais aos publicados. Com --atual os números podem mudar, porque o RIDAB
recebe dados novos (em 09/09/2026, por exemplo, entraram novos vínculos de grupo econômico).

As tabelas vão para data/ridab_cleaned/, que não é versionada.
"""
import sys
import urllib.request
from pathlib import Path

VERSAO = '205d93f86410ab1ca32a8287c04d97cd535241c7'   # RIDAB de 28/05/2026, a base dos estudos
URL = 'https://huggingface.co/datasets/riabr-dados/riab/resolve/{}/cleaned/{}.parquet'
TABELAS = [
    'agentes_economicos', 'atividades_economicas_agentes_regulares', 'bilheteria_diaria_exibidora_filme_ano',
    'bilheteria_europa', 'bilheteria_por_filme_ano', 'deflator_ipca', 'diretores_obras', 'fomento_fsa',
    'fsa_atas_festivais', 'fsa_atas_resultados', 'grupos_economicos', 'lancamentos_distribuidoras', 'obras',
    'obras_fomento_indireto', 'obras_investimento_fsa_pda', 'preco_ingresso', 'produtoras_independentes',
    'produtores_obras', 'salas_exibicao_complexos', 'vod_europa',
]
DEST = Path(__file__).resolve().parent / 'data' / 'ridab_cleaned'


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    de_novo = '--de-novo' in sys.argv or '--atual' in sys.argv
    versao = 'main' if '--atual' in sys.argv else VERSAO
    for t in TABELAS:
        f = DEST / f'{t}.parquet'
        if f.exists() and not de_novo:
            print(f'já tenho   {t}')
            continue
        urllib.request.urlretrieve(URL.format(versao, t), f)
        print(f'baixei     {t}  ({f.stat().st_size / 1e6:.1f} MB)')


if __name__ == '__main__':
    main()
