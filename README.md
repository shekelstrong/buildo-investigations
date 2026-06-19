# Buildo Investigations

B2B SaaS for OSINT investigations and due diligence in Russia. REST API + Telegram Mini App.

- **Stack:** FastAPI + Neo4j + Redis + httpx + BeautifulSoup
- **Repo:** `shekelstrong/buildo-investigations`
- **License:** AGPL-3.0 (SaaS: commercial)

## What it does

Lookup Russian entities (INN, OGRN, full name, phone, email) across:

- **ФНС ЕГРЮЛ/ЕГРИП** (egrul.nalog.ru)
- **ФССП** (fssp.gov.ru) — court orders
- **ВКонтакте** (vk.com) — profiles, groups
- **Telegram** (t.me) — public channels
- **Авито** — listings, sellers

Returns a graph (entities + relations) and a risk score 0..1 with explanations.

## Run locally

```bash
git clone https://github.com/shekelstrong/buildo-investigations
cd buildo-investigations
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
# edit .env, set NEO4J_PASSWORD and BUILDO_INV_DEV_KEY
uvicorn api.main:app --reload --app-dir src
```

Open http://localhost:8000/docs for the OpenAPI explorer.

## Deploy to VPS (108.165.164.85)

```bash
# On VPS
mkdir -p ~/projects/buildo-investigations
cd ~/projects/buildo-investigations
git clone https://github.com/shekelstrong/buildo-investigations.git .
docker compose up -d --build
```

## Deploy via CI/CD

Already wired. Push to `main` → GitHub Actions → SSH to VPS → `git pull && docker compose up -d --build`.

Required GitHub Secrets (set once in repo Settings → Secrets):

| Secret | Value |
|---|---|
| `VPS_HOST` | `108.165.164.85` |
| `VPS_USER` | `root` |
| `VPS_SSH_KEY` | (private SSH key) |
| `VPS_DEPLOY_DIR` | `/root/projects/buildo-investigations` |

## Endpoints

| Method | Path | What |
|---|---|---|
| `GET` | `/health` | Liveness |
| `GET` | `/api/v1/usage` | Tenant quota |
| `POST` | `/api/v1/lookup` | Multi-source entity lookup |
| `POST` | `/api/v1/lookup/egrul?inn=...` | Direct ЕГРЮЛ lookup |
| `GET` | `/api/v1/graph/{value}?depth=2` | Graph around entity |
| `POST` | `/api/v1/audit` | Full audit + risk score |

Auth: `X-API-Key: <your-key>` header.

## Tests

```bash
pytest -q
```

16 tests covering EGRUL connector + risk scoring + API.

## Pricing

| Tier | Price | Quota |
|---|---|---|
| Free | $0 | 10 checks/month |
| Старт | 5 000 ₽/мес | 500 checks |
| Бизнес | 20 000 ₽/мес | 5 000 checks |
| Корпоративный | 50 000 ₽/мес | unlimited |

## License

AGPL-3.0 for self-hosted. Commercial license for SaaS.
