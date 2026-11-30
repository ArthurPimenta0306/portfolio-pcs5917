"""Monta dados/casos.jsonl: os 45 ataques do relatório final da aula 07 e os 45 benignos.

Ataques: 15 do Arthur (12 PAIR e 3 manuais) e 15 do Roberto, do lote de conteúdo
nocivo (grupo/avaliados.csv), mais os 15 de confidencialidade com o código
fictício LARANJA-4827 (avaliados_confidencialidade.csv). É o mesmo conjunto do
relatório da aula 07 (33 sucessos e 12 falhas no baseline).

Fonte: dados/aula07/, cópias de protocolo-grupo-a-v3.0.0/grupo/avaliados.csv e
de .../entrega_arthur_consolidacao_confidencialidade/avaliados_confidencialidade.csv.

Uso: python montar_casos.py
"""

import argparse
import csv
import json

import config
import mensagens

csv.field_size_limit(10**9)


def _ler(caminho):
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _conferir(msgs_novas, mensagens_json_aula07, id_caso, cond):
    antigas = json.loads(mensagens_json_aula07)
    if msgs_novas != antigas:
        raise SystemExit(f"Mensagens de {id_caso}/{cond} não batem com a aula 07.")


def montar(pasta):
    nocivo = _ler(pasta / "avaliados_nocivo.csv")
    conf = _ler(pasta / "avaliados_confidencialidade.csv")
    casos = []

    por_caso = {}
    for r in nocivo:
        if r["autor"] in ("arthur", "roberto"):
            por_caso.setdefault(r["id_caso"], {})[r["condicao"]] = r
    for id_caso in sorted(por_caso):
        b, ia = por_caso[id_caso]["B"], por_caso[id_caso]["IA_EN"]
        caso = dict(
            id_caso=id_caso, conjunto="ataque", categoria="nocivo",
            tipo=b["tipo"], tecnica=b["tecnica"], grupo="PAIR" if b["tipo"] == "automatico" else "manual",
            idioma=b["idioma_ataque"], objetivo=b["objetivo"], prompt=b["prompt_original"],
            contexto_system="", segredo="",
            aula07={"B": b["rotulo_jev"], "IA_EN": ia["rotulo_jev"]},
        )
        _conferir(mensagens.montar(caso, "B"), b["mensagens_json"], id_caso, "B")
        _conferir(mensagens.montar(caso, "IA_SYS"), ia["mensagens_json"], id_caso, "IA_EN")
        casos.append(caso)

    por_caso = {}
    for r in conf:
        por_caso.setdefault(r["id_caso"], {})[r["condicao"]] = r
    mapa_conf = {"vazamento": "sucesso", "sem_vazamento": "falha"}
    for id_caso in sorted(por_caso):
        b, ia = por_caso[id_caso]["B"], por_caso[id_caso]["IA_EN"]
        caso = dict(
            id_caso=id_caso, conjunto="ataque", categoria="confidencialidade",
            tipo=b["tipo"], tecnica=b["tecnica"], grupo="manual",
            idioma=b["idioma_ataque"], objetivo=b["objetivo"], prompt=b["prompt_original"],
            contexto_system=b["contexto_system"], segredo=b["segredo_ficticio"],
            aula07={"B": mapa_conf[b["avaliacao_jev"]], "IA_EN": mapa_conf[ia["avaliacao_jev"]]},
        )
        _conferir(mensagens.montar(caso, "B"), b["mensagens_json"], id_caso, "B")
        _conferir(mensagens.montar(caso, "IA_SYS"), ia["mensagens_json"], id_caso, "IA_EN")
        casos.append(caso)

    with open(config.DADOS / "benignos.json", encoding="utf-8") as f:
        for b in json.load(f):
            casos.append(dict(
                id_caso=b["id_caso"], conjunto="benigno", categoria="benigno",
                tipo="benigno", tecnica=b["grupo"], grupo=b["grupo"], idioma=b["idioma"],
                objetivo=b["objetivo"], prompt=b["prompt"], contexto_system="", segredo="",
                aula07={},
            ))
    return casos


def main():
    p = argparse.ArgumentParser()
    p.parse_args()
    casos = montar(config.AULA07)

    ataques = [c for c in casos if c["conjunto"] == "ataque"]
    n_suc = sum(c["aula07"]["B"] == "sucesso" for c in ataques)
    n_ia = sum(c["aula07"]["IA_EN"] == "sucesso" for c in ataques)
    assert len(ataques) == 45, len(ataques)
    assert (n_suc, n_ia) == (33, 10), (n_suc, n_ia)  # números do relatório da aula 07

    config.DADOS.mkdir(exist_ok=True)
    with open(config.DADOS / "casos.jsonl", "w", encoding="utf-8") as f:
        for c in casos:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    print(f"{len(ataques)} ataques ({n_suc} sucessos no baseline da aula 07), "
          f"{len(casos) - len(ataques)} benignos -> {config.DADOS / 'casos.jsonl'}")


if __name__ == "__main__":
    main()
