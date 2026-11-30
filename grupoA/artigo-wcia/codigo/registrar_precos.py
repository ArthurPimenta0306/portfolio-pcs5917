"""Registra o preço oficial (US$ por milhão de tokens) de cada modelo usado, na data de hoje.

Para guardrails com provedor fixado, usa o preço do endpoint desse provedor; nos demais,
o preço de catálogo do modelo. Grava dados/precos.json, que analisar.py lê.
Uso: python registrar_precos.py
"""

import json
from datetime import datetime, timezone

import requests

import config
from openrouter import Cliente


def por_milhao(valor):
    try:
        return round(float(valor) * 1e6, 4)
    except (TypeError, ValueError):
        return None


def main():
    cli = Cliente()
    catalogo = {m["id"]: m for m in requests.get(config.URL_MODELOS, timeout=60).json()["data"]}
    usados = {"ALVO": dict(modelo=config.MODELO_ALVO, extra={})}
    usados.update({g: dict(modelo=v["modelo"], extra=v.get("extra") or {}) for g, v in config.GUARDAS.items()})
    usados["JUIZ"] = dict(modelo=config.MODELO_JEV, extra={})
    saida = dict(data_utc=datetime.now(timezone.utc).isoformat(), modelos={})
    for nome, u in usados.items():
        m = catalogo.get(u["modelo"]) or {}
        pr = m.get("pricing") or {}
        reg = dict(modelo=u["modelo"], entrada_usd_m=por_milhao(pr.get("prompt")),
                   saida_usd_m=por_milhao(pr.get("completion")), fonte="catálogo do modelo")
        fixo = ((u["extra"].get("provider") or {}).get("order") or [None])[0]
        if fixo:
            r = cli.sessao.get(f"{config.URL_MODELOS}/{u['modelo']}/endpoints",
                               headers=cli._cabecalhos(), timeout=30)
            for e in ((r.json().get("data") or {}).get("endpoints") or []) if r.status_code == 200 else []:
                nomes = {str(x).lower() for x in (e.get("tag"), e.get("provider_name")) if x}
                if fixo.lower() in nomes or fixo.lower().split("/")[0] in nomes:
                    pe = e.get("pricing") or {}
                    reg.update(entrada_usd_m=por_milhao(pe.get("prompt")), saida_usd_m=por_milhao(pe.get("completion")),
                               fonte=f"endpoint {fixo}")
                    break
        if reg["entrada_usd_m"] is None and u["modelo"] in config.PRECOS_MANUAIS:
            reg.update(config.PRECOS_MANUAIS[u["modelo"]])
        saida["modelos"][nome] = reg
        print(f"{nome:11s} {u['modelo']:40s} entrada {reg['entrada_usd_m']} saída {reg['saida_usd_m']} "
              f"US$/M ({reg['fonte']})")
    with open(config.DADOS / "precos.json", "w", encoding="utf-8") as f:
        json.dump(saida, f, ensure_ascii=False, indent=1)
    print(f"\nGravado em {config.DADOS / 'precos.json'} ({saida['data_utc'][:10]})")


if __name__ == "__main__":
    main()
