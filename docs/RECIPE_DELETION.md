# Delete recipes and drinks · v1.50.2

## Deutsch

1. **Rezepte** oder **Getränke** öffnen und das gespeicherte Rezept/Getränk auswählen.
2. **Rezept löschen** bzw. **Getränk löschen** drücken.
3. Namen und Auswirkungen in der Sicherheitsabfrage prüfen und bestätigen oder abbrechen.

Die Arbeitsdefinition, ihre aktuellen Zutatenzeilen und alle damit verknüpften Schnellwahltasten einschließlich ihrer Bilder werden gemeinsam entfernt. Andere Lebensmittel und Rezepte bleiben bestehen. Die Auswahl wird geleert und Suchtreffer/Auswahllisten werden aktualisiert. Eine noch nicht gespeicherte neue Definition braucht nicht gelöscht zu werden: **Neues Rezept** leert den Entwurf.

**Erhalten bleiben:** bereits gebuchte Portionen, ihre Nährwerte, Mengen, Zeiten und Health-Status; festgeschriebene Versionen; eingefrorene Verwendungen in anderen Rezepten und Essensplänen; Originaldateien/Fotos. Die Version eines alten Tagebucheintrags lässt sich weiterhin in dessen Details öffnen. Bestehende Pläne nutzen ihren gespeicherten Stand und können weiter bearbeitet oder als gegessen eingetragen werden. Neue Pläne/aktuelle Auswahllisten bieten das gelöschte Arbeitsrezept nicht mehr an.

Löschen eines Arbeitsrezepts ist kein Löschen seiner früheren Mahlzeiten und erfordert keine Health-Korrektur. Um den tatsächlichen Verzehr zu entfernen, den Tagebucheintrag separat löschen. Es gibt kein direktes Rückgängig für die Arbeitsdefinition; eine frühere ZIP-Sicherung kann den gesamten früheren Datenstand wiederherstellen und ersetzt dabei den aktuellen Stand. Archivierte Originale/Sicherungen sind keine automatisch wiederhergestellte Rezeptliste.

## English

Open **Recipes** or **Drinks**, select a saved definition, then use **Delete recipe** or **Delete drink**. Check its name and effects in the confirmation, then confirm or cancel.

The working definition, its ingredient rows and linked quick-add buttons/images are removed together in a transaction. Other foods/recipes remain. The editor resets and search/selection lists refresh. An unsaved new definition can simply be cleared using **New recipe**.

Logged portions, nutrients, quantities, timestamps and Health status remain unchanged. Frozen versions, nested uses in other recipes, saved meal plans, and original files/photos are kept. A logged entry's frozen version remains readable in its details. Existing plans retain their snapshot and can still be edited or marked eaten. The deleted working recipe disappears from current recipe lists and new-plan choices.

Deleting a recipe does not remove its past meals or require a Health correction. Delete a diary entry separately to remove actual intake. There is no direct undo for working definitions; restoring a previous ZIP backup replaces the entire dataset with that earlier state. Archived originals/backups do not automatically recreate a recipe in the current list.

## API

`DELETE /recipes/{id}` uses the same browser session or Bearer API authentication as other Friss endpoints. No body is required. The UI asks for confirmation before sending this request.

```json
{"deleted":1,"deleted_ingredients":3,"removed_buttons":2}
```

Only ingredient rows whose top-level `recipe_id` equals the deleted definition are removed. Diary entries reference recipes through their `source`/`recipe_snapshot`, and other recipes keep nested snapshots, so their values are unaffected. Immutable `recipe_versions` rows and original files remain available and are included in ZIP backups. `GET /recipes/{id}` returns 404 afterwards; individual archived versions remain readable via `GET /recipes/{id}/versions/{version}`. Already completed intake requests retain their idempotent retry behavior.

A missing/already deleted working recipe returns 404 without further changes. The UI accepts this as completion when retrying a lost delete response. Invalid UUIDs return 422 and unauthenticated requests return 401. Removing linked buttons increments the settings version, so stale settings cannot silently restore them. Unrelated settings/buttons/images remain unchanged.
