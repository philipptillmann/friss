# Complete recipe + consumed amount from JSON · v1.53.0

## English

Under **Meals → Import recipe and intake from JSON**, paste or upload one JSON object. **Save recipe and log intake** saves the complete editable recipe, its ingredient rows and **one recipe diary entry** together. Ingredients do not separately contribute to the diary. Template insert/copy and a downloadable example are available in the app.

```json
{
  "recipe": {
    "name": "My recipe",
    "servings": 4,
    "finished_weight_g": 800,
    "notes": "Preparation notes",
    "ingredients": [
      {"bls_name": "EXACT BLS NAME 1", "grams": 600},
      {"bls_name": "EXACT BLS NAME 2", "grams": 200}
    ]
  },
  "intake": {
    "timestamp": "2027-01-01T12:30:00+01:00",
    "amount": 1,
    "unit": "portion"
  }
}
```

Replace placeholder names, amounts, recipe size and date/time with your actual data. With four portions and a finished weight of 800 g, **1 portion**, **0.25 fraction** and **200 g** log the same share. Nutrients come from the full BLS ingredient amounts scaled by that share; cooking losses are not inferred.

### Recipe metadata

- Required: `name`, positive total `servings`, and `ingredients` (1–100).
- Ingredient: positive numeric `grams`, **exactly one** of `bls_name` or `bls_code`, and optional `notes`. Names match the installed German or English BLS record, allowing case/Unicode/outer-whitespace normalization only. Use actual codes from `GET /bls/search`, never invented codes. Names are not keyword searches or synonyms.
- Optional: `finished_weight_g`, `notes`, `category` (`food` default or `drink`), `finished_volume_ml`, `added_water_ml`, `added_caffeine_mg`, `added_ethanol_g`, `alcohol_abv`. Added quantities apply to the **whole recipe**; do not double-count ingredient values. Final ABV requires `category: "drink"` and total volume and cannot be combined with additional ethanol grams.
- Optional top-level `original_message` preserves the description supplied to the model.

`finished_weight_g` means the weight of the **whole finished recipe**, not one portion or the sum of raw ingredient weights. Omit it if unknown. Portions/fractions still work without it. Ingredient BLS quantities are always grams; no ml/g conversion is assumed. The intake timestamp also serves as the ingredient capture timestamp.

### Consumed amount and time

`intake` requires `timestamp` (ISO 8601 with timezone) and a positive numeric `amount`. `unit` defaults to `portion` and supports:

| Unit | Share of the complete recipe |
| --- | --- |
| `portion` | amount ÷ recipe.servings |
| `fraction` | amount, greater than 0 and at most 1 |
| `g` | amount ÷ recipe.finished_weight_g; weight required |
| `ml` | amount ÷ recipe.finished_volume_ml; volume required |

Optional `finished_at` records the last sip for a drink. It needs a timezone and must be at/after `timestamp`; the next day's date handles drinking across midnight. Existing drinking-speed/BAC behavior applies to calculated drink intake.

### Unresolved ingredients and versions

Unknown names/codes or ambiguous names are retained as recipe ingredients marked **!** with their gram amounts. The recipe is saved, and the diary receives a **pending recipe entry**, also marked **!**. It contributes no calories, macros, water, caffeine or alcohol until completed; missing-as-zero does not guess an unknown identity.

Open the recipe via the import result or the logged entry's **Open saved recipe** button. Correct ingredient matches/amounts, then use **Save and correct previously logged entries**. This calculates the existing intake with its original amount/time. Saving for future entries alone intentionally leaves old pending intake unchanged. The original imported version remains archived; correction assigns a new frozen version. The first logged recipe use, including a pending captured definition, preserves its complete snapshot.

### Retry, undo and backups

The server generates all recipe, ingredient and intake IDs. Identical request content replays its saved result, even after later edits/deletions; it does not overwrite or recreate those records. Changing any content, including timestamp, creates a **new recipe and intake**, rather than merging recipes by name. To eat an existing recipe again, use the normal recipe intake workflow or `POST /recipes/{id}/intake`.

Use **Undo import** in the result or **Import history and undo** under Meals to remove a false import after reviewing the preview. An unchanged, unused recipe can be removed with its intake; modified/reused recipes are kept. [Undo details and API](IMPORT_UNDO.md). Undone requests return 409 on replay. Existing ZIP backups include records, snapshots, receipts and original JSON; original/audit files and version archives remain after removal.

### API

`POST /bls/recipe-intake-import` accepts the same JSON, authenticated with the normal session or `Authorization: Bearer YOUR_FRISS_API_KEY` and `Content-Type: application/json`.

HTTP 201 returns `id` (import batch), `recipe_id`, `entry_id`, `timestamp`, `name`, `intake_status`, `recipe_version`, ingredient count, `unresolved` and `pending`. It describes the original import outcome; GET the recipe/entry for its current later state. No model-generated nutrients or UUIDs are accepted. A structurally valid but unmatched reference is retained for review; malformed fields, incompatible gram/ml intake bases, duplicate JSON keys or overflowing calculations reject the whole operation with 422. JSON over 256 KiB returns 413; invalid authentication returns 401. The database transaction includes recipe, ingredient rows, version snapshot, intake and retry receipt.

The existing `/bls/recipes` creates a saved recipe **without** intake; `/bls/name-import` creates individual name-based diary entries. Both remain available.

## Deutsch

Unter **Mahlzeiten → Rezept und Verzehr als JSON importieren** das JSON oben einfügen oder hochladen. **Rezept speichern und Verzehr eintragen** legt das bearbeitbare Rezept, seine Zutaten und genau einen Rezeptverzehr gemeinsam an. Die Zutaten werden nicht noch einmal als einzelne Mahlzeiten gezählt.

`recipe.servings` ist die Gesamtzahl der Portionen. `finished_weight_g` ist das gesamte fertige Rezeptgewicht; bei unbekanntem Gewicht weglassen. Die Zutatenmengen gelten für das ganze Rezept. `intake.amount` und `unit` bestimmen nur die gegessene Menge: Bei 4 Portionen und 800 g fertigem Gewicht sind **1 portion**, **0.25 fraction** oder **200 g** gleichwertig. Gramm benötigen fertiges Gesamtgewicht, ml fertiges Gesamtvolumen. Portionen/Anteile funktionieren ohne Gesamtgewicht.

Pro Zutat entweder den exakten deutschen/englischen **`bls_name`** oder einen echten **`bls_code`** angeben, jeweils mit Gramm und optionalen Notizen. Exakte Namen sind keine Suchbegriffe; keine Codes erfinden. `intake.timestamp` braucht eine Zeitzone. Bei Getränken kann `finished_at` den letzten Schluck am selben oder nächsten Tag angeben. Rezeptnotizen, Kategorie, Gesamtvolumen, zusätzliche Wasser-/Koffein-/Alkoholmengen und finaler Alkoholgehalt entsprechen den normalen Rezeptregeln.

Unklare oder mehrdeutige BLS-Zuordnungen werden mit **!** gespeichert. Auch der Rezeptverzehr bleibt dann mit **!** offen und liefert keine geratenen Nährwerte. Über das Ergebnis oder die Eintragsdetails das Rezept öffnen, Zutaten korrigieren und **Speichern und bisherige Einträge korrigieren** verwenden. Der schon erfasste Verzehr behält Menge und Zeit; seine korrigierte Version wird festgeschrieben, während das Original archiviert bleibt. Nur für zukünftige Einträge speichern verändert den offenen alten Verzehr nicht.

Identische Anfragen erzeugen keine Duplikate und überschreiben keine späteren Änderungen. Geänderte JSON-Inhalte erzeugen ein neues Rezept plus Verzehr; für erneuten Verzehr eines vorhandenen Rezepts die normale Rezeptfunktion verwenden. **Import rückgängig machen** bzw. **Importverlauf und Rückgängig** bietet eine Vorschau vor dem Entfernen. Bearbeitete/weiterverwendete Rezepte bleiben erhalten; rückgängig gemachte Importe werden bei Wiederholung nicht neu angelegt. [Details](IMPORT_UNDO.md). API und Mengenregeln oben gelten in beiden Sprachen unverändert.
