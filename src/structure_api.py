"""External data access: UniProt, RCSB PDB, AlphaFold DB and STRING.

Every fetch has a timeout, retries with back-off and a friendly error.
``*_with_source`` wrappers return the data together with a SourceRecord.
Cached results keep their original retrieval time and are labelled cached.
No Streamlit widgets are called inside cached functions.
"""

from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any

import requests
import streamlit as st
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from src.provenance import (
    SourceRecord,
    alphafold_api_url,
    alphafold_page_url,
    is_allowed_url,
    normalise_pdb,
    normalise_string_id,
    normalise_uniprot,
    pdb_entity_url,
    pdb_file_url,
    pdb_meta_url,
    pdb_page_url,
    string_api_url,
    string_page_url,
    uniprot_fasta_url,
    uniprot_page_url,
    utc_now_iso,
)

TIMEOUT = (6, 20)
CACHE_TTL = 6 * 3600
USER_AGENT = "ProteinScope/2.0 (protein analysis platform)"


class FetchError(Exception):
    """Raised with a user-facing message when a remote request fails."""


def _session() -> requests.Session:
    s = requests.Session()
    retry = Retry(
        total=3,
        backoff_factor=0.6,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET"}),
        raise_on_status=False,
    )
    s.mount("https://", HTTPAdapter(max_retries=retry))
    s.headers["User-Agent"] = USER_AGENT
    return s


def _get(url: str, service: str, accept: str = "*/*") -> requests.Response:
    """GET an allowlisted URL with timeout and retries."""
    if not is_allowed_url(url):
        raise FetchError(f"Blocked request to a host outside the allowlist ({service}).")
    try:
        resp = _session().get(url, timeout=TIMEOUT, headers={"Accept": accept})
    except requests.Timeout as exc:
        raise FetchError(f"{service} did not respond in time. Please try again shortly.") from exc
    except requests.RequestException as exc:
        raise FetchError(f"{service} could not be reached. Check the connection or try again later.") from exc
    return resp


def _mark_cached(rec: SourceRecord, started: float) -> SourceRecord:
    """Flag a record as cached if it was retrieved before this call started."""
    try:
        t = datetime.fromisoformat(rec.retrieved_at).timestamp()
    except ValueError:
        return rec
    out = SourceRecord.from_dict(rec.to_dict())
    out.cached = t < started - 1.0
    return out


# ------------------------------------------------------------------ UniProt
@st.cache_data(ttl=CACHE_TTL, show_spinner=False)
def _fetch_uniprot_cached(acc: str) -> tuple[str, dict]:
    url = uniprot_fasta_url(acc)
    resp = _get(url, "UniProt", "text/plain")
    if resp.status_code in (400, 404):
        raise FetchError(f"UniProt has no entry for accession {acc}.")
    if resp.status_code != 200:
        raise FetchError(f"UniProt returned status {resp.status_code}. Please try again later.")
    text = resp.text
    if not text.startswith(">"):
        raise FetchError(f"UniProt returned no sequence for {acc}.")
    rec = SourceRecord(
        name="UniProt",
        identifier=acc,
        data_url=url,
        page_url=uniprot_page_url(acc),
        retrieved_at=utc_now_iso(),
        release_or_version=resp.headers.get("X-UniProt-Release", ""),
        note="UniProtKB FASTA record",
    )
    return text, rec.to_dict()


def fetch_uniprot_with_source(accession: str) -> tuple[str, SourceRecord]:
    """FASTA text of a UniProtKB entry with its SourceRecord (uniprot2023)."""
    acc = normalise_uniprot(accession)
    if not acc:
        raise FetchError(f"'{accession}' is not a valid UniProt accession (for example P69905).")
    started = time.time()
    text, rec = _fetch_uniprot_cached(acc)
    return text, _mark_cached(SourceRecord.from_dict(rec), started)


def fetch_uniprot_fasta(accession: str) -> str | None:
    """FASTA text for an accession, or None on failure."""
    try:
        return fetch_uniprot_with_source(accession)[0]
    except FetchError:
        return None


# ----------------------------------------------------------------- RCSB PDB
@st.cache_data(ttl=CACHE_TTL, show_spinner=False)
def _fetch_pdb_cached(pdb_id: str) -> tuple[str, dict]:
    url = pdb_file_url(pdb_id)
    resp = _get(url, "RCSB PDB", "text/plain")
    if resp.status_code == 404:
        meta = _get(pdb_meta_url(pdb_id), "RCSB PDB")
        if meta.status_code == 200:
            raise FetchError(
                f"Entry {pdb_id} exists but is published only in mmCIF format; "
                "PDB-format coordinates are not available."
            )
        raise FetchError(f"No RCSB PDB entry was found for {pdb_id}.")
    if resp.status_code != 200:
        raise FetchError(f"RCSB PDB returned status {resp.status_code}. Please try again later.")
    rec = SourceRecord(
        name="RCSB PDB",
        identifier=pdb_id,
        data_url=url,
        page_url=pdb_page_url(pdb_id),
        retrieved_at=utc_now_iso(),
        note="Experimental coordinates, PDB format",
    )
    return resp.text, rec.to_dict()


def fetch_pdb_file_with_source(pdb_id: str) -> tuple[str, SourceRecord]:
    """PDB-format text with its SourceRecord (rcsb_pdb2023)."""
    pid = normalise_pdb(pdb_id)
    if not pid:
        raise FetchError(f"'{pdb_id}' is not a valid four-character PDB ID (for example 1A3N).")
    started = time.time()
    text, rec = _fetch_pdb_cached(pid)
    return text, _mark_cached(SourceRecord.from_dict(rec), started)


def fetch_pdb_file(pdb_id: str) -> str | None:
    """Backward-compatible: PDB text or None."""
    try:
        return fetch_pdb_file_with_source(pdb_id)[0]
    except FetchError:
        return None


@st.cache_data(ttl=CACHE_TTL, show_spinner=False)
def _fetch_pdb_meta_cached(pdb_id: str) -> tuple[dict, dict]:
    url = pdb_meta_url(pdb_id)
    resp = _get(url, "RCSB Data API", "application/json")
    if resp.status_code != 200:
        raise FetchError(f"Metadata for {pdb_id} is unavailable (status {resp.status_code}).")
    data = resp.json()
    meta: dict[str, Any] = {
        "Title": (data.get("struct") or {}).get("title", ""),
        "Method": ", ".join(e.get("method", "") for e in data.get("exptl") or []),
        "Resolution": "",
        "Deposited": ((data.get("rcsb_accession_info") or {}).get("deposit_date") or "")[:10],
        "Released": ((data.get("rcsb_accession_info") or {}).get("initial_release_date") or "")[:10],
        "Organism": "",
    }
    res = (data.get("rcsb_entry_info") or {}).get("resolution_combined") or []
    if res:
        meta["Resolution"] = f"{float(res[0]):.2f} Å"
    try:
        ent = _get(pdb_entity_url(pdb_id, 1), "RCSB Data API", "application/json")
        if ent.status_code == 200:
            orgs = ent.json().get("rcsb_entity_source_organism") or []
            meta["Organism"] = ", ".join(sorted({o.get("scientific_name", "") for o in orgs if o.get("scientific_name")}))
    except FetchError:
        pass
    version = ""
    revs = (data.get("pdbx_audit_revision_history") or [])
    if revs:
        last = revs[-1]
        version = f"revision {last.get('major_revision', '')}.{last.get('minor_revision', '')}"
    rec = SourceRecord(
        name="RCSB Data API",
        identifier=pdb_id,
        data_url=url,
        page_url=pdb_page_url(pdb_id),
        retrieved_at=utc_now_iso(),
        release_or_version=version,
        note="Entry metadata",
    )
    return meta, rec.to_dict()


def fetch_pdb_metadata_with_source(pdb_id: str) -> tuple[dict, SourceRecord]:
    """Title, method, resolution and organism of an RCSB entry."""
    pid = normalise_pdb(pdb_id)
    if not pid:
        raise FetchError(f"'{pdb_id}' is not a valid PDB ID.")
    started = time.time()
    meta, rec = _fetch_pdb_meta_cached(pid)
    return meta, _mark_cached(SourceRecord.from_dict(rec), started)


# ---------------------------------------------------------------- AlphaFold
@st.cache_data(ttl=CACHE_TTL, show_spinner=False)
def _fetch_alphafold_cached(acc: str) -> tuple[str, dict, dict]:
    api = alphafold_api_url(acc)
    resp = _get(api, "AlphaFold DB", "application/json")
    if resp.status_code in (400, 404, 422):
        raise FetchError(f"AlphaFold DB has no model for {acc}.")
    if resp.status_code != 200:
        raise FetchError(f"AlphaFold DB returned status {resp.status_code}. Please try again later.")
    entries = resp.json()
    if not entries:
        raise FetchError(f"AlphaFold DB has no model for {acc}.")
    canonical = [e for e in entries if e.get("uniprotAccession", "").upper() == acc] or entries
    entry = max(canonical, key=lambda e: int(e.get("latestVersion") or 0))
    pdb_url = entry.get("pdbUrl", "")
    if not is_allowed_url(pdb_url):
        raise FetchError("AlphaFold DB returned a model link outside the trusted hosts; it was not followed.")
    model = _get(pdb_url, "AlphaFold DB", "text/plain")
    if model.status_code != 200:
        raise FetchError(f"The AlphaFold model file could not be downloaded (status {model.status_code}).")
    meta = {
        "Title": entry.get("uniprotDescription", ""),
        "Method": "Predicted model (AlphaFold)",
        "Organism": entry.get("organismScientificName", ""),
        "Gene": entry.get("gene", ""),
        "Model": entry.get("entryId", ""),
        "Created": entry.get("modelCreatedDate", ""),
        "Model version": str(entry.get("latestVersion", "")),
        "Model URL": pdb_url,
    }
    rec = SourceRecord(
        name="AlphaFold DB",
        identifier=acc,
        data_url=pdb_url,
        page_url=alphafold_page_url(acc),
        retrieved_at=utc_now_iso(),
        release_or_version=f"model v{entry.get('latestVersion', '')}",
        note=f"Prediction API: {api}",
    )
    return model.text, meta, rec.to_dict()


def fetch_alphafold_with_source(accession: str) -> tuple[str, dict, SourceRecord]:
    """AlphaFold model (PDB text), metadata and SourceRecord (alphafold_db2022)."""
    acc = normalise_uniprot(accession)
    if not acc:
        raise FetchError(f"'{accession}' is not a valid UniProt accession.")
    started = time.time()
    text, meta, rec = _fetch_alphafold_cached(acc)
    return text, meta, _mark_cached(SourceRecord.from_dict(rec), started)


# ------------------------------------------------------------------- STRING
@st.cache_data(ttl=CACHE_TTL, show_spinner=False)
def _fetch_string_cached(identifier: str, species: int, required_score: int) -> tuple[list[dict], dict]:
    url = string_api_url(identifier, species, required_score)
    resp = _get(url, "STRING", "application/json")
    if resp.status_code in (400, 404):
        raise FetchError(f"STRING did not recognise '{identifier}' for taxon {species}.")
    if resp.status_code != 200:
        raise FetchError(f"STRING returned status {resp.status_code}. Please try again later.")
    data = resp.json()
    if isinstance(data, dict) and data.get("Error"):
        raise FetchError(f"STRING: {data.get('ErrorMessage') or data.get('Error')}")
    version = ""
    try:
        v = _get("https://string-db.org/api/json/version", "STRING", "application/json")
        if v.status_code == 200 and v.json():
            version = f"STRING {v.json()[0].get('string_version', '')}"
    except (FetchError, ValueError):
        pass
    rec = SourceRecord(
        name="STRING",
        identifier=identifier,
        data_url=url,
        page_url=string_page_url(identifier, species),
        retrieved_at=utc_now_iso(),
        release_or_version=version,
        note=f"species {species}, required_score {required_score}",
    )
    return list(data), rec.to_dict()


def fetch_string_with_source(identifier: str, species: int = 9606, score_threshold: float = 0.4) -> tuple[list[dict], SourceRecord]:
    """STRING network edges (string2023) with the exact query URL as provenance."""
    ident = normalise_string_id(identifier)
    if not ident:
        raise FetchError(f"'{identifier}' is not a valid protein identifier.")
    started = time.time()
    rows, rec = _fetch_string_cached(ident, int(species), int(round(score_threshold * 1000)))
    return rows, _mark_cached(SourceRecord.from_dict(rec), started)


def fetch_string_interactions(protein_name: str, species: int = 9606, score_threshold: float = 0.4) -> list[dict]:
    """Backward-compatible: list of interaction dicts or an empty list."""
    try:
        return fetch_string_with_source(protein_name, species, score_threshold)[0]
    except FetchError:
        return []


def now_utc() -> datetime:
    """Current UTC datetime."""
    return datetime.now(timezone.utc)
