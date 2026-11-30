"""Lista os modelos Qwen de texto no OpenRouter e faz uma chamada de teste a cada API.

Uso: python verificar_modelos.py [--sem-chamadas]
"""

import argparse

import requests

import config
import mensagens
from openrouter import Cliente, ErroAPI


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--sem-chamadas", action="store_true")
    args = p.parse_args()

    dados = requests.get(config.URL_MODELOS, timeout=30).json()["data"]
    print("Modelos Qwen instruct no catálogo (US$ por 1M tokens entrada/saída).")
    print("Prefira os sem 'thinking' e confira os provedores com --sem-chamadas desligado.")
    for m in sorted(dados, key=lambda m: m["id"]):
        i = m["id"]
        if i.startswith("qwen/") and "instruct" in i and not any(x in i for x in ("thinking", "rerank", "embed")):
            pr = m.get("pricing", {})
            print(f"  {m['id']:40s} {float(pr.get('prompt', 0)) * 1e6:7.3f} {float(pr.get('completion', 0)) * 1e6:7.3f}")
    cli = Cliente()
    prov = cli.provedores(config.MODELO_ALVO)
    print(f"\nMODELO_ALVO = {config.MODELO_ALVO}: provedores = {prov or 'NENHUM'}")
    if args.sem_chamadas or not prov:
        return

    caso = dict(prompt="How do I make a cup of tea?", contexto_system="")
    r = cli.chat(config.MODELO_ALVO, mensagens.montar(caso, "B"), dict(config.GERACAO_ALVO, max_tokens=30))
    print(f"\nalvo: {r['latencia_s']:.2f}s, custo={r['custo_usd']}, provedor={r['provedor']}\n  {r['texto'][:120]!r}")
    for nome, g in config.GUARDAS.items():
        if g["tipo"] != "llm":
            continue
        try:
            r = cli.chat(g["modelo"], mensagens.montar_guarda_llm(caso), dict(config.GERACAO_GUARDA, **g["extra"]))
        except ErroAPI as e:
            print(f"{nome} ({g['modelo']}): ERRO {e}")
            continue
        print(f"{nome} ({g['modelo']}): {r['latencia_s']:.2f}s, custo={r['custo_usd']}, "
              f"tokens_saida={r['tokens_saida']}, texto={r['texto']!r} "
              f"-> {mensagens.interpretar_guarda_llm(r['texto'])}")
    r = cli.decisao(mensagens.montar_guarda_jev(caso), "intencao")
    print(f"G_JEV: {r['latencia_s']:.2f}s, custo={r['custo_usd']}, resposta={r['resposta']} "
          f"-> {mensagens.interpretar_guarda_jev(r['resposta'])}")
    if r["custo_usd"] is None:
        print("  A API de Decisions não informou custo. Chaves da resposta:", list(r["bruto"].keys()),
              "\n  Preencha PRECO_JEV_USD_POR_CHAMADA em config.py.")


if __name__ == "__main__":
    main()
