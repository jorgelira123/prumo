"""
Primeira chamada à API de consultas do PNCP (exploração).

Objetivo: buscar as concorrências eletrônicas (modalidade 4) publicadas em AL
num intervalo de datas e imprimir, para cada uma, o que vai no card do Prumo:
cidade, valor estimado, data limite da proposta e o objeto.

Rodar com:   uv run python explore/01_primeira_chamada.py

Documentação (Swagger): https://pncp.gov.br/api/consulta/swagger-ui/index.html
"""

import requests
import time

BASE_URL = "https://pncp.gov.br/api/consulta"
ENDPOINT = "/v1/contratacoes/publicacao"


def buscar_pagina(data_inicial: str, data_final: str, uf: str, pagina: int) -> dict:

    params = {
        "dataInicial": data_inicial,
        "dataFinal": data_final,
        "codigoModalidadeContratacao": 4,
        "uf": uf,
        "pagina": pagina,
        "tamanhoPagina": 50
    }

    resposta = requests.get(BASE_URL+ENDPOINT, params=params, timeout=60)
    
    if resposta.status_code == 204:
        return {"data": [], "totalRegistros": 0, "totalPaginas": 0}

    resposta.raise_for_status()
    dados = resposta.json()
    
    return dados


def main() -> None:
    
    todas_licitacoes = []
    pagina = 1

    while True:
            
        resultado = buscar_pagina("20261201", "20261205", "AL", pagina=pagina)
        todas_licitacoes.extend(resultado["data"])

        for licitacao in resultado["data"]:
            unidade = licitacao.get("unidadeOrgao") or {}
            municipio = unidade.get("municipioNome", "—")
            uf = unidade.get("ufSigla", "")

            valor = licitacao.get("valorTotalEstimado") or 0
            data_limite = licitacao.get("dataEncerramentoProposta") or "—"
            objeto = (licitacao.get("objetoCompra") or "")[:80]     

            print(f"Município: {municipio}/{uf}")
            print(f"Valor estimado: R$ {valor:,.2f}")
            print(f"Data limite: {data_limite}")
            print(f"Objeto: {objeto}")
            print("-" * 40)

        if pagina >= resultado["totalPaginas"]:
            print(f"Total: {len(todas_licitacoes)} licitações")
            break

        pagina += 1
        time.sleep(0.5)
        
        
if __name__ == "__main__":
    main()
