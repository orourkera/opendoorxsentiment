# Runbook — Opendoor X Sentiment Monitor

## Common Tasks
- **Start API**: `uvicorn app.api.main:app --reload`
- **Run Streamlit Dashboard**: `streamlit run app/dashboard/app.py`
- **Ingest recent tweets**: `python -m app.cli ingest run`
- **Enrich sentiment + embeddings**: `python -m app.cli enrich run`
- **Cluster conversations**: `python -m app.cli jobs clustering`
- **Compute influence scores**: `python -m app.cli jobs influence`
- **Generate digest**: `python -m app.cli reporting daily-digest --send`

## Rate Limit Exhaustion
1. Check `logs/` for warnings like `Rate limit near exhaustion`.
2. Inspect `ingestion_state` table via `sqlite3 data/opendoor.db "SELECT * FROM ingestion_state;"`.
3. Pause ingestion scheduler (`Ctrl+C`) and wait for reset timestamp.
4. Reduce configured queries or extend run interval in `app/jobs/scheduler.py`.

## Model Updates
- Sentiment model defined in `.env` (`SENTIMENT_MODEL_NAME`). Update and run `python -m app.cli enrich run --batch-size 200` to backfill.
- Embedding model defined via `EMBEDDING_MODEL_NAME`.

## Data Recovery
- Database backups stored under `data/backups/` (configure cron). To restore: stop services, copy backup to `data/opendoor.db`, rerun migrations `python -m app.cli db init`.

## Troubleshooting
- **API Auth Failure**: Regenerate bearer token by clearing `X_BEARER_TOKEN` in `.env` and rerunning ingestion.
- **Streamlit errors**: Clear cache with `streamlit cache clear`.
- **Clustering empty**: Ensure embeddings exist (`python -m app.cli enrich run`).
