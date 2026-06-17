# Architecture

## Слои

```
┌─────────────────────────────────────────────────────────────┐
│                    Client Layer                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐   │
│  │ Telegram     │  │ Web Admin    │  │ Embed Widget     │   │
│  │ Mini App     │  │ (React/Vite) │  │ (Bitrix24/AmoCRM)│   │
│  └──────┬───────┘  └──────┬───────┘  └────────┬─────────┘   │
└─────────┼──────────────────┼───────────────────┼─────────────┘
          │                  │                   │
          ▼                  ▼                   ▼
┌─────────────────────────────────────────────────────────────┐
│                    Buildo API (FastAPI)                       │
│  ┌────────────┐  ┌────────────┐  ┌─────────────────────┐   │
│  │ Auth +     │  │ Billing +  │  │ Quotas +            │   │
│  │ Tenants    │  │ ЮKassa     │  │ Rate-limit          │   │
│  └────────────┘  └────────────┘  └─────────────────────┘   │
│  ┌────────────┐  ┌────────────┐  ┌─────────────────────┐   │
│  │ /lookup    │  │ /graph     │  │ /audit              │   │
│  └──────┬─────┘  └──────┬─────┘  └──────┬──────────────┘   │
└─────────┼────────────────┼────────────────┼────────────────────┘
          │                │                │
          ▼                ▼                ▼
┌─────────────────────────────────────────────────────────────┐
│               Buildo Graph Engine                            │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Wrappers around flowsint-core                       │  │
│  │  - Entity resolution (dedup by phone/email/inn)     │  │
│  │  - Graph query DSL                                  │  │
│  │  - Auto-merge: same person, different sources      │  │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Connector orchestrator (async)                     │  │
│  │  - Fan out to N connectors in parallel              │  │
│  │  - Cache layer (Redis, TTL 24h)                     │  │
│  │  - Fallback: if one source down, others continue    │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
          │                │                │
          ▼                ▼                ▼
┌─────────────────────────────────────────────────────────────┐
│                    Connectors                                │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────┐   │
│  │ ФНС      │ │ ФССП     │ │ ВК       │ │ Telegram     │   │
│  │ ЕГРЮЛ    │ │ исп.пр.  │ │ profiles │ │ channels     │   │
│  │ (беспл.) │ │ (беспл.) │ │ OAuth    │ │ (public)     │   │
│  └──────────┘ └──────────┘ └──────────┘ └──────────────┘   │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────┐   │
│  │ Авито    │ │ ГАС      │ │ ФТС      │ │ Реестр МСП   │   │
│  │ listings │ │ Правос.  │ │ ВЭД      │ │              │   │
│  └──────────┘ └──────────┘ └──────────┘ └──────────────┘   │
└─────────────────────────────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────┐
│                 Storage                                      │
│  ┌──────────────────────┐  ┌──────────────────────────┐    │
│  │  Neo4j (graph)       │  │  PostgreSQL (tenants,    │    │
│  │  - nodes: entities   │  │   billing, audit log)    │    │
│  │  - edges: relations  │  │                          │    │
│  └──────────────────────┘  └──────────────────────────┘    │
│  ┌──────────────────────┐  ┌──────────────────────────┐    │
│  │  Redis (cache,       │  │  MinIO/S3 (raw responses │    │
│  │   rate-limit)        │  │   from connectors)       │    │
│  └──────────────────────┘  └──────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

## Что берём из flowsint (и что НЕ берём)

| Из flowsint | Берём | Почему |
|---|---|---|
| `flowsint-core` (graph ops) | ✅ | Готовое ядро, 6.8k ⭐ upstream |
| `flowsint-api` (FastAPI база) | ❌ | У нас своя с billing + auth |
| `flowsint-app` (UI) | ❌ | У нас Mini App + embed widget |
| `flowsint-enrichers` (плагины) | ✅ | Используем plugin API |
| `flowsint-types` (типы) | ✅ | Готовые dataclasses |

**Подход**: пишем **тонкую прослойку** поверх flowsint-core, не дублируем логику.

## Стек

- **Backend**: Python 3.11+ / FastAPI / SQLAlchemy / httpx / aiohttp
- **Graph**: Neo4j 5.x (через flowsint-core)
- **Storage**: PostgreSQL 16 / Redis 7
- **Frontend**: React 19 / Vite 6 / Tailwind 3 / Telegram WebApp SDK
- **Deploy**: Docker Compose → VPS (Layero) + опционально Vercel для статики

## Tenant model

Multi-tenant from day 1:
- Каждый клиент = 1 tenant
- API-ключи per-tenant
- Квоты per-tenant
- Audit log per-tenant (для compliance)

## Стоимость инфраструктуры (на 100 клиентов)

| Компонент | Стоимость/мес |
|---|---|
| VPS 8 vCPU / 16 GB (Neo4j + API) | 8 000 ₽ |
| VPS 4 vCPU / 8 GB (Postgres + Redis) | 4 000 ₽ |
| Backups S3 | 1 000 ₽ |
| Мониторинг (Uptime Kuma) | 0 ₽ (self-hosted) |
| Домен + SSL | 200 ₽ |
| **ИТОГО** | **13 200 ₽/мес** |

На 100 клиентов с средним чеком 30 000 ₽ = 3 млн ₽/мес. COGS ~0.5%. **Wild margin**.

## Решения и почему

- **Postgres, не MongoDB**: для billing/audit/tenants реляционка лучше
- **Neo4j, не PostgreSQL Graph**: для графа связей Neo4j быстрее + есть свой query DSL
- **Своя обёртка над flowsint, не форк**: чтобы получать upstream обновления
- **Mini App, не standalone web-app**: 80% наших клиентов в Telegram
