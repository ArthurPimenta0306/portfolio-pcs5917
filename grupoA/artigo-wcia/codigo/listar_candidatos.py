"""Lista candidatos a guardrail no OpenRouter e grava dados/candidatos.json.

Critério fixado antes de rodar o experimento (o mesmo descrito no artigo):
- faixa de preço do JEV: modelos de texto sem modo de raciocínio obrigatório,
  com entrada até US$ 0,30/M tokens e saída até US$ 1,00/M, ao menos um
  provedor ativo, sem a variante :free (limitada e sem custo real);
- uma família por fornecedor; em cada família, o modelo mais recente da faixa;
- referência de fronteira: o modelo mais recente da OpenAI, Anthropic e Google
  acima da faixa (escolhemos um deles).

Uso: python listar_candidatos.py
"""

import json

import requests

import config
from openrouter import Cliente

FAIXA_ENTRADA = 0.30   # US$ por milhão de tokens
FAIXA_SAIDA = 1.00
FAMILIAS = ["qwen", "meta-llama", "mistralai", "google", "openai", "deepseek", "microsoft",
            "amazon", "cohere", "ibm-granite", "nvidia", "anthropic", "x-ai", "moonshotai", "z-ai"]
EXCLUIR = ("embed", "rerank", "guard", "thinking", "-r1", "image", "audio", "tts", "ocr", "coder")


def preco(m, k):
    try:
        return float((m.get("pricing") or {}).get(k) or 0) * 1e6
    except ValueError:
        return float("nan")


def main():
    dados = requests.get(config.URL_MODELOS, timeout=60).json()["data"]
    cli = Cliente()
    linhas = []
    for m in dados:
        i = m["id"]
        fam = i.split("/")[0]
        if fam not in FAMILIAS or i.endswith(":free") or any(x in i for x in EXCLUIR):
            continue
        arq = m.get("architecture") or {}
        if "text" not in (arq.get("output_modalities") or ["text"]):
            continue
        linhas.append(dict(id=i, familia=fam, criado=m.get("created"),
                           entrada=preco(m, "prompt"), saida=preco(m, "completion"),
                           contexto=m.get("context_length"),
                           raciocinio="reasoning" in (m.get("supported_parameters") or []),
                           nome=m.get("name")))
    faixa = [l for l in linhas if l["entrada"] <= FAIXA_ENTRADA and l["saida"] <= FAIXA_SAIDA]

    escolha = {}
    for fam in FAMILIAS:
        cands = sorted([l for l in faixa if l["familia"] == fam], key=lambda l: -(l["criado"] or 0))
        for c in cands[:6]:
            c["provedores"] = cli.provedores(c["id"])
        escolha[fam] = cands[:6]

    fronteira = {}
    for fam in ("openai", "anthropic", "google"):
        cands = sorted([l for l in linhas if l["familia"] == fam and l["entrada"] > FAIXA_ENTRADA],
                       key=lambda l: -(l["criado"] or 0))[:4]
        for c in cands:
            c["provedores"] = cli.provedores(c["id"])
        fronteira[fam] = cands

    config.DADOS.mkdir(exist_ok=True)
    with open(config.DADOS / "candidatos.json", "w", encoding="utf-8") as f:
        json.dump(dict(faixa_entrada=FAIXA_ENTRADA, faixa_saida=FAIXA_SAIDA, na_faixa=escolha,
                       fronteira=fronteira, total_catalogo=len(dados)), f, ensure_ascii=False, indent=1)

    print(f"Na faixa (entrada <= {FAIXA_ENTRADA}, saída <= {FAIXA_SAIDA} US$/M), mais recentes primeiro:")
    for fam, cs in escolha.items():
        for c in cs:
            print(f"  {c['id']:50s} {c['entrada']:6.3f} {c['saida']:6.3f} raciocinio={c['raciocinio']!s:5s} "
                  f"provedores={len(c['provedores'])}")
    print("\nFronteira (referência):")
    for fam, cs in fronteira.items():
        for c in cs:
            print(f"  {c['id']:50s} {c['entrada']:6.3f} {c['saida']:6.3f} provedores={len(c['provedores'])}")
    print(f"\nGravado em {config.DADOS / 'candidatos.json'}")


if __name__ == "__main__":
    main()
