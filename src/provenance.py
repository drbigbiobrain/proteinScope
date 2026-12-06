"""Data provenance: source records, validated identifiers, URL builders and
the host allowlist used before any link is rendered or fetched."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any
from urllib.parse import quote, urlencode, urlparse

APP_NAME: str = "ProteinScope"
APP_VERSION: str = "2.0.0"

ALLOWED_HOSTS: frozenset[str] = frozenset(
    {
        "rest.uniprot.org",
        "www.uniprot.org",
        "www.rcsb.org",
        "files.rcsb.org",
        "data.rcsb.org",
        "alphafold.ebi.ac.uk",
        "string-db.org",
        "doi.org",
        "pubmed.ncbi.nlm.nih.gov",
        "web.expasy.org",
        "3dmol.csb.pitt.edu",
    }
)

# Official UniProtKB accession pattern.
UNIPROT_RE = re.compile(
    r"^(?:[OPQ][0-9][A-Z0-9]{3}[0-9]|[A-NR-Z][0-9](?:[A-Z][A-Z0-9]{2}[0-9]){1,2})$"
)
PDB_RE = re.compile(r"^[0-9][A-Z0-9]{3}$")
STRING_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.\-]{0,63}$")
TAXON_RE = re.compile(r"^[0-9]{1,8}$")


def utc_now_iso() -> str:
    """Current UTC time as an ISO 8601 string with seconds precision."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


@dataclass
class SourceRecord:
    """Where a piece of data came from.

    Attributes mirror the provenance specification: the human-readable source
    name, the identifier used, the exact data URL fetched, the human-readable
    page, the UTC retrieval time, the database release (when reported) and a
    free-text note. ``cached`` is set when the value was served from cache.
    """

    name: str
    identifier: str
    data_url: str = ""
    page_url: str = ""
    retrieved_at: str = field(default_factory=utc_now_iso)
    release_or_version: str = ""
    note: str = ""
    cached: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Serialise to a plain dict."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SourceRecord":
        """Build from a dict, ignoring unknown keys."""
        known = {k: data.get(k, "") for k in cls.__dataclass_fields__ if k != "cached"}
        rec = cls(**known)  # type: ignore[arg-type]
        rec.cached = bool(data.get("cached", False))
        return rec

    def links(self) -> list[dict[str, str]]:
        """Return the allowlisted links of this record as label/url pairs."""
        out: list[dict[str, str]] = []
        if self.page_url and is_allowed_url(self.page_url):
            out.append({"label": f"{self.name} entry {self.identifier}", "url": self.page_url})
        if self.data_url and is_allowed_url(self.data_url):
            kind = "API query" if "/api/" in self.data_url or "/rest/v1/" in self.data_url else "data file"
            out.append({"label": f"{self.name} {kind} for {self.identifier}", "url": self.data_url})
        return out


USER_PROVIDED = "User-provided sequence (no external source)"


def user_source(label: str = "Pasted or uploaded sequence") -> SourceRecord:
    """Source record for a sequence typed or uploaded by the user."""
    return SourceRecord(name="User input", identifier=label, note=USER_PROVIDED)


# ---------------------------------------------------------------- validation
def normalise_uniprot(acc: str) -> str | None:
    """Return an upper-case, validated UniProt accession or None."""
    if not isinstance(acc, str):
        return None
    acc = acc.strip().upper()
    return acc if UNIPROT_RE.match(acc) else None


def normalise_pdb(pdb_id: str) -> str | None:
    """Return an upper-case, validated four-character PDB ID or None."""
    if not isinstance(pdb_id, str):
        return None
    pdb_id = pdb_id.strip().upper()
    return pdb_id if PDB_RE.match(pdb_id) else None


def normalise_string_id(identifier: str) -> str | None:
    """Return a validated STRING identifier (gene name or accession) or None."""
    if not isinstance(identifier, str):
        return None
    identifier = identifier.strip()
    return identifier if STRING_ID_RE.match(identifier) else None


def _require(value: str | None, kind: str, raw: str) -> str:
    if value is None:
        raise ValueError(f"Invalid {kind}: {raw!r}")
    return value


# --------------------------------------------------------------- URL builders
def uniprot_fasta_url(acc: str) -> str:
    """Data URL of a UniProtKB FASTA record."""
    a = _require(normalise_uniprot(acc), "UniProt accession", acc)
    return f"https://rest.uniprot.org/uniprotkb/{quote(a)}.fasta"


def uniprot_page_url(acc: str) -> str:
    """Human-readable UniProtKB entry page."""
    a = _require(normalise_uniprot(acc), "UniProt accession", acc)
    return f"https://www.uniprot.org/uniprotkb/{quote(a)}/entry"


def pdb_file_url(pdb_id: str) -> str:
    """Download URL of a PDB-format coordinate file."""
    p = _require(normalise_pdb(pdb_id), "PDB ID", pdb_id)
    return f"https://files.rcsb.org/download/{quote(p)}.pdb"


def pdb_meta_url(pdb_id: str) -> str:
    """RCSB Data API entry endpoint."""
    p = _require(normalise_pdb(pdb_id), "PDB ID", pdb_id)
    return f"https://data.rcsb.org/rest/v1/core/entry/{quote(p)}"


def pdb_entity_url(pdb_id: str, entity: int = 1) -> str:
    """RCSB Data API polymer entity endpoint (used for organism)."""
    p = _require(normalise_pdb(pdb_id), "PDB ID", pdb_id)
    return f"https://data.rcsb.org/rest/v1/core/polymer_entity/{quote(p)}/{int(entity)}"


def pdb_page_url(pdb_id: str) -> str:
    """RCSB PDB structure page."""
    p = _require(normalise_pdb(pdb_id), "PDB ID", pdb_id)
    return f"https://www.rcsb.org/structure/{quote(p)}"


def alphafold_api_url(acc: str) -> str:
    """AlphaFold DB prediction API endpoint."""
    a = _require(normalise_uniprot(acc), "UniProt accession", acc)
    return f"https://alphafold.ebi.ac.uk/api/prediction/{quote(a)}"


def alphafold_page_url(acc: str) -> str:
    """AlphaFold DB entry page."""
    a = _require(normalise_uniprot(acc), "UniProt accession", acc)
    return f"https://alphafold.ebi.ac.uk/entry/{quote(a)}"


def string_api_url(identifier: str, species: int, required_score: int, add_nodes: int = 10) -> str:
    """Exact STRING network API query URL, including threshold and species."""
    ident = _require(normalise_string_id(identifier), "STRING identifier", identifier)
    if not TAXON_RE.match(str(species)):
        raise ValueError(f"Invalid NCBI taxon: {species!r}")
    score = max(0, min(1000, int(required_score)))
    params = urlencode(
        {
            "identifiers": ident,
            "species": int(species),
            "required_score": score,
            "add_nodes": int(add_nodes),
            "caller_identity": "proteinscope",
        }
    )
    return f"https://string-db.org/api/json/network?{params}"


def string_page_url(identifier: str, species: int | None = None) -> str:
    """STRING network page for an identifier."""
    ident = _require(normalise_string_id(identifier), "STRING identifier", identifier)
    url = f"https://string-db.org/network/{quote(ident)}"
    if species is not None and TAXON_RE.match(str(species)):
        url += f"?species={int(species)}"
    return url


# ------------------------------------------------------------------ allowlist
def is_allowed_url(url: str) -> bool:
    """True only for https URLs whose host is on the allowlist."""
    if not isinstance(url, str) or not url:
        return False
    try:
        parsed = urlparse(url.strip())
    except ValueError:
        return False
    if parsed.scheme != "https" or parsed.username or parsed.password:
        return False
    host = (parsed.hostname or "").lower()
    if parsed.port not in (None, 443):
        return False
    return host in ALLOWED_HOSTS


def safe_link_html(url: str, label: str) -> str:
    """Render an anchor for an allowlisted URL, or plain escaped text otherwise."""
    import html

    text = html.escape(label)
    if not is_allowed_url(url):
        return text
    return (
        f'<a href="{html.escape(url, quote=True)}" target="_blank" '
        f'rel="noopener noreferrer">{text}</a>'
    )


# ------------------------------------------------------------------- exports
def sources_header_lines(sources: list[SourceRecord], method_keys: list[str]) -> list[str]:
    """Lines describing sources and methods, for CSV/text export headers."""
    from src.references import REFERENCES

    lines = [
        f"Generated by {APP_NAME} {APP_VERSION} at {utc_now_iso()} (UTC)",
        "All values are theoretical and computed from the primary sequence unless stated.",
        "Data sources:",
    ]
    if not sources:
        lines.append("  none")
    for s in sources:
        lines.append(
            f"  {s.name} | identifier: {s.identifier} | data: {s.data_url or 'n/a'} | "
            f"page: {s.page_url or 'n/a'} | retrieved: {s.retrieved_at}"
            f"{' (cached)' if s.cached else ''} | version: {s.release_or_version or 'n/a'}"
            f"{' | ' + s.note if s.note else ''}"
        )
    lines.append("Methods:")
    for k in method_keys:
        ref = REFERENCES.get(k)
        if ref:
            lines.append(f"  {ref['citation']} {ref['doi_url'] or ref['pubmed_url']}")
    return lines


def csv_with_sources(csv_body: str, sources: list[SourceRecord], method_keys: list[str]) -> str:
    """Prefix CSV content with a commented sources block."""
    header = "\n".join("# " + line for line in sources_header_lines(sources, method_keys))
    return header + "\n" + csv_body


def history_links(sources: list[SourceRecord], method_keys: list[str] | None = None) -> str:
    """JSON payload for analysis_history.source_urls."""
    from src.references import REFERENCES

    links: list[dict[str, str]] = []
    for s in sources:
        links.extend(s.links())
    for k in method_keys or []:
        ref = REFERENCES.get(k)
        if ref and (ref["doi_url"] or ref["pubmed_url"]):
            links.append({"label": ref["label"], "url": ref["doi_url"] or ref["pubmed_url"]})
    return json.dumps(links)
