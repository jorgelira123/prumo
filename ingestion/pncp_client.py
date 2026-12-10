"""Client for the PNCP consultation API (tenders published by date range)."""

import logging
import time
from collections.abc import Iterator

import requests

logger = logging.getLogger(__name__)

BASE_URL = "https://pncp.gov.br/api/consulta"
TENDERS_ENDPOINT = "/v1/contratacoes/publicacao"
DEFAULT_PAGE_SIZE = 50
REQUEST_TIMEOUT_SECONDS = 60


def fetch_page(
    start_date: str,
    end_date: str,
    modality: int,
    page: int,
    uf: str | None = None,
    page_size: int = DEFAULT_PAGE_SIZE,

) -> dict:
    """Fetch one page of tenders. Dates are YYYYMMDD. Returns the raw JSON body."""

    params = {
        "dataInicial": start_date,
        "dataFinal": end_date,
        "codigoModalidadeContratacao": modality,
        "pagina": page,
        "tamanhoPagina": page_size
    }
    if uf is not None:
        params["uf"] = uf

    result = requests.get(BASE_URL+TENDERS_ENDPOINT, params=params, timeout=REQUEST_TIMEOUT_SECONDS)
    logger.debug("Página %s - status %s", page, result.status_code)

    if result.status_code == 204:
        return {"data": [], "totalRegistros": 0, "totalPaginas": 0}

    result.raise_for_status()
    return result.json()


def iter_pages(
    start_date: str,
    end_date: str,
    modality: int,
    uf: str | None = None,
    pause_seconds: float = 0.5,

) -> Iterator[dict]:
    """Yield each raw page, from page 1 until the last one."""
    page_number = 1

    while True:
        
        body = fetch_page(start_date=start_date, end_date=end_date, modality=modality, uf=uf, page=page_number)
        
        logger.info(
            "page %s/%s, %s records",
            page_number, body["totalPaginas"], len(body["data"]),
        )

        yield body  

        if page_number >= body["totalPaginas"]:
            break

        page_number += 1
        time.sleep(pause_seconds)


if __name__ == "__main__":
    
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    total = 0
    for page_body in iter_pages("20261201", "20261205", modality=4, uf="AL"):
        total += len(page_body["data"])
    logger.info("done: %s tenders", total)
