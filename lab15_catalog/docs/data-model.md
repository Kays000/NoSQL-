# Модель данных

Коллекция `products`:
```json
{ "sku": "SKU-0000001", "name": "Product 1", "category": "phones",
  "price": 499.0, "stock": 3, "createdAt": "ISODate(...)" }
```
Индексы: `uniq_sku` (unique), `idx_category_price` (оптимизация AP1).
Права: `catalog_app` — readWrite, `catalog_ro` — read.
