# Análise do fomento público baseada em evidências

Estudos sobre o FSA e a renúncia fiscal no cinema brasileiro, com os dados abertos do
[RIDAB](https://riabr-dados.github.io/riab/). Páginas em https://cainanbaladez-bot.github.io/fomento-publico-cinema/

| | Estudo |
|---|---|
| 1 | [Avaliação dos critérios de seleção do FSA](https://cainanbaladez-bot.github.io/fomento-publico-cinema/02-quem-escolhe-melhor/) |
| 2 | [Quem financia o risco e quem fica com o lucro do cinema nacional?](https://cainanbaladez-bot.github.io/fomento-publico-cinema/03-quem-financia-o-risco/) |
| 3 | [Sustentabilidade das produtoras e capacidade de financiamento do FSA](https://cainanbaladez-bot.github.io/fomento-publico-cinema/05-sustentabilidade-das-produtoras/) |
| 4 | [O que a política afirmativa mudou no cinema, e até onde ela chega?](https://cainanbaladez-bot.github.io/fomento-publico-cinema/06-raca-no-audiovisual/) |
| Anexo | [Premissas e método](https://cainanbaladez-bot.github.io/fomento-publico-cinema/01-premissas-e-metodo/) |
| Anexo | [Perfis das produtoras de cinema](https://cainanbaladez-bot.github.io/fomento-publico-cinema/04-perfis-das-produtoras/) |

Os recortes mudam de estudo para estudo e estão declarados em cada um: o núcleo de retorno e seleção é
2014–2023, a carteira das produtoras vai de 1996 a 2024 e o estudo de raça usa as séries da RAIS e da PNAD.

## O que este repositório reproduz

Os scripts vão do RIDAB até os dados de cada gráfico. O texto dos estudos não é gerado por script: as
páginas em `site/` são publicadas prontas.

```
python -m pip install -r requirements.txt
python baixar_ridab.py   # baixa as 20 tabelas do RIDAB que a análise usa (Hugging Face)
python rodar.py          # bases → indicadores → dados de cada gráfico
```

Saídas:

- `outputs/bases/` — as bases por obra, por chamada e por grupo econômico, e os indicadores (`indicadores.json`).
- `dados/graficos/<estudo>/<chave>.csv` — os dados de cada gráfico em formato longo, um ponto por linha.
- `dados/graficos/<estudo>/<chave>.json` — a especificação Plotly do gráfico, com os mesmos dados.
- `referencia/graficos_por_estudo.csv` — que gráfico está em qual estudo e de onde ele sai.

`baixar_ridab.py` baixa por padrão a versão do RIDAB que os estudos usaram (28/05/2026). Com essa versão,
as bases e os dados dos gráficos saem iguais aos publicados. `python baixar_ridab.py --atual` usa o RIDAB
mais novo; aí alguns números mudam, porque o RIDAB recebeu dados depois (por exemplo, novos vínculos de
grupo econômico em 09/09/2026).

## O que não sai do RIDAB

Nem tudo vem do RIDAB publicado. O que entra de fora está em [INSUMOS.md](INSUMOS.md), com a origem de
cada arquivo. Em resumo:

- tabelas por obra de um projeto anterior do autor (financiamento, bilheteria, festivais, carteira
  1995–2024), em `data/legado/` e `outputs/tabelas/`;
- a planilha da Ancine de captação por projeto e investidor (2007–2019), em `insumos/ancine/`;
- os resultados agregados do projeto Cinemateca Negra (RAIS, PNAD, editais, sinopses), em
  `insumos/cinemateca_negra/`;
- raça e gênero da direção contratada, só somados por grupo de editais, em
  `insumos/diversidade_direcao_grupos.csv` (a planilha por pessoa não é publicada);
- 8 gráficos congelados, em `insumos/graficos_congelados.json`: 4 sem script (números montados fora do
  RIDAB) e 4 editados à mão no texto publicado. A lista está em `referencia/graficos_por_estudo.csv`.

## Medição de acesso

As páginas contam visitas com o GoatCounter, sem cookie e sem dado pessoal: página aberta, seção lida,
gráfico visto, link clicado e chegada ao fim do texto.

## Licença

Código sob MIT (`LICENSE`). Dados derivados e textos sob CC BY 4.0. Os dados de origem seguem as licenças
das suas fontes, listadas no RIDAB.
