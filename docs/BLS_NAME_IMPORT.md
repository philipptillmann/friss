# Direct BLS-name JSON import · v1.52.0

**Complete recipe + intake / Vollständiges Rezept mit Verzehr (v1.53.0):** [Combined JSON guide](RECIPE_INTAKE_IMPORT.md). **Undo / Rückgängig:** [Import history and removal](IMPORT_UNDO.md).

## English

Under **Meals**, open **Import exact BLS names from JSON**. Paste JSON or upload a `.json` file, then press **Import directly**. **Insert template**, **Copy template** and a downloadable example are available in the same section. Insert/copy uses the current time; replace the placeholder names with actual names from your installed BLS data and adjust times/amounts.

Each entry contains exactly three fields:

```json
{
  "entries": [
    {
      "timestamp": "2027-01-01T12:30:00+01:00",
      "grams": 150,
      "bls_name": "EXACT BLS NAME 1"
    },
    {
      "timestamp": "2027-01-01T18:45:00+01:00",
      "grams": 2,
      "bls_name": "EXACT BLS NAME 2"
    }
  ]
}
```

- `timestamp`: the consumption time for this individual entry, ISO 8601 with timezone (`Z` or an offset such as `+01:00`). Entries can have different dates/times. The original JSON is archived; equivalent UTC representations may serialize as `Z`.
- `grams`: a positive JSON number, in grams. No quoted numbers, ml, density assumptions or separate unit field.
- `bls_name`: an exact German **or** English name in the installed BLS database. No code, UUID, nutrients, title or schema identifier is needed.

Matching only ignores case, surrounding whitespace and equivalent Unicode character encodings. It does **not** remove accents/umlauts, change punctuation, rearrange words, use synonyms or choose a partial/fuzzy result. A unique name match is saved immediately using that food's canonical names, source snapshot and BLS nutrients scaled to the gram amount. Missing source nutrients remain unknown under the existing missing-value policy.

An unknown name or a name shared by multiple BLS foods is **also saved**, with its original name/time/amount and status **needs review**, no nutrients and a red **!** beside the BLS tag. The warning appears in Meals, Journal, daily audit and details. It remains unresolved even when missing nutrients are treated as zero. Tap **!**, open the entry's correction action and select the intended BLS food. Amount/time are prefilled; correcting identity without changing time preserves the exact imported instant, including submillisecond precision. The warning disappears once a valid BLS food is assigned.

All rows in a structurally valid batch are saved together, including unresolved names. Invalid JSON, duplicate keys, missing timezone, invalid amount or unexpected fields reject the **whole batch**, before any diary entry is saved. The import directly creates consumed diary entries, not a saved recipe; it does not automatically write to Apple Health. Unresolved entries do not contribute nutrients or qualify for Health export. Original input/files and import receipts are covered by existing ZIP backups.

After import, Meals selects the first entry's local day. Use **Journal** to see a batch spanning several days. The result list links to every imported entry. Repeating the same unchanged batch avoids duplicates and does not undo later corrections/deletions. Retrying after a network error retains the same request; a changed entry order, amount, name or time is a new batch and can create additional entries. Use normal editing/deletion to correct an earlier batch. Retrying does not rematch unknown names after a BLS update; explicitly resolve their saved entries instead.

Limit: 1–100 entries and 256 KiB UTF-8 JSON. This is separate from the existing review-based `friss-meal-v1` importer and the BLS-code recipe API.

## Deutsch

Unter **Mahlzeiten → BLS-Namen direkt als JSON importieren** das JSON einfügen oder eine Datei hochladen und **Direkt importieren** drücken. Vorlagen lassen sich einfügen, kopieren oder herunterladen. Die Platzhalter durch echte Namen aus deinem installierten BLS-Bestand ersetzen und Zeitpunkt/Gramm anpassen. Das Format oben bleibt in beiden Sprachen gleich.

Je Eintrag gibt es nur **`timestamp`**, **`grams`** und **`bls_name`**. Jeder Zeitpunkt braucht eine Zeitzone; verschiedene Tage sind in einem Import erlaubt. Mengen sind positive Zahlen in Gramm. Es werden weder Nährwertlisten noch BLS-Codes, IDs oder eine Rezeptüberschrift benötigt.

Ein eindeutiger exakter deutscher oder englischer Name wird direkt gespeichert und mit BLS-Nährwerten berechnet. Groß-/Kleinschreibung, äußere Leerzeichen und gleichwertige Unicode-Schreibweisen werden toleriert; Teilwörter, Synonyme, abweichende Umlaute oder Satzzeichen werden nicht geraten.

Nicht gefundene oder mehrdeutige Namen bleiben mit Uhrzeit und Menge als **nachzubearbeitender Eintrag** erhalten. Neben dem BLS-Tag steht ein rotes **!** in Mahlzeiten, Tagebuch, Tagesprüfung und Details. Bis zur Zuordnung entstehen keine Nährwerte, auch nicht durch die Nullannahme-Einstellung. **!** antippen, Nachbearbeiten öffnen und das richtige BLS-Lebensmittel auswählen. Menge und Zeit sind vorbelegt; ohne bewusste Zeitänderung bleibt der genaue ursprüngliche Zeitpunkt erhalten. Nach erfolgreicher Zuordnung verschwindet das Zeichen.

Ein strukturell gültiger Import speichert alle Zeilen gemeinsam. Ungültiges JSON, doppelte Schlüssel, ungültige Mengen, fehlende Zeitzone oder zusätzliche Felder lehnen den gesamten Import ab. Nach dem Speichern zeigt Mahlzeiten den Tag des ersten Eintrags; über **Tagebuch** sind alle Tage erreichbar. Verzehr wird direkt im Tagebuch angelegt, kein Rezept und kein automatischer Health-Export. Originale und Belege bleiben in ZIP-Sicherungen enthalten.

Identische Wiederholungen erzeugen keine Duplikate und überschreiben keine späteren Korrekturen/Löschungen. Nach Netzwerkfehler unverändert erneut senden. Geänderte Namen, Reihenfolge, Mengen oder Zeiten bilden einen neuen Import. Bereits importierte unklare Namen nach einem BLS-Update gezielt nachbearbeiten; eine Wiederholung ordnet sie nicht neu zu. Maximal 100 Zeilen und 256 KiB.

## API

`POST /bls/name-import` accepts exactly the JSON body above, using the existing browser session or:

```http
Authorization: Bearer YOUR_FRISS_API_KEY
Content-Type: application/json
```

HTTP 201 returns `id`, `kind: "bls_name_import"`, `status: "completed"`, `count`, `matched`, `unmatched`, `needs_review`, `first_timestamp`, `entry_ids` and per-entry results (`id`, `timestamp`, `grams`, `bls_name`, `bls_code`, `match_status`, `status`). `match_status` is `matched`, `not_found` or `ambiguous`. A name can match while source nutrients still need review, so `unmatched` and `needs_review` are distinct counts. IDs are generated server-side.

The completed response is replayed for identical normalized request content, even if an entry or food was subsequently deleted. It describes the original import outcome; GET each entry to obtain its current corrected state. Unknown/ambiguous names are successful saved entries (201); input validation errors are 422, oversized requests 413 and invalid authentication 401. Finite positive quantities that would overflow nutrition calculations are rejected without a partial batch.
