# Recipe version history · v1.50.0

## English

Each recipe/drink keeps its existing ID and name; versions do not create duplicate recipe-list entries. This is a linear content history. Ordinary recipe and ingredient editing continues to edit the working definition.

### Draft → frozen → next draft

1. A new recipe is **Draft v1**. Changes before it is used are part of the same draft.
2. The first logged meal freezes the complete recipe version: ingredients and nested/source snapshots, quantities, nutrients, servings, finished weight/volume, water/caffeine/alcohol additions, name and notes.
3. Further unchanged meals reuse that frozen version. The consumed portion/grams and meal time belong to each diary entry separately.
4. Changing recipe content afterwards creates the next draft under the same identity. This includes adding/deleting ingredients, amount changes, source refreshes/corrections that change stored ingredients, notes and portion/weight settings. Several edits before the next meal remain one draft.
5. Logging the changed recipe freezes its new version. Old versions are never overwritten, even if a diary entry is later deleted. Deliberately reverting a used current version to older content receives a new version when consumed.

Meal times, ingredient capture times, Health status and other operational metadata do not create recipe content versions. The existing missing-as-zero setting still controls interpretation/display/export; it does not fabricate source values in the archive.

### Browse and use history

Select a recipe on **Recipes** or **Drinks**. **Version history** shows the current draft/frozen state and saved versions. **View version** opens a read-only view of its ingredients, notes, servings/weight/volume and whole-recipe nutrients. Logged entries show `v1`, `v2`, etc. in the Meals list, Journal and details. A meal's detail screen can open its frozen version directly.

When adding a recipe meal, **Version to use** offers the current saved working definition or an archived version. Archived versions use their own ingredients, portions and finished weight/volume, even if today's recipe was changed or is incomplete. Portions/fractions still work without a finished weight; grams/ml still require that version's corresponding total. Nested recipe ingredients can also select an archived version.

Choosing an old version does not replace the current recipe. The working recipe continues to be edited through the normal controls. Edits before a version's first consumption are not individually retained, and this feature does not implement branches or merges.

### Existing correction workflows

Future-only saving leaves old diary entries and version references unchanged. Explicit **Save and correct previously logged entries** keeps old archives and assigns corrected immutable content to the affected entries. Retrospective manual-food corrections do the same, including nested recipe uses. This may reuse an identical known version or preserve another version; archives themselves stay unchanged.

Correction quantities, meal times, originals, revision audits and Health status follow the existing rules. Active claimed exports block corrections. Already written Apple Health data must still be corrected separately on the iPhone. Version labels alone are excluded from day-export change detection, so migration does not falsely mark an otherwise unchanged export as changed; actual content/revision changes still do.

Copies of meals keep their original version. Planned meals freeze the definition saved in the plan when marked eaten, so a late old plan may receive a higher version number than a newer working definition. Numbers follow first preservation order, not consumption dates. Inbox completion and quick-add recipe buttons also freeze the used definition. A nested child is archived when it is actually consumed through its parent, not merely when added as a recipe ingredient. Duplicating a recipe starts a new independent history.

### Migration and backups

On startup, existing diary recipe snapshots are recovered into `recipe_versions` and given version references. Only states actually present in those snapshots are recoverable; missing/deleted/overwritten historical content cannot be inferred from today's recipe. The migration does not recalculate nutrients, change amounts/times/revisions, rewrite original files or change Health samples. Per-entry capture metadata and ingredient ordering remain intact.

Full ZIP backups now contain the version table. Restore them with v1.50.0 or newer. Older v1 ZIPs without that table are supported and recover available versions from real meal snapshots during restore. The usual backup replacement semantics still apply; parallel datasets are not merged. Saved history also works in a full offline laptop installation.

## API

All endpoints use existing authentication.

- Recipe list/detail responses add `recipe_version` and `version_info: {version, frozen}`. A draft version is provisional until first use; unconsumed edits do not add archive rows.
- `GET /recipes/{id}/versions` returns `recipe_id`, `current` and descending `versions` summaries (number, first-preserved timestamp, name, servings, ingredient count).
- `GET /recipes/{id}/versions/{version}` returns the immutable whole-recipe snapshot, including raw ingredient/source snapshots and nutrients. There is no write/delete endpoint for an individual archive.
- `POST /recipes/{id}/intake` accepts optional positive integer `version`. Omit it to use/freeze the latest saved working definition; pass a number only for an existing frozen version. Unknown versions return 404. Amount/unit/timestamp/UUID rules are unchanged. Omitting `version` preserves existing idempotency fingerprints for older clients.
- `POST /recipes/{parent}/ingredients/recipe` also accepts `version` for the child recipe; cycles/depth checks remain. The child snapshot remains independent of future child edits.
- Recipe entries add `recipe_version` at the top level, in their source and in `recipe_snapshot`. Copies retain the reference; explicit corrections can reassign it while retaining earlier archives.

Example: log one portion of frozen v1:

```json
{
  "id": "967ea4f0-ebd1-45f1-b7d7-f0b58a3d9465",
  "timestamp": "2026-12-13T12:30:00+01:00",
  "unit": "portion",
  "amount": 1,
  "version": 1
}
```

Archives and diary writes share one transaction. Content fingerprints distinguish full nutritional definitions and ignore operational metadata; recipe identity and archive numbers are preserved in backups. Restore validates archive IDs, version numbers and fingerprints. Frozen views/logging do not query today's external food databases.

## Deutsch

Rezepte und Getränke behalten dieselbe ID und denselben Namen. Es gibt weiterhin nur einen Eintrag in der Rezeptliste und daneben einen linearen Versionsverlauf.

- Vor der ersten Verwendung ist es **Entwurf v1**. Die erste gebuchte Mahlzeit schreibt Zutaten, Quellenstände, Mengen, Nährwerte, Portionen, fertiges Gewicht/Volumen, Zusätze und Notizen unveränderlich fest.
- Unveränderte weitere Mahlzeiten verwenden dieselbe Version. Spätere Änderungen an Zutaten oder Rezeptfeldern werden zum nächsten Entwurf; mehrere Änderungen vor dessen erster Verwendung gehören zu diesem Entwurf. Auch eine bewusste Rückkehr zu älterem Inhalt erhält nach einer bereits verwendeten aktuellen Version eine neue Nummer.
- **Versionsverlauf → Version ansehen** zeigt einen Stand schreibgeschützt. Versionen sind außerdem in Tagesliste, Tagebuch und Eintragsdetails sichtbar; die Details öffnen den zugehörigen Stand direkt.
- Unter **Verwendete Version** beim Rezeptessen oder bei verschachtelten Rezeptzutaten lassen sich ältere festgeschriebene Stände auswählen. Deren eigene Portionen, Zutaten und Gewichte gelten auch dann, wenn der heutige Arbeitsstand anders oder unvollständig ist. Der aktuelle Arbeitsstand wird dadurch nicht ersetzt.
- **Nur für zukünftige Einträge speichern** erhält alte Mahlzeiten. Ausdrückliche rückwirkende Rezept-/Lebensmittelkorrekturen behalten alte Archive und ordnen betroffene Mahlzeiten korrigierten Versionsständen zu. Health-Daten auf dem iPhone werden nicht automatisch korrigiert; laufende Exporte bleiben geschützt.
- Mahlzeitenkopien behalten ihre Version. Essenspläne bewahren ihren geplanten Rezeptstand und schreiben ihn beim Eintragen als gegessen fest. Nummern folgen der erstmaligen Aufbewahrung, nicht dem Verzehrdatum. Duplizierte Rezepte beginnen einen eigenen Verlauf.
- Bestehende Historie wird aus tatsächlich vorhandenen Mahlzeitensnapshots übernommen, ohne Nährwerte, Mengen, Zeiten, Revisionen oder Originaldateien zu verändern. Reine Versionskennzeichnungen markieren Health-Tagesexporte nicht als geändert.
- ZIP-Sicherungen enthalten die neue Tabelle; zum Wiederherstellen Version 1.50.0 oder neuer verwenden. Ältere Sicherungen bleiben lesbar und rekonstruieren verfügbare Historie aus ihren echten Snapshots. Die lokale Offline-Installation unterstützt den Verlauf ebenfalls.

Änderungen vor der ersten Verwendung werden nicht einzeln archiviert. Fehlende frühere Zustände werden nicht geraten. Die bisherigen Regeln für unbekannte Nährwerte und die bewusste Null-Annahme bleiben erhalten.
