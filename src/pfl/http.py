"""Cliente HTTP mínimo para os coletores (biblioteca padrão, sem dependência nova).

Só aceita HTTPS. Não faz novas tentativas: o número de tentativas e o intervalo são
[H] H18 e ficam para depois da T-12. A resposta é lida inteira antes de devolver.
"""

from __future__ import annotations

import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class HttpResponse:
    status: int
    body: bytes


class HttpClient(Protocol):
    def get(self, url: str, *, headers: dict[str, str], timeout: float) -> HttpResponse: ...


class UrllibHttpClient:
    """GET via urllib. Erros HTTP viram `HttpResponse` com o status; erros de rede sobem."""

    def get(self, url: str, *, headers: dict[str, str], timeout: float) -> HttpResponse:
        if not url.startswith("https://"):
            raise ValueError("apenas URLs https:// são aceitas")
        request = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
                return HttpResponse(status=response.status, body=response.read())
        except urllib.error.HTTPError as exc:
            return HttpResponse(status=exc.code, body=exc.read() or b"")
