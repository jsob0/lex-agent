"""Client for the Sejm ELI API (https://api.sejm.gov.pl/eli)."""

from dataclasses import dataclass

import httpx

BASE_URL = "https://api.sejm.gov.pl/eli"

# Type "U" is the ISAP unified text of the base act: up to date even after the latest
# announcement and without the announcement preamble. The base act's HTML ("H") is the
# original text (e.g. the 1974 Labour Code), and announcements with the consolidated
# text ("T") are PDF-only.
TEXT_TYPE = "U"


@dataclass(frozen=True)
class ActInfo:
    eli: str
    title: str
    status: str
    display_address: str
    change_date: str
    text_file: str
    consolidated_texts: list[str]

    @property
    def text_url(self) -> str:
        return f"{BASE_URL}/acts/{self.eli}/text/{TEXT_TYPE}/{self.text_file}"


class EliClient:
    def __init__(self, client: httpx.Client | None = None) -> None:
        self._client = client or httpx.Client(timeout=60, follow_redirects=True)

    def act_info(self, eli: str) -> ActInfo:
        resp = self._client.get(f"{BASE_URL}/acts/{eli}")
        resp.raise_for_status()
        data = resp.json()
        text_file = next(
            (t["fileName"] for t in data.get("texts", []) if t["type"] == TEXT_TYPE), None
        )
        if text_file is None:
            raise ValueError(f"{eli}: no text of type {TEXT_TYPE!r} in the ELI API")
        return ActInfo(
            eli=eli,
            title=data["title"],
            status=data["status"],
            display_address=data["displayAddress"],
            change_date=data["changeDate"],
            text_file=text_file,
            consolidated_texts=[
                r["id"] for r in data.get("references", {}).get("Inf. o tekście jednolitym", [])
            ],
        )

    def download(self, url: str) -> bytes:
        resp = self._client.get(url)
        resp.raise_for_status()
        return resp.content
