# Complete BLS search results · v1.50.3

## English

Shared food search on **Meals** and when adding recipe/drink ingredients matches text anywhere in the German or English BLS name. For example, `Salz` can match `Speisesalz`, and `salt` can match `table salt`. Matching is case-insensitive, normalizes accents/umlauts and treats `%` and `_` as literal characters. Custom synonyms can also provide matches under a different name.

Previously, the database already matched substrings, but the shared dropdown exposed only the first 15 ranked BLS foods. Longer names could disappear behind many short matches, without a way to see the rest. The new **BLS: … of … matches loaded** line makes the total visible. **Show more BLS results** adds up to 30 matches at a time until all matches in your installed dataset are loaded. The dropdown scrolls to the newly added results. You can also narrow the query.

Explicit synonyms and learned choices still rank ahead of text relevance; exact/short names remain preferred. Later pages keep favorite stars, suggested quantities and signed query-specific learning. Selecting a later food teaches Friss to show it higher for the same query next time. Loading more BLS results keeps the other displayed sources; a delayed Open Food Facts response keeps the additional BLS pages. Changing query/language/page, choosing a food or signing out clears paging and discards late results.

The count describes matching records in **your server's installed BLS data**, including explicit synonyms, not the complete public BLS website. No missing BLS foods are downloaded by this feature. Paging reflects current data/ranking; restart the search if another session changes foods or preferences while you are paging.

## Deutsch

Die gemeinsame Suche auf **Mahlzeiten** und beim Hinzufügen von Rezept-/Getränkezutaten findet Suchtext an jeder Stelle im deutschen oder englischen BLS-Namen, etwa `Salz` in `Speisesalz`. Groß-/Kleinschreibung und Akzente/Umlaute werden normalisiert; `%` und `_` werden als Zeichen behandelt. Eigene Synonyme ermöglichen zusätzlich abweichende Suchbegriffe.

Bisher passte die Datenbank bereits Teilwörter an, die gemeinsame Liste zeigte aber nur die ersten 15 BLS-Treffer. Lange Namen konnten hinter vielen kurzen Treffern verschwinden. Jetzt zeigt **BLS: … von … Treffern geladen** die Gesamtzahl. Mit **Weitere BLS-Treffer anzeigen** werden jeweils bis zu 30 ergänzt. So bleiben alle passenden Lebensmittel im installierten Datenbestand erreichbar. Die Liste scrollt zu den neu geladenen Treffern; ein genauerer Suchbegriff grenzt sie weiter ein.

Eigene Synonyme, gelernte Auswahl, Favoriten und Mengenvorschläge bleiben auch auf späteren Seiten aktiv. Die Auswahl eines späteren Treffers verbessert die Reihenfolge beim nächsten gleichen Suchbegriff. Bereits angezeigte andere Quellen bleiben erhalten; verspätete Open-Food-Facts-Antworten entfernen keine nachgeladenen BLS-Seiten. Bei neuer Suche, Sprach-/Seitenwechsel, Auswahl oder Abmeldung wird der Suchstand zurückgesetzt und verspätete Antworten werden verworfen.

Die Gesamtzahl bezieht sich auf den **auf deinem Server installierten BLS-Bestand**, einschließlich eigener Synonyme. Die Funktion lädt keine fehlenden Datensätze von der BLS-Website herunter. Wenn eine andere Sitzung während des Blätterns Daten oder Suchpräferenzen verändert, die Suche neu starten.

## API

All endpoints require the existing session or Bearer API authentication.

- `GET /search?q=Salz&remote=false` retains mixed results/warnings and adds `bls: {total, offset: 0, next_offset}`. It initially includes up to 15 BLS matches, even with many competing results from other sources.
- `GET /search/bls?q=Salz&lang=de&offset=15&limit=30` returns `{results, total, offset, next_offset}`. Results are small BLS summaries with `source`, `id`, `label`, `favorite`, optional `default_quantity`/synonym and `selection_token`. Submit the selected token with the same query/language to the existing `POST /search/selections`. This endpoint uses local BLS data and never queries Open Food Facts.
- `GET /foods?q=Salz&lang=de&offset=20&limit=20` retains its existing list response. Optional non-negative `offset` exposes later full food records. The default limit remains 20.
- `GET /bls/search?q=Salz&lang=de&offset=10&limit=10` retains its small AI-facing records and `database_count`, adding `total`, `offset`, `next_offset`. The default limit remains 10.

For paginated endpoints, follow `next_offset` until it is `null`. `total` is the matching count, while `database_count` is the entire installed food count. Limits are 1–100 per request. Ordering is determined before slicing pages. Existing callers can omit `offset` and ignore additive metadata. `GET /search/bls` follows `/search`'s 80-character query limit; the other two BLS endpoints allow 200 characters.
