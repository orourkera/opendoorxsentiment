# Opendoor X Sentiment Monitor (Local Edition)

## Overview
Opendoor X Sentiment Monitor is a local-first toolkit that captures public X (Twitter) chatter about Opendoor and its leadership, analyzes sentiment, clusters conversations, and highlights influential voices. The goal is to give the communications team fast, low-cost visibility into emerging narratives without relying on paid infrastructure.

## Tech Stack (Local-Friendly)
- **Language & Tooling**: Python 3.11 managed with `uv` or `poetry` for reproducible virtualenvs and dependency locking.
- **APIs & Rate Control**: Official X API (Free tier) via OAuth2; custom token-bucket throttler and cached responses to honor strict quotas.
- **Storage**: SQLite for operational data and queue persistence; DuckDB/Parquet snapshots for analytical workloads without external services.
- **Processing Framework**: Async Python (`asyncio`, `pydantic`, `aiosqlite`, `polars`) for ingestion, enrichment, and aggregation jobs running on a single machine.
- **NLP & ML**: Hugging Face transformers (`sentence-transformers`, `cardiffnlp/twitter-roberta-base-sentiment-latest`) executed locally with PyTorch/`onnxruntime`; optional VADER baseline for quick heuristics.
- **Clustering & Analytics**: `bertopic`, UMAP, and HDBSCAN from `scikit-learn` to derive conversation themes and keyword explanations.
- **Application Layer**: FastAPI + Uvicorn for serving analysis APIs, Prometheus-style metrics, and future integrations.
- **Dashboard & Reporting**: Streamlit UI backed by Plotly visualizations; Markdown digests delivered via Slack webhook or SMTP.
- **Scheduling & Automation**: `apscheduler` or cron for periodic jobs; lightweight scripts for backfill and digest generation.
- **Observability**: Python structured logging, local metrics counters, and optional Prometheus/Grafana pairing if needed.

## Key Features
- **Targeted Collection**: Pull recent posts about Opendoor, leadership handles, and curated keywords using X API (free tier) with rate-aware scheduling.
- **Sentiment & Embeddings**: Apply local transformer models for sentiment scoring and topic embeddings so everything runs on a laptop.
- **Conversation Clustering**: Group related posts to reveal major themes and surface representative examples.
- **Influence Insights**: Track author reach via follower counts and engagement signals to prioritize outreach.
- **Explorable Dashboard**: Streamlit UI for filtering by time, topic, sentiment, and author; drill down into raw posts.
- **Daily Digest**: Automated summary (Slack/email) covering sentiment shifts, top clusters, and high-impact accounts.

## Local-First Tooling (Free / Nearly Free)
- **Data Acquisition**: Official X API (Free tier) + graceful fallbacks (`snscrape` for emergency gaps).
- **Storage**: SQLite for operational reads/writes; DuckDB/Parquet for analytics snapshots.
- **Processing**: Python (uv/Poetry) + `asyncio`, `polars`, `pydantic`, `aiosqlite`.
- **NLP**: Hugging Face `sentence-transformers` + `cardiffnlp/twitter-roberta-base-sentiment-latest`; optional VADER baseline.
- **Clustering**: `bertopic` (UMAP + HDBSCAN) or standalone `scikit-learn` components.
- **Dashboard**: Streamlit, Plotly, and simple Markdown digests.
- **Scheduling & Alerts**: `apscheduler`, cron, Slack webhook, or SMTP via free Gmail app password.

## Business Buckets
- **Buying**: Acquisition journey, financing, offers, mortgage, and buyer sentiment.
- **Selling**: Listings, cash offers, home preparation, seller experience.
- **Competition**: Mentions of rival platforms (Zillow, Redfin, Offerpad, iBuyers, etc.).
- **Leadership**: References to Opendoor executives, founders, or management commentary.
- **Business Analysis**: Earnings, financial performance, analyst takes, Wall Street discussion.
- **Growth Levers**: Partnerships, new markets, product launches, expansion strategies.
- **Opportunities**: Positive feedback or desired features in the buying/selling process that highlight differentiators to amplify.

## Rate Limit Strategy
- Respect X Free tier caps (~1.5k requests/day, 500k tweets/month; verify once key is provisioned).
- Centralize limits in configuration and enforce token-bucket guardrails per endpoint.
- Log `x-rate-limit-remaining` headers, persist usage snapshots, and throttle new work when buffer < 10%.

## Implementation Checklist

### Phase 0 — Foundations
- [ ] Capture confirmed X Free tier quotas and write to `docs/rate-limits.md`.
- [ ] Set up Python project scaffold (`uv` or `poetry`, `.python-version`, `.gitignore`).
- [ ] Create `.env.example` with placeholders for X credentials and alert destinations.
- [ ] Implement centralized settings module that loads `.env` and exposes rate-limit constants.
- [ ] Configure structured logging (JSON option + console-friendly handler).

### Phase 1 — Data Layer
- [ ] Design SQLite schema (`tweets`, `authors`, `clusters`, `cluster_metrics`, `ingestion_state`).
- [ ] Generate migration script or schema bootstrap command (`python -m app.db.init`).
- [ ] Implement data access helpers (async `aiosqlite` queries + domain models).
- [ ] Document backup/retention plan and vacuum strategy.

### Phase 2 — Ingestion Service
- [ ] Implement X OAuth2 client with retry/backoff + rate-limit header capture.
- [ ] Build search fetcher for `search_recent` with keyword/handle templates.
- [ ] Add user metadata enrichment call with local caching to avoid duplicate requests.
- [ ] Wire ingestion pipeline (`asyncio` workers) writing raw payloads to SQLite staging tables.
- [ ] Create CLI `python -m app.ingest.run --window 15m` to run on schedule.

### Phase 3 — Backfill & Recovery
- [ ] Implement backfill command that chunks by time range and sleeps to respect quotas.
- [ ] Persist last seen `tweet_id` and resume pointers in `ingestion_state` table.
- [ ] Add watchdog job that pauses ingestion when remaining quota < safety threshold and schedules retry.
- [ ] Produce troubleshooting doc for quota exhaustion and API failures.

### Phase 4 — Enrichment Pipeline
- [ ] Build normalization step (lowercasing, URL stripping, language detection).
- [ ] Cache author stats (followers, verified flag, engagement rates) in SQLite and refresh on TTL.
- [ ] Define bucket taxonomy keywords, handles, and seed examples; store in `config/buckets.yaml`.
- [ ] Download sentiment and embedding models; add script to warm-cache weights locally.
- [ ] Implement batch embedding + sentiment scoring with CPU-friendly batching.
- [ ] Auto-tag tweets into business buckets using rules + embedding similarity; persist confidence scores.

### Phase 5 — Clustering & Aggregation
- [ ] Set up recurrent job (`apscheduler`) to load new embeddings and run BERTopic (or UMAP + HDBSCAN).
- [ ] Store cluster assignments, keyphrases, representative tweets, and topic timestamps.
- [ ] Compute per-cluster sentiment/volume metrics and write to `cluster_metrics`.
- [ ] Calculate influence score per author (followers × engagement × sentiment weight) and persist leaderboard.
- [ ] Derive bucket proportions per cluster and expose primary/secondary bucket tags.

### Phase 6 — Analysis API
- [ ] Stand up FastAPI app exposing cluster summaries, sentiment timeline, and author leaderboard endpoints.
- [ ] Add pagination, filtering (date range, sentiment band, cluster id), and caching layer.
- [ ] Implement auth stub (API key/token) for future RBAC.
- [ ] Write integration tests for key endpoints and data access patterns.

### Phase 7 — Dashboard & Reporting
- [ ] Build Streamlit dashboard with timeline, cluster heatmap, leaderboard, and tweet explorer tabs.
- [ ] Connect dashboard to API or direct SQLite reads with caching.
- [ ] Surface bucket filters and detailed tweet lists (including Opportunities highlights).
- [ ] Create daily digest generator producing Markdown summary (top clusters, sentiment shift, influential accounts).
- [ ] Wire digest delivery via Slack webhook or SMTP email and respect API reuse (no extra fetches).

### Phase 8 — Monitoring & QA
- [ ] Instrument ingestion/enrichment with structured logs and execution metrics.
- [ ] Add basic Prometheus-style counters (requests made, rate-limit remaining) exposed via FastAPI.
- [ ] Build unit tests for client rate-limit guard, enrichment transforms, and clustering job.
- [ ] Run end-to-end smoke test using sample keyword list and validate dashboard renders.
- [ ] Draft runbook covering model updates, cache resets, and data purges.

### Phase 9 — Pilot & Iteration
- [ ] Conduct internal pilot with comms stakeholders; gather feedback on clusters and UI.
- [ ] Refine keyword lists, cluster parameters, and sentiment calibration based on feedback.
- [ ] Schedule recurring model evaluation and metadata refresh cadence.
- [ ] Tag initial release (v0.1.0) and document next milestone objectives.

## Local Usage
- **Initialize DB**: `python -m app.cli db init`
- **Run ingestion once**: `python -m app.cli ingest run`
- **Enrich sentiment + embeddings**: `python -m app.cli enrich run`
- **Cluster conversations**: `python -m app.cli jobs clustering`
- **Influence scores**: `python -m app.cli jobs influence`
- **Start API**: `uvicorn app.api.main:app --reload`
- **Open dashboard**: `streamlit run app/dashboard/app.py`
- **Daily digest**: `python -m app.cli reporting daily-digest --send`

## Next Steps
1. Secure X API key and populate `.env`.
2. Complete Phase 0 checklist to unblock ingestion work.
3. Kick off Phase 2 ingestion client development once limits and credentials are confirmed.
