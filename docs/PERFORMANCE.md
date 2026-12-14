# Save/refresh performance · v1.50.1

## English

The Save button waits for persistence/photo upload and the refreshed view. Previously that refresh loaded Home, all recipes and the selected diary day sequentially. Every recipe recalculation decoded the entire entry history to find its ingredients, so work grew roughly with both history size and recipe count. Home/day reads also decoded unrelated historical foods. Large recipe responses repeated raw ingredient data already present in the displayed ingredients.

v1.50.1 uses indexed ingredient/day/alcohol queries, decodes only relevant rows, reuses a connection while listing recipes, and streams recent-food reads instead of preloading the entire ledger. The dashboard requests `GET /recipes?include_raw=false` to omit duplicate raw arrays while retaining complete ingredient snapshots needed for editing. Default `/recipes` responses remain compatible for existing API clients.

Independent refresh requests start together. A late response cannot overwrite a newer refresh, a different selected day or a signed-out view. Save confirmation and retry IDs retain their existing behavior. Bulk JSON reads use standard gzip when the client supports it, with bounded compression chunks; photos and already compressed ZIP backups bypass it. Nothing changes stored nutrients, recipe versions, Health states or exact diary timestamps. BAC reads retain all historical alcohol, including unresolved drinks and cross-midnight/long-duration effects; there is no arbitrary lookback cutoff.

### Measured example

One local synthetic run used 12,000 diary entries, 40 recipes with 8 ingredients each (12,320 entry rows total), source snapshots/notes and 15 entries on the selected day. Measurements include local ASGI request/serialization work, without a home-server/VPN connection:

| Read | Before | After |
| --- | ---: | ---: |
| Home summary | 0.861 s | 0.081 s |
| Recipes used by dashboard | 11.813 s | 0.047 s |
| Selected day entries | 0.543 s | 0.079 s |
| Sum of those read times | 13.217 s | 0.207 s |

The old full recipe JSON body was 2,384,311 bytes. The compact body was 1,200,071 bytes decoded and about 26 KB gzip encoded. Repeated source notes compress well in this fixture; real ratios depend on the data. A separate Chromium check on the large fixture measured the Save button becoming available in 0.316 s locally and 0.400 s with simulated 100-ms latency/10-Mbps throughput. These are development measurements, not measurements or guarantees for a user's hardware or connection.

With dependencies installed, `python3 scripts/benchmark_refresh.py` reproduces the synthetic fixture in a temporary directory, using no personal dataset. The script prints timings and encoded/decoded sizes; dataset setup time is outside request timings.

### If your installation still feels slow

Update using `./update.sh`, reopen the page and verify v1.50.1. Test a BLS/manual food or water entry on home Wi-Fi and through the usual VPN. A difference between those paths can indicate network latency/throughput. Open Food Facts barcode lookups, website imports and image OCR can add external-service or processing time beyond the ordinary refresh. Server CPU/storage load also matters.

For diagnosis, browser Developer Tools → Network separates the POST `/entries` (or recipe intake) from `/home-summary`, `/recipes?include_raw=false` and the selected-day GET `/entries`. Check which request actually takes time. Avoid sharing authorization headers, cookies, API keys or personal response data.

## Deutsch

Langes Speichern konnte durch Friss selbst entstehen: Nach dem Schreiben wurden Home, alle Rezepte und der ausgewählte Tag nacheinander geladen. Dabei wurde bisher für jedes einzelne Rezept das gesamte Tagebuch eingelesen, um seine Zutaten zu finden. Je mehr Historie und Rezepte, desto größer die unnötige Arbeit.

Version 1.50.1 verwendet gezielte Datenbankabfragen und Indizes, überträgt weniger doppelte Rezeptdaten, komprimiert große JSON-Antworten und startet unabhängige Aktualisierungen gleichzeitig. Verspätete Antworten überschreiben keine neueren Ansichten, anderen Tage oder abgemeldeten Sitzungen. Gespeicherte Nährwerte, Rezeptstände, Health-Status und genaue Zeitstempel bleiben gleich. Die BAC-Berechnung berücksichtigt weiterhin die gesamte Alkoholhistorie.

Im oben beschriebenen lokalen Test mit 12.320 Einträgen und 40 Rezepten sank die reine Aktualisierungsarbeit von rund 13,2 auf 0,2 Sekunden. Das ist kein Messwert deines eigenen Servers. VPN, Verbindung, Hardware sowie Open Food Facts, Webseitenimporte oder OCR können zusätzliche Zeit benötigen.

Mit `./update.sh` aktualisieren und die Seite neu öffnen. Bei weiterem Warten einen BLS-/manuellen Eintrag oder Wasser im Heim-WLAN und über VPN vergleichen. In den Browser-Entwicklertools zeigt **Netzwerk**, ob das Schreiben oder eine der anschließenden Aktualisierungen dauert. Das optionale Benchmark-Skript oben arbeitet ausschließlich mit synthetischen Daten in einem temporären Verzeichnis.
