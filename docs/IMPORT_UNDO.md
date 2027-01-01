# Import history and undo · v1.53.0

## English

After a direct BLS-name or combined recipe/intake import, use **Undo import** in its result. For an older import, open **Meals → Import history and undo**. The paginated history also includes the existing JSON and BLS-meal diary batches. It shows the name, a saved entry's date/time when available, count, short import ID and completed/removed status. It does not invent an unavailable historic import date.

Undo first opens a **preview**, listing the exact diary entries/ingredient rows, any recipe and linked quick-add buttons that would be removed. Closing the preview cancels without deleting. Only **Remove this import** performs removal.

- Only entries owned by that batch are selected. Later copies, other meals and unrelated data are kept. Already deleted records are not recreated.
- For a combined recipe/intake import, an unchanged recipe with no other diary/nested uses or saved plans is removed together with its working ingredients and linked quick-add buttons/images. If its definition/ingredients changed or it is used elsewhere, the recipe is **kept**, and the preview explains this. Its imported diary entry can still be removed.
- For a JSON batch that added ingredients to an existing recipe, only those imported ingredient rows are removed. The parent recipe and prior logged portions retain their snapshots. Use the normal recipe correction action separately if historical intake also needs correction.
- An active Health claim blocks removal until completed/released. Already exported Apple Health values are **not deleted automatically**; the preview and completion message remind you to correct them on the iPhone.
- Originals, removal audit files and immutable recipe versions remain archived. Undo is removal from the active dataset, not a purge or an automatic restore of the pre-import dataset. There is no separate "redo" button; a deliberate fresh request can create new records. Restoring an older ZIP replaces the entire dataset with that earlier state.

The preview is checked again when confirming. If affected data changes in the meantime, Friss returns a conflict and asks you to reload/review it, rather than deleting with an outdated preview. A completed removal can safely be retried. The receipt is marked **undone** so resending the original import cannot resurrect its records (HTTP 409). Use normal editing for corrections or a deliberately new request for a new import. Completed/undone receipts and audit files are included in ZIP backups.

History covers completed entry batches, including direct-name imports, combined recipe/intake imports, the review-based JSON importer and BLS meal imports. The saved-only `/bls/recipes` API is not an entry batch; delete such a definition through the normal recipe deletion function.

## Deutsch

Nach einem BLS-Namenimport oder kombinierten Rezept-/Verzehrimport **Import rückgängig machen** wählen. Ältere Importe stehen unter **Mahlzeiten → Importverlauf und Rückgängig**, einschließlich der bisherigen JSON- und BLS-Mahlzeitenimporte.

Zuerst erscheint eine **Vorschau** mit den betroffenen Tagebucheinträgen, Zutaten, gegebenenfalls dem Rezept und verknüpften Schnellwahltasten. Schließen bricht ab. Erst **Diesen Import entfernen** löscht die angezeigten aktiven Datensätze.

Nur Datensätze dieses Imports werden entfernt. Andere Mahlzeiten, spätere Kopien und Pläne bleiben erhalten. Ein unverändertes und sonst unbenutztes importiertes Rezept wird samt Arbeitszutaten/Schnellwahltasten entfernt. Wurde es später bearbeitet oder anderswo verwendet, bleibt das Rezept erhalten; die Vorschau erklärt dies. Bei einem Import in ein bereits bestehendes Rezept werden nur die importierten Zutaten entfernt; frühere Verzehre behalten ihre Momentaufnahme.

Laufende Health-Reservierungen verhindern das Entfernen, bis der Export abgeschlossen/freigegeben ist. Schon nach Apple Health geschriebene Werte dort separat korrigieren. Originaldateien, Löschprotokolle und Versionsarchive bleiben erhalten. Eine ZIP-Wiederherstellung ist weiterhin ein vollständiger Austausch des Datenstands, kein gezieltes Rückgängig.

Ändern sich betroffene Daten nach der Vorschau, muss sie neu geladen und geprüft werden. Der Beleg bleibt als **rückgängig gemacht** bestehen; derselbe Import wird durch Wiederholung nicht neu angelegt (409). Für neue Daten bewusst eine neue Anfrage verwenden. Gespeicherte Rezepte ohne Tagebuchbatch aus `/bls/recipes` werden über die normale Rezept-Löschfunktion verwaltet.

## API

All endpoints require the existing session or Bearer API key.

- `GET /imports?limit=20&offset=0` → `{imports, total, offset, next_offset}`. Limit 1–100; follow pages for older batches. Processing batches are not undoable/listed.
- `GET /imports/{id}/undo-preview` → a current preview with `token`, `can_undo`, entry summaries, `diary_count`, `ingredient_count`, `recipe_action`, `keep_reason`, quick-button count and Health warnings. `recipe_action` is `delete`, `keep`, `missing` or `none`. An already removed import returns `status: "undone"` and its saved result.
- `POST /imports/{id}/undo` with `{"token":"COPY_THE_PREVIEW_TOKEN"}` → `status: "undone"`, removed counts, recipe action, Health warning and `undone_at`. The token is an optimistic concurrency check, not an API key. Keep the Authorization header.

Unknown import: 404. Invalid token/body: 422. Stale preview or active Health claim: 409. Confirming an already undone import returns its saved result without further mutation. Recipe/entry/quick-button removals and receipt updates share one database transaction. Original/archive files are retained; a removal audit captures the affected state. All supported import writers reject replay of an undone batch.
