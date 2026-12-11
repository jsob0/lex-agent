"""Fetch the acts from the ELI API and store the raw data in data/raw/<slug>/."""

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from lex_agent.acts import ACTS, Act
from lex_agent.ingest.eli import EliClient
from lex_agent.ingest.pdf_text import ExtractedText, extract_text


def fetch_act(act: Act, out_dir: Path, client: EliClient) -> dict:
    info = client.act_info(act.eli)
    pdf = client.download(info.text_url)
    extracted = extract_text(pdf)

    act_dir = out_dir / act.slug
    act_dir.mkdir(parents=True, exist_ok=True)
    (act_dir / "source.pdf").write_bytes(pdf)
    _write_extracted(act_dir, extracted)

    meta = {
        "slug": act.slug,
        "name": act.name,
        "name_en": act.name_en,
        "abbrev": act.abbrev,
        "eli": info.eli,
        "title": info.title,
        "status": info.status,
        "display_address": info.display_address,
        "eli_change_date": info.change_date,
        "latest_consolidated_text": info.consolidated_texts[0] if info.consolidated_texts else None,
        "source_url": info.text_url,
        "source_sha256": hashlib.sha256(pdf).hexdigest(),
        "pages": extracted.pages,
        "lines": extracted.lines,
        "fetched_at": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    (act_dir / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return meta


def _write_extracted(act_dir: Path, extracted: ExtractedText) -> None:
    (act_dir / "text.txt").write_text(extracted.text, encoding="utf-8")
    (act_dir / "margin_notes.txt").write_text(
        "".join(f"{note}\n" for note in extracted.margin_notes), encoding="utf-8"
    )


def extract_act(act: Act, raw_dir: Path) -> dict:
    """Re-extract text from the stored PDF without touching the snapshot itself."""
    act_dir = raw_dir / act.slug
    extracted = extract_text((act_dir / "source.pdf").read_bytes())
    _write_extracted(act_dir, extracted)
    meta = json.loads((act_dir / "meta.json").read_text(encoding="utf-8"))
    meta["lines"] = extracted.lines
    (act_dir / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return meta


def fetch_all(out_dir: Path, acts: tuple[Act, ...] = ACTS) -> list[dict]:
    client = EliClient()
    return [fetch_act(act, out_dir, client) for act in acts]
