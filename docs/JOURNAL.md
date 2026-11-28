# All-dates diary / Tagebuch · v1.48.0

## English

Choose **Journal** in the navigation. This is a view of all logged meals and drinks, across every date. The daily Meals page remains available for entering food and reviewing a particular day.

- Newest consumption timestamps first; dates and times use the browser's timezone.
- Search saved German/English food names, product names, descriptions, notes, original AI messages, BLS codes or barcodes. Case and accents are ignored. Each whitespace-separated search term must occur somewhere in those fields. `%`, `_` and quotes are literal characters, not wildcards.
- Clear the search to browse everything. Results show 50 entries per page and the full matching count; Previous/Next reach older entries beyond 1,000 records.
- Rows show the existing source tags, quantity, available energy and Health/processing status. A name opens normal entry details, where existing edit/copy/delete controls apply. Back to journal retains the query and page within the current browser session. Results reload on return and after local edits; Refresh reloads changes made elsewhere.
- Recipe-definition ingredients stay on recipe pages; logged recipe portions appear here. Inbox captures appear after conversion into actual diary entries.
- Search is local and read-only: no external food database, AI request, nutrient recalculation or Health export is triggered by searching. It works offline when the full Friss server is running on your laptop with a restored dataset; opening a home-server PWA while disconnected is still insufficient.

No new data tables or backup changes are needed. There is no cross-device merge or synchronization. The existing backup/restore workflow still replaces the whole dataset.

## API

Authenticated `GET /journal/entries?q=apple&limit=50&offset=0` returns:

```json
{
  "entries": [],
  "total": 0,
  "offset": 0,
  "limit": 50,
  "next_offset": null
}
```

`q` is optional, up to 200 characters. `limit` is 1–100, default 50; `offset` is a nonnegative integer, up to 1,000,000,000. An offset beyond the current results clamps to the last page, or zero for an empty result, so deletions do not strand the browser on an empty page. Count and page use one database read transaction. Entries with a nonempty `recipe_id` are excluded. Ordering uses the timestamp's actual instant (including UTC offsets), then insertion row ID for ties.

Each entry is a lightweight list summary: identity/type, timestamp, description, quantity, barcode/drink when present, source, processing/Health status, reason, revision, food names, recipe identity/category and energy where available. Raw food nutrients, complete recipe snapshots, originals and photos are omitted; use `GET /entries/{id}/details` for full detail. Existing missing-as-zero interpretation and OFF empty-nutrition warnings are retained. Existing `/entries` clients keep their current API behavior.

## Deutsch

Über **Tagebuch** im Menü lassen sich sämtliche gebuchten Mahlzeiten und Getränke über alle Tage anzeigen und durchsuchen. **Mahlzeiten** bleibt die Seite zum Erfassen und für die Tagesansicht.

Die Suche berücksichtigt gespeicherte Lebensmittelnamen beider Sprachen, Beschreibungen, Notizen, ursprüngliche KI-Texte, BLS-Codes und Barcodes. Groß-/Kleinschreibung und Akzente werden ignoriert; mehrere Suchwörter müssen alle in den durchsuchten Feldern vorkommen. Sonderzeichen wie `%` oder `_` werden wörtlich gesucht. Eine leere Suche zeigt alles.

Die Liste ist nach Verzehrzeitpunkt absteigend sortiert, mit Datum und Uhrzeit in der Browser-Zeitzone. Jeweils 50 Treffer werden angezeigt; **Zurück / Weiter** erreicht auch ältere Einträge jenseits von 1.000 Datensätzen. Quellentags, Menge, Kalorien und Verarbeitungs-/Health-Status entsprechen den bestehenden Ansichten. Der Name öffnet die Detailansicht. **Zurück zum Tagebuch** behält Suche und Seite innerhalb der laufenden Browser-Sitzung bei und lädt die Daten neu. Nach Änderungen in einem anderen Browser **Aktualisieren** wählen.

Rezeptzutaten bleiben in ihren Rezepten; gebuchte Portionen stehen im Tagebuch. Inbox-Erfassungen erscheinen erst nach Umwandlung. Die Suche verändert keine Daten und fragt keine externen Dienste ab. Bei einer vollständigen lokalen Friss-Installation funktioniert sie auch ohne Internet. Das bisherige Backup-Verfahren ersetzt weiterhin den gesamten Datenbestand; es führt keine parallelen Datenstände zusammen.
