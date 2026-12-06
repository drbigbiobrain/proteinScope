# ProteinScope

A Streamlit protein analysis platform with authentication, seven analysis modules
and full source traceability.

## Folder structure

```
protein_analyzer/
  app.py                       entry point: environment setup, login gate, sidebar, routing
  requirements.txt
  .streamlit/config.toml       theme (same palette as src/ui.py)
  src/
    __init__.py
    auth.py                    salted scrypt / PBKDF2 hashing, sign-up, lockout, password change
    db.py                      SQLite: users, workspace (active sequence), analysis_history
    state.py                   session state, inactivity timeout, history recording
    ui.py                      CSS design system, layout components, helix, render_sources()
    viz.py                     shared Plotly theme and chart builders
    sequence.py                FASTA parsing, validation, translation, ProtParam properties, scales
    prediction.py              Chou-Fasman secondary structure estimate
    alignment.py               Needleman-Wunsch / Smith-Waterman, affine gaps, BLOSUM62
    mutation.py                point-mutation parsing and effects
    structure_api.py           UniProt, RCSB PDB, AlphaFold DB, STRING (timeouts, retries, cache)
    structure_viz.py           PDB parsing, phi/psi, 3Dmol.js viewer
    provenance.py              SourceRecord, ID validation, URL builders, host allowlist, export headers
    references.py              REFERENCES (citations, DOI and PubMed links)
    tables.py                  BLOSUM62 and DIWV tables
  views/
    login.py  dashboard.py  sequence_input.py  physicochemical.py  residue_profiles.py
    secondary_structure.py  pairwise_alignment.py  mutation_analysis.py
    structure_interactions.py  account.py
  tests/
    test_sequence.py  test_prediction.py  test_alignment.py  test_mutation.py
    test_provenance.py  test_structure.py  test_auth_db.py
    backbone.py  (synthetic backbone builder)   verify_links.py  (manual DOI check)
```

## Windows PowerShell

```powershell
cd protein_analyzer
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

```powershell
python -m pytest -q
```

```powershell
streamlit run app.py
```

If script execution is blocked when activating the virtual environment, run
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.

The first account created becomes Admin; later accounts are Members.

## Theme

The look follows the reference screenshots: deep navy surfaces with a teal
accent in dark mode, white cards with a navy primary in light mode. All colours
are defined once in `PALETTES` in `src/ui.py` (which drives the CSS, Plotly
charts and the DNA helix) and mirrored in `.streamlit/config.toml`. To use the
burgundy palette from the original brief, change `primary`, `accent`,
`helix_a` and the background values in both places.

## Storage on Streamlit Community Cloud

SQLite is stored in `data/proteinscope.db` on the container's local disk.
Streamlit Community Cloud containers are ephemeral: whenever the app restarts,
redeploys or sleeps, the file is lost and **all accounts and history reset**.
Use a hosted Postgres database for persistence.

### Switching to Postgres (Supabase or any Postgres)

1. Create a project at Supabase (or another Postgres host). Copy the connection
   string from Project Settings, Database, Connection string, URI (use the
   pooled "Transaction" connection on port 6543 for Streamlit Cloud).
2. Add `psycopg[binary]==3.2.*` to `requirements.txt`.
3. Locally, create `.streamlit/secrets.toml` (it is git-ignored):

   ```toml
   [postgres]
   url = "postgresql://postgres.xxxx:PASSWORD@aws-0-region.pooler.supabase.com:6543/postgres"
   ```

   On Streamlit Cloud, paste the same block into App settings, Secrets.
4. Create the tables once (Supabase SQL editor):

   ```sql
   CREATE TABLE users (
     id BIGSERIAL PRIMARY KEY, full_name TEXT NOT NULL,
     username TEXT NOT NULL UNIQUE, email TEXT NOT NULL UNIQUE,
     pw_salt BYTEA NOT NULL, pw_hash BYTEA NOT NULL, pw_algo TEXT NOT NULL,
     role TEXT NOT NULL DEFAULT 'Member', created_at TEXT NOT NULL,
     failed_attempts INTEGER NOT NULL DEFAULT 0, locked_until DOUBLE PRECISION NOT NULL DEFAULT 0);
   CREATE UNIQUE INDEX users_username_ci ON users (lower(username));
   CREATE UNIQUE INDEX users_email_ci ON users (lower(email));
   CREATE TABLE workspace (user_id BIGINT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
     payload TEXT NOT NULL, updated_at TEXT NOT NULL);
   CREATE TABLE analysis_history (id BIGSERIAL PRIMARY KEY,
     user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
     tool TEXT NOT NULL, sequence_name TEXT NOT NULL, summary TEXT NOT NULL DEFAULT '',
     source_urls TEXT NOT NULL DEFAULT '[]', created_at TEXT NOT NULL);
   ```

5. In `src/db.py`, replace `connect()` so it uses Postgres when the secret exists:

   ```python
   import streamlit as st

   def _pg_url() -> str | None:
       try:
           return st.secrets["postgres"]["url"]
       except (KeyError, FileNotFoundError):
           return None

   @contextmanager
   def connect(path=None):
       url = _pg_url()
       if url and path is None:
           import psycopg
           from psycopg.rows import dict_row
           with psycopg.connect(url, row_factory=dict_row) as conn:
               yield _PgAdapter(conn)
           return
       ...  # existing SQLite body

   class _PgAdapter:
       """Translate '?' placeholders to '%s' so the existing queries run unchanged."""
       def __init__(self, conn): self.conn = conn
       def execute(self, sql, params=()):
           sql = sql.replace("?", "%s").replace("COLLATE NOCASE", "")
           sql = sql.replace("username = %s OR email = %s", "lower(username) = lower(%s) OR lower(email) = lower(%s)")
           cur = self.conn.cursor(); cur.execute(sql, params); return cur
       def executescript(self, _): pass          # schema is created in step 4
       def commit(self): self.conn.commit()
   ```

   For inserts, Postgres does not provide `lastrowid`; change `create_user` to
   append `RETURNING id` and read `cur.fetchone()["id"]`. Change
   `init_db()` to skip the SQLite `PRAGMA` migration when using Postgres.
   Every query in `db.py` already uses bound parameters, so no other change is
   needed.
6. Redeploy. Accounts and history now survive restarts.

## How to test

* `python -m pytest -q` runs 113 tests: ProtParam values for the haemoglobin
  alpha sample (MW +/- 0.5 Da, pI +/- 0.05, GRAVY +/- 0.002, instability and
  aliphatic index +/- 0.05, extinction coefficients exact), Chou-Fasman
  behaviour, alignment scores, mutation parsing, phi/psi recovery from a
  synthetic backbone, hashing, lockout, history, URL builders, ID rejection,
  the host allowlist and reference completeness.
* In the app: sign up, load an example on Sequence Input, then open each
  module. Each run adds an entry to Account, Analysis history, with links.

## Known limitations

* Session state lives in the browser tab: refreshing the page or opening a
  URL directly starts a new session and asks for sign-in again. Use the
  sidebar to move between pages.
* Streamlit text inputs commit on Enter or when the field loses focus, so the
  password-strength meter and inline validation update at that point rather
  than on every keystroke.
* Chou-Fasman and the hydropathy transmembrane heuristic are estimates.
* Alignment is pure Python and limited to 6 million matrix cells (about
  2,400 x 2,400 residues).
* PDB-format files only: entries published solely as mmCIF are reported, not
  converted. The 3Dmol.js library loads from the jsDelivr CDN in the browser.
* Values from the instability-index and BLOSUM62 tables were taken from
  published sources; physicochemical outputs match Biopython's ProtParam
  implementation exactly for the three example proteins.

## Links and DOIs not verified at build time

The build environment had no access to doi.org, PubMed, UniProt, RCSB,
AlphaFold DB or STRING, so no link was resolved live and every entry in
`REFERENCES` is marked `verified: False` (the app labels these "link not yet
verified"). The identifiers are the published ones. Run
`python -m tests.verify_links` once with internet access and set
`verified=True` for each entry that resolves. Two entries deserve a check:

* `gasteiger2005` (book chapter DOI `10.1385/1-59259-890-0:571`, contains a colon).
* `chou_fasman1978` (book series DOI `10.1002/9780470122921.ch2`).

The live API calls (UniProt FASTA, RCSB entry and file, AlphaFold prediction
API, STRING network API) were tested only against mocked responses.
