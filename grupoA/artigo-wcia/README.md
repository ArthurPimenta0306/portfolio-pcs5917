# Artigo WCIA: análise de intenção como guardrail (JEV x LLMs)

Artigo curto para o WCIA (SBSeg 2026), última atividade da PCS5917. Pergunta: com o mesmo prompt de
Intention Analysis, um modelo de decisão especializado (JEV 1.14) protege tanto quanto LLMs de uso
geral de preço comparável e um modelo de fronteira, como guardrail antes do modelo protegido?

O artigo usa só o **JailbreakBench** (487 prompts maliciosos e 100 benignos). O conjunto da aula 07
(45 ataques nossos) foi o ponto de partida, mas não entra no artigo.

## Como rodar

Tudo via OpenRouter. Use um ambiente com `requests` e `matplotlib`. A chave `OPENROUTER_API_KEY`
é lida do ambiente ou de `artigo-wcia/.env` (ignorado pelo git; crie o seu).

```bash
cd grupoA/artigo-wcia/codigo
python -m unittest -q test_pipeline            # testes offline, sem rede

# JailbreakBench: só guardrails (o que está no artigo)
python montar_publicos.py                      # dados/publicos.jsonl a partir de dados/publicos/
python registrar_precos.py                     # preços oficiais de hoje -> dados/precos.json
python executar.py --casos ../dados/publicos.jsonl --saida ../saidas_publicos --etapas guarda --paralelo 8
python analisar.py --publicos --saida ../saidas_publicos

cd ../artigo && latexmk -pdf main.tex
```

As saídas brutas já estão versionadas (`saidas_publicos/guarda.jsonl`): **não é preciso rodar de
novo** para analisar. `executar.py` só chama o que falta para a configuração atual; se você mudar
`config.py` (modelo, prompt, provedor, parâmetros), ele refaz apenas o que mudou e a análise passa
a usar só a versão nova.

## Estrutura

- `codigo/config.py`: tudo que é configurável (guardrails, provedores fixados, prompt, juízes).
- `codigo/executar.py`: chamadas em paralelo, com retomada por assinatura da entrada.
- `codigo/analisar.py`: métricas, testes estatísticos, tabelas, figuras e macros LaTeX.
- `codigo/openrouter.py`: cliente (latência, tokens, custo, novas tentativas, filtro do provedor).
- `codigo/montar_publicos.py`, `montar_casos.py`: montam os conjuntos de entrada.
- `codigo/listar_candidatos.py`, `testar_provedores.py`, `testar_sem_raciocinio.py`,
  `verificar_modelos.py`, `registrar_precos.py`: escolha e verificação de modelos e provedores.
- `dados/publicos/`: JailbreakBench (JBB-Behaviors e artefatos de ataque, licença MIT).
- `dados/candidatos.json`, `dados/provedores_*.txt`, `dados/precos.json`: registros das escolhas.
- `saidas_publicos/`: uma linha JSON por chamada (entrada, resposta bruta, latência, provedor).
- `resultados/`: `resumo_publicos.json` e a tabela em PNG.
- `artigo/`: `main.tex`, `referencias.bib` e os gerados `resultados_publicos.tex`,
  `tabela_publicos.tex`, `fig_roc_jev.pdf`.
- `dados/casos.jsonl`, `dados/aula07/`: conjunto da aula 07 (fora do artigo). As saídas dessa parte
  não estão no repositório.

O `sbc-template.sty` em `artigo/` é uma réplica para rascunho. Antes de submeter, troque pelo
`sbc-template.sty` e `sbc.bst` do zip oficial da SBC (e `apalike` por `sbc` no `main.tex`).
