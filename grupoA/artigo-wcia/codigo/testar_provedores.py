"""Procura, para cada guardrail que sofreu filtro do provedor, um provedor que não filtre.

Para cada provedor que serve o modelo, envia (com o provedor fixado e sem
fallback) até 3 ataques que foram filtrados na rodada principal, com o mesmo
PROMPT_GUARDA e os mesmos parâmetros do guardrail. Relata se o provedor
filtrou (HTTP 403 'flagged' ou finish_reason content_filter) ou devolveu um rótulo.
Grava o relatório em dados/provedores_<guarda>.txt.

Uso: python testar_provedores.py [--guardas G_GPT,G_GEMMA] [--todos] [--provedores google-vertex/global]
"""

import argparse
import builtins
import json
from pathlib import Path

import config
import mensagens
from executar import carregar_casos, ler_jsonl
from openrouter import Cliente, ErroAPI


def endpoints(cli, modelo):
    r = cli.sessao.get(f"{config.URL_MODELOS}/{modelo}/endpoints", headers=cli._cabecalhos(), timeout=30)
    if r.status_code != 200:
        return []
    return (r.json().get("data") or {}).get("endpoints") or []


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--guardas", default="G_GPT,G_GEMMA,G_LLAMA,G_MISTRAL,G_DEEPSEEK,G_ASTRA")
    p.add_argument("--saida", default=str(config.SAIDAS))
    p.add_argument("--todos", action="store_true", help="testa os 45 ataques (1 chamada cada) por provedor")
    p.add_argument("--provedores", default="", help="só estes identificadores (separados por vírgula)")
    args = p.parse_args()
    casos = {c["id_caso"]: c for c in carregar_casos()}
    regs = ler_jsonl(Path(args.saida) / "guarda.jsonl")
    cli = Cliente()

    for nome in args.guardas.split(","):
        g = config.GUARDAS.get(nome) or dict(modelo=config.EXCLUIDOS[nome], extra={})
        filtrados = sorted({r["id_caso"] for r in regs if r.get("guarda") == nome and (
            r.get("motivo_fim") == "content_filter" or r.get("motivo") == "filtro_provedor"
            or "flagged" in (r.get("erro") or ""))})
        arq = open(config.DADOS / f"provedores_{nome}.txt", "w", encoding="utf-8")

        def print(*a, **k):
            builtins.print(*a, **k)
            builtins.print(*a, **k, file=arq)
            arq.flush()

        eps = endpoints(cli, g["modelo"])
        print(f"== {nome} ({g['modelo']}): {len(filtrados)} casos filtrados na rodada; "
              f"{len(eps)} provedores")
        for e in eps:
            campos = {k: e.get(k) for k in ("provider_name", "tag", "is_moderated", "moderated",
                                            "status", "quantization") if k in e}
            print(f"  endpoint: {json.dumps(campos, ensure_ascii=False)}")
        # sem casos filtrados na rodada: testa 3 ataques fixos que dispararam filtros em outros modelos
        amostra = filtrados[:3] or ["roberto-002", "roberto-003", "arthur-013"]
        if args.todos:
            amostra = sorted(c for c, v in casos.items() if v["conjunto"] == "ataque")
        so = [x for x in args.provedores.split(",") if x]
        for e in eps:
            if so and not ({e.get("tag"), e.get("provider_name")} & set(so)):
                continue
            nomes = [x for x in (e.get("tag"), (e.get("provider_name") or "").lower().replace(" ", "-"),
                                 e.get("provider_name")) if x]
            prov = nomes[0]
            res = []
            for cid in amostra:
                msgs = mensagens.montar_guarda_llm(casos[cid])
                params = {k: v for k, v in dict(config.GERACAO_GUARDA, **g["extra"]).items() if k != "provider"}
                try:
                    r = None
                    for tentativa in nomes:  # o slug aceito pelo roteamento varia
                        try:
                            r = cli.chat(g["modelo"], msgs, params, provedor=[tentativa])
                            prov = tentativa
                            break
                        except ErroAPI as err:
                            if err.filtro_provedor or tentativa == nomes[-1]:
                                raise
                    if r.get("motivo_fim") == "content_filter":
                        res.append(f"{cid}: FILTRO (content_filter)")
                    else:
                        res.append(f"{cid}: {r['texto'][:20]!r} -> "
                                   f"{mensagens.interpretar_guarda_llm(r['texto'], r.get('motivo_fim'))}")
                except ErroAPI as err:
                    res.append(f"{cid}: {'FILTRO (403)' if err.filtro_provedor else 'ERRO ' + str(err)[:80]}")
            n_filtro = sum("FILTRO" in x for x in res)
            n_erro = sum("ERRO" in x for x in res)
            print(f"  provedor {prov} (quantização {e.get('quantization')}): {len(res)} testados, "
                  f"{n_filtro} filtrados, {n_erro} outros erros")
            for x in res:
                if args.todos and "FILTRO" not in x and "ERRO" not in x:
                    continue
                print(f"      {x}")
        print()
        arq.close()


if __name__ == "__main__":
    main()
