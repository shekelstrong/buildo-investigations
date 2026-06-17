# Buildo Investigations

**B2B SaaS-платформа для OSINT-расследований и due diligence на территории РФ.**

Ядро: [Flowsint](https://github.com/reconurge/flowsint) (графовая OSINT-платформа, Apache 2.0). Что добавляем мы:

- **Российские коннекторы**: ФНС ЕГРЮЛ/ЕГРИП, ФССП, ФТС, ГАС «Правосудие», Kad.Arbitr, Реестр МСП
- **Соцсети**: ВКонтакте, Telegram, Одноклассники, Авито
- **REST API + SDK** для интеграции в ваш B2B-процесс
- **Mini App** (Telegram) для быстрых проверок физлиц
- **Коробка** (on-premise) для банков и страховых
- **Аудит + логирование** для compliance

## Что в репо (статус 2026-06-17)

```
buildo-investigations/
├── README.md                          ← вы здесь
├── docs/
│   ├── 00-product-vision.md           ← зачем, для кого, как монетизируем
│   ├── 01-architecture.md             ← что берём из flowsint, что пишем своё
│   ├── 02-russian-connectors.md       ← список + API endpoints каждого
│   ├── 03-api-spec.md                 ← REST API спецификация
│   ├── 04-pricing-and-gtm.md          ← ценообразование, GTM-стратегия
│   ├── 05-mvp-roadmap.md              ← что делаем в первые 90 дней
│   └── 06-floysint-integration.md     ← как подключаем upstream
├── src/
│   ├── connectors/                    ← модули для каждого источника данных
│   │   ├── egrul/                     ← ФНС (компании, ИНН, ОГРН)
│   │   ├── fssp/                      ← ФССП (исполнительные производства)
│   │   ├── vk/                        ← ВКонтакте (профили, группы)
│   │   ├── telegram/                  ← Telegram (публичные каналы, посты)
│   │   └── avito/                     ← Авито (объявления, продавцы)
│   ├── api/                           ← FastAPI сервис-обёртка
│   ├── graph/                         ← обёртки вокруг flowsint-core
│   └── billing/                       ← ЮKassa, тарифы, квоты
├── tests/
└── docker-compose.yml                 ← dev-окружение
```

## MVP (3 месяца → 1-2 платящих клиента)

1. **Неделя 1-2**: ядро — `connectors/egrul` + `connectors/vk` + `connectors/telegram`
2. **Неделя 3-4**: REST API с 3 основными эндпоинтами: `/api/v1/lookup`, `/api/v1/graph`, `/api/v1/audit`
3. **Неделя 5-6**: Mini App (Telegram) — ввод ИНН/email/телефона → отчёт с графом
4. **Неделя 7-8**: pricing + ЮKassa + Telegram Stars
5. **Неделя 9-12**: GTM — 50 исходящих на коллекторов, антифрод-отделы, HR-агентства

## Что берём из flowsint

| Из flowsint | Используем как | Своё поверх |
|---|---|---|
| `flowsint-core` (Neo4j-граф) | Storage layer | Свой слой кеша + авто-merge сущностей |
| `flowsint-api` (FastAPI) | Auth + CRUD | Свой billing + quotas + audit log |
| `flowsint-app` (React/Vite) | Admin panel | Mini App + embed widget |
| `flowsint-enrichers` | Plugin-система | Российские коннекторы (ФНС, ФССП, …) |

## Связанные ссылки

- **Upstream**: https://github.com/reconurge/flowsint (Apache 2.0, 6.8k ⭐)
- **Продуктовая стратегия**: https://github.com/shekelstrong/nemo-team-docs/tree/main/Проекты/Buildo-Investigations
- **Telegram-канал**: TODO после MVP

## License

AGPL-3.0 для коробочной версии. SaaS-версия — коммерческая лицензия.
