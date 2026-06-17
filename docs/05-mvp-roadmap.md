# Buildo Investigations — MVP Roadmap (90 дней)

## Phase 0: Foundation (неделя 1, сейчас)

- [x] **Репозиторий создан**: `shekelstrong/buildo-investigations`
- [x] **README + docs/** с product vision, architecture
- [x] **FastAPI скелет** с mock endpoints
- [x] **5 коннекторов** (EGRUL/FSSP/VK/Telegram/Avito) — stubs
- [ ] **Docker Compose** для dev (postgres + redis + neo4j + api)
- [ ] **CI** (lint + test)
- [ ] **pyproject.toml** + `uv sync`

## Phase 1: First Blood (недели 2-3)

Цель: **1 рабочий коннектор + 10 платящих пресейлов** на лендинге.

- [ ] **EGRUL коннектор** (реальный) — fetch from https://egrul.nalog.ru/
  - Rate-limit handling
  - Кеш в Redis (TTL 24h)
  - Парсинг HTML (BeautifulSoup)
- [ ] **Telegram коннектор** (реальный) — на базе парсера из `telefeed`
  - Public posts / channel discovery
  - Username → user ID через t.me/{username}
- [ ] **Лендинг** `buildo-investigations.ru` (одностраничник, юридически чистый)
  - "Что мы делаем" (без обещания "пробива")
  - Pricing
  - Демо-форма "Оставь заявку"
  - ЮKassa / Telegram Stars / Cryptobot для оплаты
- [ ] **100 исходящих** на коллекторов, антифрод-отделы, HR-агентства
- [ ] **5 онбордингов** в Mini App (бесплатный тариф)

## Phase 2: First Revenue (недели 4-6)

Цель: **1 платящий клиент, MRR 8 000 ₽**.

- [ ] **Mini App** (Telegram) — ввод ИНН/email/телефона → отчёт
- [ ] **VK коннектор** (реальный) — OAuth flow, кеш профилей
- [ ] **FSSP коннектор** (реальный) — исполнительные производства
- [ ] **Risk-score engine** (простая эвристика) — green/yellow/red
- [ ] **Web dashboard** для админа
- [ ] **Billing** (ЮKassa, тарифы, квоты)
- [ ] **DPA / договор** с юристом (для enterprise-клиентов)
- [ ] **First paying customer** — 1 closed deal, 8 000 ₽/мес

## Phase 3: Product-Market Fit (недели 7-12)

Цель: **5 платящих клиентов, MRR 100 000 ₽**.

- [ ] **Embed widget** для Bitrix24/AmoCRM
- [ ] **Avito коннектор** (парсинг объявлений)
- [ ] **Graph UI** (визуализация связей на React)
- [ ] **Audit-режим** (полный отчёт с PDF)
- [ ] **Тим-аккаунты** (multi-user)
- [ ] **Audit log** (для compliance)
- [ ] **Публичный API** (документация на docs.buildo-investigations.ru)
- [ ] **Маркетинг**: Telegram-канал, faceless YouTube, кейсы

## Что НЕ делаем в первые 90 дней

- ❌ Avito парсинг (риск юридических проблем, оставим на потом)
- ❌ ФТС (сложно, нишевая аудитория)
- ❌ ГАС Правосудие (требует авторизации через Госуслуги)
- ❌ Коробка (on-prem) — слишком дорого поддерживать
- ❌ ML risk-score (начнём с простых правил)

## Burn rate (per month)

| Статья | Стоимость |
|---|---|
| Дев-окружение (VPS) | 5 000 ₽ |
| ЮKassa fees | 0 ₽ (нет транзакций) |
| Домен + SSL | 200 ₽ |
| LLM для Mini App (LLM) | 0 ₽ (используем telefeed MCP) |
| **ИТОГО** | **5 200 ₽/мес** |

## Ключевые метрики (цели на конец 90 дней)

- 1 000 регистраций в Mini App
- 100 paid API calls
- 5 платящих клиентов
- MRR 100 000 ₽
- LTV/CAC > 6 (organic GTM)
