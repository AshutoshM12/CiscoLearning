# Backend Analytics

`analytics-api-response.png` shows the live `GET /analytics/devices` response. `/docs` is registered in FastAPI, but this browser cannot load Swagger UI's external JavaScript assets; the direct endpoint response is captured instead.

The endpoint reads the existing `devices` table (`device_id`, `name`, `device_type`, `ip_address`, `status`) and `alerts` table (`id`, `device_id`, `message`, `timestamp`). It returns fleet totals, three fixed type/status groups, total alerts, per-device counts, repeated-alert counts, and each device's latest alert.

The repository demonstrates `COUNT`/`CASE`, `AND`/`OR`, `GROUP BY`, a `LEFT OUTER JOIN` for zero-alert devices, an `INNER JOIN` with `HAVING count > 1`, and a `ROW_NUMBER` latest-alert subquery. Empty results are covered by isolated tests.

`query-plan-and-integrity.txt` records `EXPLAIN QUERY PLAN` for grouped, joined, repeated-alert, and latest-alert queries. Plans use scans and temporary grouping/order structures; with 19 devices and 3 alerts, there is no evidence that a persistent index is warranted. SQLite `integrity_check` returns `ok`.