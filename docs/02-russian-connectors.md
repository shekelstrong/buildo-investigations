# Russian Connectors — спецификация

## Список и приоритеты

| # | Коннектор | Источник | Auth | Стоимость | MVP | Спринт |
|---|---|---|---|---|---|---|
| 1 | **ФНС ЕГРЮЛ/ЕГРИП** | egrul.nalog.ru | нет | бесплатно | ✅ week 2 | backend |
| 2 | **Telegram public** | t.me/s/{channel} | нет | бесплатно | ✅ week 2 | backend |
| 3 | **VK profiles** | api.vk.com | OAuth token | 1 000 ₽/мес (VK Service) | week 2-3 | backend |
| 4 | **ФССП** | fssp.gov.ru/iss/ip | нет | бесплатно | week 3 | backend |
| 5 | **ГАС Правосудие** | sudrf.ru | через Госуслуги | бесплатно | week 4 | backend |
| 6 | **Реестр МСП** | rmsp.nalog.ru | нет | бесплатно | week 4 | backend |
| 7 | **ФТС ВЭД** | customs.gov.ru | ключ | требует аккредитации | week 8 | backend |
| 8 | **Kad.Arbitr** | kad.arbitr.ru | нет | бесплатно | week 5 | backend |
| 9 | **Авито** | avito.ru | нет | бесплатно, но terms | week 6 | backend |
| 10 | **Одноклассники** | api.ok.ru | OAuth | бесплатно | week 8 | backend |

## Формат коннектора

```python
class Connector:
    name: str  # уникальный ID

    async def lookup(self, **kwargs) -> list[Entity]:
        """Возвращает список entities, найденных по запросу."""
        ...

    async def health(self) -> bool:
        """True если коннектор работает (не упёрся в rate-limit, не в maint)."""
        ...

    async def close(self) -> None:
        """Закрыть HTTP-сессии."""
        ...
```

## Контракты данных (Entity)

```python
@dataclass
class Entity:
    id: str                # уникальный ID внутри нашей системы
    type: str              # company, person, email, phone, telegram, vk
    value: str             # то, что мы искали (ИНН, email, etc.)
    attributes: dict       # любые доп. поля
    sources: list[str]     # какие коннекторы его нашли
    confidence: float      # 0..1
```

## Примеры

### EGRUL (ФНС)

```python
ent = await egrul.lookup(inn="7707083893")
# → Entity(type="company", value="7707083893", attributes={
#     "name": "ПАО СБЕРБАНК",
#     "kpp": "773601001",
#     "ogrn": "1027700132195",
#     "status": "active",
#     "registration_date": "1991-06-20",
#     "address": "г. Москва, ул. Вавилова, 19",
#     "ceo_name": "Греф Герман Оскарович",
# }, sources=["egrul"], confidence=0.99)
```

### Telegram public

```python
ent = await telegram.lookup(username="durov")
# → Entity(type="telegram", value="durov", attributes={
#     "channel_title": "Durov's Channel",
#     "subscribers": 12_500_000,
#     "verified": True,
#     "last_post_at": "2026-06-17T10:00:00Z",
# }, sources=["telegram"], confidence=0.95)
```

### VK profiles

```python
ent = await vk.lookup(vk_id="1")
# → Entity(type="vk", value="vk.com/id1", attributes={
#     "first_name": "Павел",
#     "last_name": "Дуров",
#     "verified": True,
#     "followers": 9_000_000,
# }, sources=["vk"], confidence=0.99)
```

## Кеш

- Все ответы кешируются в Redis с TTL 24h
- Ключ: `connector:{name}:{hash(query)}`
- При cache hit: добавляем `cached_at` timestamp
- Rate-limit на коннектор (10 req/sec по умолчанию)

## Rate limiting (per-tenant)

- Free: 100 req/мес, 1 req/sec
- Pro: 10 000 req/мес, 10 req/sec
- Business: 100 000 req/мес, 50 req/sec
- Enterprise: unlimited

## Юридические ограничения

**НЕ собираем**:
- Паспортные данные (без явного согласия субъекта)
- Данные о детях
- Медицинские данные
- Данные о частной жизни (переписки, фото без публичного доступа)

**Источники только публичные** (открытые реестры, публичные профили).
