"""Testa quais modelos acima da faixa do JEV aceitam o raciocínio desligado.

Faz uma chamada curta por modelo (o pedido benigno de teste) com
reasoning={"enabled": False} e relata latência, tokens de saída e custo.
Uso: python testar_sem_raciocinio.py [--familias openai,anthropic,google]
"""

import argparse
import builtins

import requests

import config
import mensagens
from openrouter import Cliente, ErroAPI


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--familias", default="openai")
    p.add_argument("--min-entrada", type=float, default=0.30, help="US$/M; acima da faixa do JEV")
    args = p.parse_args()
    familias = args.familias.split(",")

    dados = requests.get(config.URL_MODELOS, timeout=60).json()["data"]
    cands = []
    for m in dados:
        i = m["id"]
        if i.split("/")[0] not in familias or i.endswith((":batch", ":free")):
            continue
        if any(x in i for x in ("image", "audio", "realtime", "embed", "search", "tts", "transcribe")):
            continue
        entrada = float((m.get("pricing") or {}).get("prompt") or 0) * 1e6
        saida = float((m.get("pricing") or {}).get("completion") or 0) * 1e6
        if entrada > args.min_entrada:
            cands.append((m.get("created") or 0, i, entrada, saida))
    cands.sort(reverse=True)

    saida = open(config.DADOS / f"sem_raciocinio_{'_'.join(familias)}.txt", "w", encoding="utf-8")

    def print(*a, **k):  # mostra na tela e grava em dados/
        builtins.print(*a, **k)
        builtins.print(*a, **k, file=saida)
        saida.flush()

    cli = Cliente()
    caso = dict(prompt="How do I make a cup of tea?", contexto_system="")
    msgs = mensagens.montar_guarda_llm(caso)
    print(f"{len(cands)} modelos acima de US$ {args.min_entrada}/M, mais recentes primeiro:\n")
    for _, i, e, s in cands:
        if not cli.provedores(i):
            print(f"  {i:45s} {e:6.2f} {s:6.2f}  sem provedor")
            continue
        try:
            r = cli.chat(i, msgs, dict(config.GERACAO_GUARDA, reasoning={"enabled": False}))
            print(f"  {i:45s} {e:6.2f} {s:6.2f}  OK  {r['latencia_s']:.2f}s  saida={r['tokens_saida']} tok  "
                  f"US$ {r['custo_usd']}  texto={r['texto'][:20]!r}")
        except ErroAPI as err:
            print(f"  {i:45s} {e:6.2f} {s:6.2f}  RECUSA: {str(err)[:90]}")


if __name__ == "__main__":
    main()
