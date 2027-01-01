## 1.53.0 — Complete recipe/intake JSON and import undo

- Add Meals paste/upload and authenticated `POST /bls/recipe-intake-import` for complete recipe metadata/ingredients plus consumed amount/time. Atomically save the editable recipe, ingredient rows, one scaled diary entry, version snapshot and retry receipt. Support portions/fractions/grams/ml, drink additions and finish time; no ingredient double counting.
- Accept exact bilingual BLS names or real codes. Retain unknown/ambiguous ingredients and pending recipe intake with ! and no guessed nutrients; use ingredient correction followed by explicit historical recipe amendment. Preserve original pending versions and original amount/time.
- Add immediate Undo import, paginated import history, preview/confirmation and authenticated `/imports` undo APIs for completed entry batches. Remove only batch-owned entries; retain edited/reused recipe definitions and unrelated later records. Remove unchanged unused definitions/ingredients/linked buttons together.
- Guard stale previews, ownership and active Health claims; warn about exported Health values, keep originals/audits/versions and block replay of undone imports across existing writers. Existing backups carry receipts/audits without new tables.
- Add templates, EN/DE manuals and API guides, backend/UI/browser regressions and versioned assets.

## 1.52.0 — Direct diary JSON by exact BLS names

- Add Meals paste/upload import with only timestamp, grams and BLS name per entry; include current-time insert/copy and downloadable JSON template.
- Authenticated `POST /bls/name-import` matches unique exact installed German/English names with Unicode/case/surrounding whitespace normalization; no partial, synonym or fuzzy guesses. Calculate matched entries from BLS; retain unknown/ambiguous entries without nutrients and with times/amounts intact.
- Show a red ! next to the BLS source tag in Meals, Journal, daily audit and details. Existing correction flow clears the warning after selecting a valid BLS food; preserve exact imported instants when correcting identity without a time edit. Zero-fill cannot resolve unknown identity.
- Validate/write batches atomically, archive original JSON, replay completed retries without undoing corrections/deletions, and retain data/receipts through existing ZIP backups. Guard stale uploads/session responses, double submits and confirmed-save refresh failures. Existing import/recipe APIs remain compatible.
- Add backend/UI/browser regressions and English/German documentation.

## 1.51.0 — BLS saved-recipe API for AI Shortcuts

- Pair existing `GET /bls/search` with authenticated `POST /bls/recipes` to create saved recipes/drinks from BLS codes and positive grams, not AI nutrient estimates.
- Validate all codes and optional exact German/English names before writes; preserve original message, timestamp and notes. Calculate canonical ingredient names/nutrients through normal BLS processing and integrate ordinary recipe editing, portions and version snapshots.
- Generate recipe/ingredient IDs server-side and persist request receipts transactionally. Identical retries reuse the recipe without undoing edits; deleted recipes remain deleted. Add receipt table and backward-compatible ZIP backup/restore support.
- Provide complete English/German guide, two model prompts, Shortcut actions and request examples; retain direct `/bls/meals` diary APIs.

## 1.50.3 — All BLS substring matches are reachable

- Keep substring matching across normalized German/English names and expose the total match count in shared food/recipe capture.
- Add **Show more BLS results** to load every ranked match in bounded pages, including long names hidden after the first 15 results. Late remote responses retain loaded pages; query/navigation/logout changes discard stale responses.
- Preserve favorites, suggested amounts, explicit synonyms and query-bound learned selections on later pages. Other sources cannot suppress the initial BLS page.
- Add authenticated `GET /search/bls` with signed selection tokens and pagination metadata; `/foods` and `/bls/search` accept optional `offset`, with totals/next offset in `/bls/search`. Existing default response shapes remain compatible with additive metadata.
- Add API/browser regressions and English/German documentation.

## 1.50.2 — Delete recipes and drinks

- Add confirmed Delete recipe / Delete drink actions in the shared editors and authenticated `DELETE /recipes/{id}`.
- Atomically remove the working definition, its ingredient rows and linked quick-add buttons/images. Retain logged meals, Health states, immutable archives, nested/plan snapshots and original files.
- Reset the editor, invalidate pending search results and refresh selectors/settings. Existing plans retain a saved-recipe option for editing after deletion; backups retain deleted definitions’ archived history.
- Add lifecycle, backup and confirmation/failure/session regressions; document German/English workflows.

## 1.50.1 — Faster save refresh

- Use indexed recipe ingredient, selected-day and alcohol reads instead of repeatedly decoding the entire diary; reuse recipe-list connections and stream recent-food iteration.
- Add compatible `GET /recipes?include_raw=false` for smaller dashboard/planning responses and gzip compression for bulk JSON reads, leaving photos/ZIPs unchanged.
- Start independent dashboard refresh requests together and discard outdated responses after newer refreshes, day changes or sign-out. Persistence acknowledgement/retry behavior stays intact.
- Preserve microsecond/UTC-offset filtering, full historical BAC, recipe version snapshots and Health states. Add performance regressions, synthetic benchmark and English/German guidance.

## 1.50.0 — Immutable recipe versions

- Freeze complete recipe/drink content on first meal use, including nested snapshots. Later field/ingredient changes form a new draft under the same ID; repeated unchanged uses share the frozen version. Deliberate content reverts receive a new version after the current one was used.
- Add read-only version history with ingredients and whole-recipe nutrients, version labels in diary/Journal/details, and a selector for logging an older frozen version. Copies preserve version references; plans and inbox capture the definition actually used.
- Preserve old archives during explicit recipe/manual-food corrections while assigning corrected versions to affected meals. Recover legacy versions from actual existing meal snapshots without changing nutrient values, revisions, timestamps or prepared Health fingerprints.
- Include recipe_versions in ZIP backups; older archives recover history from existing snapshots. German/English UI, docs and lifecycle regression tests included.

## 1.49.0 — Optional bakery foods page

- Add an initially disabled Settings toggle and a dedicated Bakeries / Bäckereien page for managing published bakery nutrition separately from ordinary manual foods.
- Browse the public Moss bread/roll catalogue; import a chosen product after verifying its HTML per-100-g heading, review/edit and explicitly save. Preserve source URL, bakery, retrieval date, original nutrient values, ingredients and allergen text. Salt converts to sodium; missing data stays unknown. Other bakeries can be entered manually with source links.
- Reuse saved foods in meals, recipes, favorites and normal food search, with a bakery badge and bakery-name search. Retain the existing future-only / correct-history save options. Turning the page off keeps saved foods usable. Existing ZIP backups include settings and foods; no new database table.
- Bound outbound requests to supported Moss endpoints, validate redirects and response limits, and guard against stale imports/navigation/logout. German/English UI and documentation included.

## 1.48.0 — Search the complete diary

- Add Journal / Tagebuch navigation to browse and search entries across all dates, newest first, with source tags, timestamps, quantity, calories and Health/processing status.
- Paginate the whole local diary through authenticated `GET /journal/entries`; search names, descriptions, notes, original AI messages and barcodes, including entries beyond the daily list’s 1,000-row limit. Recipe-definition ingredients are excluded.
- Keep search/page when returning from entry details; reflect edits and deletions. German/English labels, safe text rendering, stale-response/logout handling and documentation included. No database migration or online service is required.

## 1.47.1 — Recover text-only OCR results

- #95: Explain why recognized label text could not produce nutrients, including missing reference amounts, conflicting columns, unreadable units and bound values.
- Add editable recognized text and a reprocess button/API so a confirmed 100-g/ml or serving basis and corrected OCR text can be applied without uploading another photo. Preserve name/barcodes/editor, keep drafts read-only until save and reject stale responses.
- Prefer explicit kcal across separate energy lines instead of treating kJ/kcal as conflicting nutrients. Add the user's exact German OCR regression and end-to-end retry coverage.

## 1.47.0 — Own-food barcodes and label OCR workflow

- #94: Store unique barcode lists on manual foods; normal barcode capture prefers their snapshot over Open Food Facts in meals/recipe ingredients, with local lookup feedback and correct g/ml basis. Explicit Barcode → BLS stays separate; old snapshots and OFF refresh retain their source.
- Add typed/photo barcode capture in Manual and retain barcode/name during label OCR. Editing an existing food stays in that editor; collisions are rejected, links survive old-client updates and backups.
- Extend label recognition for vitamins/minerals and allow an explicitly confirmed serving reference (e.g. 6 g per tablet or 100 ml), normalized to 100 g/ml without inferred weights/density. Preview remains review-only; ambiguous/conflicting columns stay blank.
- Document German/English workflow/API and add regression tests for priority, snapshots, units, uniqueness and OCR reference conversion.

## 1.46.1 — Import OFF vitamins and minerals

- #93: Extend Open Food Facts mapping to supported micronutrients, unsaturated fats, cholesterol and food water. Correct the omission reported for supplement 4316268448871.
- Read normalized per-100g gram values, convert small nutrient masses to mg/µg without reapplying label-input units, and select folate variants without double counting. Preserve missing/zero data and existing amount scaling.
- Share interpretation between processing and source completeness; version new OFF snapshots so old entries/Health history stay unchanged until explicit refresh. New barcode entries and refresh use the expanded mapping.
- Add the real product response fixture, unit/scaling/legacy/recipe regression coverage and bilingual instructions.

## 1.46.0 — Open Food Facts warning and refresh

- #92: Mark missing/all-zero original OFF nutrition with a red exclamation beside source labels in meal/ingredient lists, details and daily audit; distinguish true positive nutrients from rounded/assumed zeros and metadata scores.
- Confirm refresh from the warning, or use a details refresh button for any direct OFF entry. Fetch product again and recalculate only that entry while retaining amount/time, originals/photos and Health provenance.
- Archive changed revisions; leave saved values unchanged on remote errors, reject concurrent changes/active exports, and preserve logged recipe snapshots. Document English/German behavior and API.

## 1.45.0 — Rezepte als Zutaten

- #91: Lebensmittel-/Getränkerezepte als Zutaten anderer Rezepte über Suche oder Rezeptauswahl hinzufügen; Portionen/Anteile ohne Gewicht, Gramm/ml mit fertigem Gewicht/Volumen unterstützen.
- Unterrezept-Momentaufnahmen erhalten, direkte/indirekte Selbstverweise und mehr als acht Stufen ablehnen. Zutaten bleiben außerhalb von Tagebuch und Health; vorhandene Detailansicht bearbeitet ihre Menge.
- Wasser, Koffein und Alkohol anteilig übernehmen; Einkaufsliste rekursiv auf Lebensmittel auflösen und explizite manuelle Lebensmittelkorrekturen durch verschachtelte Momentaufnahmen führen.
- Authentifizierte, wiederholungssichere Zutaten-API und zweisprachige Dokumentation ergänzen. Bestehende Backups enthalten alle Daten ohne Schemaänderung.

## 1.44.0 — Barcode → BLS

- #77: Add explicit Barcode → BLS capture for diary meals and recipe/drink ingredients, using the existing camera/photo scanner or manual barcode input.
- Prompt to select and persist a BLS link when unknown; reuse linked BLS nutrition directly without Open Food Facts. Allow confirmed replacement/removal for future entries while preserving old entries and recipe snapshots.
- Add authenticated, versioned barcode-link APIs; reject missing/stale links before entry creation, preserve barcode provenance, and include links in backups with legacy archive compatibility.
- Document the new flow/API in English and German and update manuals.

## 1.43.0 — Unfinished text/photo inbox

- #90: Add a dedicated de/en Inbox page for timestamped text, pictures or both, sorted by capture time and separate from diary/nutrient/Health totals.
- Add authenticated capture/list/detail/delete/photo APIs for Shortcuts, server-generated IDs, identical-request retries, immutable originals and safe repeated image uploads.
- Continue a draft by choosing a BLS/manual/OFF food or saved recipe and amount/time; explicitly complete once into the diary, retaining provenance and copied photos. Failed resolution leaves the draft pending.
- Include inbox data in ZIP backups, restore earlier archives with an empty inbox, and document browser and Shortcut workflows in both languages.

## 1.42.0 — Meal planning, fridge inventory and shopping

- #89: Add planned food/drink recipe meals, date ranges, preparation flags, recipe notes and immutable planning snapshots. Explicitly mark eaten at an actual timestamp to create one diary entry; retry-safe and excluded from nutrition/Health until then.
- Add editable fridge inventory with source-linked foods, quantities, units, dates and notes; shopping combines/scales planned ingredients and subtracts matching stock once per range. Manual shopping items and persistent purchased checks included.
- Independent planning/inventory Settings switches hide/disable each feature while preserving its records; shopping remains usable. Stock changes remain manual.
- Include planning data in backups, accept older backups with an empty planning collection, and document de/en workflows and APIs.

## Documentation — 7 November 2026

- #88: Add matching English and German user manuals for v1.41.0, with all nine pages, everyday workflows, imports/APIs, data completeness, history corrections, Health export, backups and server operation.
- Link the manuals prominently from README and identify older instructions as historical. Documentation only; application version remains 1.41.0.

## 1.41.0 — BLS-Mahlzeiten-API für KI und Kurzbefehle

- #87: Kompakte authentifizierte BLS-Suche unter GET /bls/search ergänzen, mit deutschen/englischen Namen, echten Codes, Synonymen und persönlicher Sortierung.
- POST /bls/meals akzeptiert BLS-Codes und Grammengen und berechnet Nährwerte auf dem Server. POST /bls/meals/preview zeigt dieselbe Berechnung ohne Speicherung.
- Bestehende atomare Importverarbeitung nutzen: Originaldaten, gemeinsame Metadaten, serverseitige IDs und sichere identische Wiederholungen. Ungültige Codes/Mengen/Zeitzonen vor dem Schreiben ablehnen.
- Kurzbefehl-Ablauf, Beispielanfragen und KI-Nachricht dokumentieren; bestehende Nährwert-Import-API erhalten.

## 1.40.1 — BLS-Suche nach Wortbestandteilen verbessern

- #86: Kurze passende Namen wie Speisesalz bei der Suche nach Salz vor langen Treffern mit gleichem Wortanfang anzeigen, bevor die Ergebnisliste begrenzt wird.
- Dieselbe Relevanz in der BLS- und der gemeinsamen Suche verwenden. Persönliche Suchzuordnungen und angelegte Synonyme behalten Vorrang.
- Regressionstests für viele konkurrierende Wortanfänge, deutsche/englische Wortbestandteile, exakte Treffer und gelernte Auswahl ergänzen.

## 1.40.0 — Nährwert-Tagesprüfung für den Computer

- #85: Unter Statistik zwischen Verlauf und Tagesprüfung wechseln. Einzelne Tage mit Pfeilen, Datumswahl und Heute-Button durchsuchen.
- Einträge als Zeilen und sämtliche erfassten Nährwerte als Spalten darstellen; Quellen-Tags, Details-Links, feste Überschriften/Namen und breite Scrolltabelle ergänzen.
- Bekannte Nullwerte, fehlende Werte, Nachweisgrenzen, ungeprüfte/abweichende Einheiten und Null-Annahmen unterscheiden. Bekannte Summen und Lückenanzahlen pro Spalte anzeigen.
- Quelldatenlücken unabhängig von der Null-Annahme-Einstellung erhalten; Zeitzone/Sommerzeit und Ausschluss von Rezeptzutaten berücksichtigen. Keine Datenänderungen.

## 1.39.0 — Manuelle Zutaten rückwirkend korrigieren

- #84: Bei gespeicherten manuellen Zutaten dieselben Optionen wie bei Rezepten/Getränken anbieten: nur zukünftig speichern oder bisherige Verwendungen korrigieren.
- Direkte Einträge, Rezeptzutaten und betroffene alte Rezeptportionen gemeinsam aktualisieren. Alte Rezeptmomentaufnahmen behalten andere Zutaten und ihre damaligen Rezeptparameter.
- Mengen, Zeiten, Trinkdauer, Originale und Health-Exportpakete erhalten; frühere Revisionen archivieren. Einheitenkonflikte und laufende Exporte verhindern die gesamte Korrektur.

## 1.38.0 — Salzmenge unter Natrium anzeigen

- #83: Nicht editierbare Salzmenge mit sichtbarer Natrium-Umrechnung im Zutateneditor, auf Home und in Eintragsdetails anzeigen. Aktualisiert sich bei Natrium-/Einheitenänderungen; fehlende Werte bleiben unbekannt.
- Salz bleibt eine reine Anzeige und wird nicht zusätzlich gespeichert, summiert oder nach Health exportiert.

## 1.37.1 — Vorhandenes Nährwertetikett hochladen

- #82: Neben Fotografieren eine eigene Bildauswahl ohne erzwungene Kamera anbieten. Beide Wege verwenden dieselbe OCR-Vorschau, Prüfung und manuelle Speicherung.

## 1.37.0 — FDDB-Mobile-Links und Nährwerte pro 100 ml

- #81: Neue `fddb.mobi/de/…html`-Produktlinks samt mobiler Nährwertliste und Mineralstofftabellen unterstützen; bisherige `fddb.info`-Links bleiben gültig.
- Bezugsmenge 100 g/100 ml erkennen, speichern und bei eigenen Zutaten, gemeinsamer Suche, Rezepten, Favoriten und zuletzt verwendeten Mengen berücksichtigen. Keine automatische Dichteannahme.
- Salz gegebenenfalls zu Natrium umrechnen und „Chlor“ als Chlorid übernehmen. Originalwerte und Quellenbasis erhalten; Portionswerte nicht doppelt importieren.
- FDDB-Weiterleitungen auf erlaubte Produktseiten begrenzen. Live-Bitburger-Link und mobilen Import-/Verzehrablauf geprüft.

## 1.36.0 — BLS-Synonyme und Suchvorschläge verwalten

- #80: Einstellungen zum Anlegen, Bearbeiten und Löschen eigener Suchbegriffe mit explizitem BLS-Ziel und Suchsprache ergänzen.
- Eigene Synonyme funktionieren unabhängig vom BLS-Namen, auch beim Antippen von Wortanfängen, und stehen vor automatisch gelernten Vorschlägen.
- Gelernte Zuordnungen quellenübergreifend anzeigen, ohne doppelte Zählung gemeinsamer BLS-Klicks; einzelne Zuordnungen vergessen oder in ein eigenes BLS-Synonym umwandeln.
- Synonyme versioniert speichern und in ZIP-Backups sichern; ältere Sicherungen ohne Synonyme weiterhin unterstützen. Bereits gebuchte Nährwerte bleiben unverändert.

## 1.35.0 — Chefkoch-Rezeptimport

- #79: Chefkoch-Link auf der Rezeptseite laden, Titel/Portionen/Zutaten/Zubereitung vor dem Speichern bearbeiten und als neues Rezept übernehmen.
- Original-Zutatenangaben und Quellenlink erhalten; bekannte Gewichts-/Volumenmengen normalisieren, Stück-/Löffelmengen unbekannt lassen. Optionale BLS-Auswahl ohne automatische Fehlzuordnung.
- Gemeinsames Speichern von Rezept und Zutaten mit wiederholbarer Import-ID; anschließende Bearbeitung, Duplizieren, Migration und ZIP-Backup unterstützen die Herkunftsdaten.
- Rezeptimporte erscheinen nicht im Tagebuch oder Health; offene Zutaten vor dem Verzehr nachbearbeiten. Netzwerkzugriff auf Chefkoch begrenzen und Weiterleitungen prüfen.

## 1.34.0 — Nährwertreihenfolge und Quellen-Tags

- #78: Eintragsdetails verwenden dieselbe Reihenfolge wie Home: Kalorien und Makronährstoffe, zusätzlich erfasstes Trinkwasser, Koffein/Alkohol, danach weitere Nährstoffe.
- Gemeinsame Quellen-Tags in Suche und Mahlzeitenliste: BLS, Open Food Facts, eigene Zutaten, Rezepte und Getränke; KI-Import und nicht zugeordnete Einträge eindeutig ergänzen.
- Rezept-/Getränkequelle aus dem gespeicherten Rezeptstand bestimmen, auch wenn einzelne Zutaten BLS-Daten verwenden. Nährwerte und Berechnungen bleiben erhalten.

## 1.33.0 — Originalfotos zu KI-Mahlzeiten hochladen

- #76: Authentifizierter Datei-Upload über `PUT /entries/{id}/photos` für bis zu 20 Originalbilder (JPEG/PNG/WebP) pro Eintrag; identische Wiederholungen erzeugen keine Duplikate.
- KI-Mahlzeitantwort enthält zusätzlich `entry_id` und `photo_upload_url`. Kein neues Modellformat, keine Base64-Konvertierung erforderlich.
- Originalfotos in der Eintragsdetailseite anzeigen; Dateien unverändert erhalten und bei Eintrags-/Rezeptkopien und ZIP-Sicherungen berücksichtigen.
- Dateigröße und tatsächliches Bildformat prüfen; Kurzbefehl-Anleitung für Datei-Upload und HEIC-zu-JPEG-Konvertierung ergänzt.

## 1.32.1 — Kategorien auf Home benennen

- #70: Home zeigt „Nährwerte“, „Koffein / Alkohol“ und die bestätigte Überschrift „Mikronährstoffe“; Englisch entsprechend „Nutrition“, „Caffeine / alcohol“, „Micronutrients“.

## 1.32.0 — ZIP-/JSON-Datensicherung und Wiederherstellung

- Einstellungen: ZIP herunterladen, Sicherung prüfen und nach Bestätigung vollständig wiederherstellen.
- Versionierter JSON-Export aller Fachdaten inklusive effektiver BLS-Daten, Bildern, Originaldateien und Health-Exportstatus; Zugangsdaten und Sitzungen ausgeschlossen.
- Vor Wiederherstellung automatisches Sicherungs-ZIP unter `data/recovery`; Datenbanktransaktion, Dateitausch mit Fehler-Rollback, Größen-/Pfad-/Prüfsummenprüfung und temporärer Wartungsmodus.
- Anleitung zu Wiederherstellung auf anderem Server und Health-Status nach älteren Sicherungen ergänzt.

## 1.31.0 — Schnellwahl, Mengenbearbeitung und Produktsuche

- #74: Schnellwahl in Einstellungen mit „Nach vorne“ / „Nach hinten“ sortieren; Reihenfolge wird sofort gespeichert und für Getränke übernommen.
- #3: Rezeptzutaten und Tagebucheinträge öffnen dieselbe Detailseite mit Nährwerten und Mengenbearbeitung. Änderungen skalieren gespeicherte Werte und erhalten Rezept-Snapshots, Originale und Zeitpunkte. Bereits exportierte Werte werden als geändert erkennbar; Health bleibt separat zu korrigieren.
- #1: Letzte bekannte Produktmenge aus Tagebuch und Rezeptzutaten als Vorschlag für BLS, Open Food Facts und eigene Zutaten übernehmen. Explizite Favoritenmengen und bereits ausgefüllte Eingaben bleiben erhalten.
- #2: Open Food Facts verwendet den funktionierenden Search-a-licious-Suchdienst; bisherige Suche bleibt Ausweichweg. Duplo-Suche live geprüft. Markenlisten korrekt anzeigen.

## 1.30.0 — KI-Mahlzeiten mit einem API-Aufruf speichern

- `POST /json-import` übernimmt KI-Text oder Objekt mit Nährstoffsummen für die verzehrte Portion; Zeitpunkt und Originalnachricht stammen aus dem Kurzbefehl.
- Server erzeugt IDs und verhindert doppelte Einträge bei identischen Wiederholungen. Originale, Schätzkennzeichnung und Portionsmenge bleiben erhalten.
- Kein UUID-, Vorschau- oder Commit-Schritt im Kurzbefehl nötig. Bestehender Browser-/Legacy-Importer bleibt verfügbar.
- Dokumentation, deutsche Modellvorlage und geprüftes Anfragebeispiel ergänzt.

## 1.29.1 — Rezept- und Getränkeauswahl trennen

- Getrennte Erfassungswege „Rezept essen“ und „Getränk trinken“ zeigen ausschließlich die passende Kategorie.
- Auswahl über die gemeinsame Suche übernimmt dieselbe Kategorietrennung; Getränke erhalten einen eigenen rosafarbenen Such-Tag statt des gelben Rezept-Tags.
- Veraltete separate OFF-Suchoption aus der iPhone-Auswahl entfernen. Open Food Facts bleibt Teil der gemeinsamen Suche.

## 1.29.0 — Home beginnt mit Tageswerten

- Schnellwahl-Kachelbereich von Home entfernen; Getränke behalten ihre Schnellwahl.
- Links neben den Such- / Barcode-Symbolen einen kompakten Fortschritt zum Kalorienziel anzeigen, alternativ zum ersten gesetzten Makroziel.
- Verbleibende / überschrittene Menge, fehlende Ziele und unvollständige Werte berücksichtigen.

## 1.28.2 — Navigation und Überschriften

- Menüfolge: Home, Mahlzeiten, Getränke, Rezepte, Favoriten, Manuell, Statistik, Export, Einstellungen.
- Menü und Seite Eigene Zutaten in Manuell umbenennen; Health-Export heißt im Menü Export.
- Getränkeüberschrift verkürzen und die Rezeptverwaltung als „Rezepte auswählen / anlegen“ beschriften.

## 1.28.1 — Einheitliche Schnellwahl und Home-Symbole

- Home-Such- und Barcode-Symbole mittig ausrichten, dauerhaft dunkelgrün mit weißen Piktogrammen darstellen.
- Home und Getränke verwenden dasselbe Vierer-Raster mit randlosen quadratischen Bildkacheln.
- Getränke-Link „Schnellwahl anpassen“ und Überschrift an Home angleichen; Einrichtungshinweis nur bei leerer Schnellwahl zeigen.

## 1.28.0 — Gemeinsame Suche und Home-Verknüpfungen

- BLS, Open Food Facts, eigene Zutaten sowie Lebensmittel- und Getränkerezepte in einer Suchliste mit farbigen Quellen und Favoritensternen.
- Auswahl pro Suchbegriff und Sprache lernen, einschließlich eigener Daten und OFF-Produkte; bisherige BLS-Präferenzen erhalten.
- Lokale Treffer sofort, externe Produkte nach Schreibpause; lokale Suche bleibt bei OFF-Ausfall nutzbar.
- Home: kleine Barcode- und Suchsymbole oben rechts für Kamera beziehungsweise Mahlzeitensuche.

## 1.27.0 — Open Food Facts Produktsuche

- Produktnamen unter Mahlzeiten, Rezepten und Getränkerezepten in Open Food Facts suchen; Treffer mit Marke und Packungsgröße auswählen.
- Produkte über ihren Barcode mit der konsumierten Menge buchen und wie bisher nachbearbeiten.
- Verzögerte Suchabfrage, kurze Zwischenspeicherung und Anfragelimit; keine API-Schlüssel für Open Food Facts nötig.

## 1.26.1 — API-Schlüssel in Einstellungen

- Vorhandenen API-Schlüssel nach Anmeldung auf ausdrücklichen Klick anzeigen und für iPhone-Kurzbefehle kopieren.
- Ausblenden / Seitenwechsel / Abmelden leeren den Schlüssel; keine Browser-Speicherung und keine ungeschützte Ausgabe.

## 1.26.0 — Trinkdauer im BAC-Verlauf

- Optionalen Zeitpunkt des letzten Schlucks bei manuellen Getränken, Rezeptverzehr und in Eintragsdetails erfassen.
- Alkohol gleichmäßig über die Trinkdauer zuführen; analytische Absorption / Elimination mit überlappenden Getränken und Mitternachtswechsel.
- Trinkdauer bei Kopien und rückwirkenden Rezeptkorrekturen erhalten; Einträge ohne Endzeit behalten die bisherige Berechnung.

## 1.25.0 — Getränke und rückwirkende Rezeptkorrekturen

- Alkoholseite in Getränke umbenennen: Schnellwahl, Getränkerezepte mit Zutaten / Gesamtvolumen / finalem ABV, danach manuelle Eingabe und BAC.
- Bestehende Rezepte zwischen Lebensmittel- und Getränkerezepten verschieben, ohne IDs, Zutaten oder Schnellwahl-Verknüpfungen zu ändern.
- Definitionen nur für künftige Einträge speichern oder nach Bestätigung bereits gebuchte Portionen neu berechnen; Mengen und Zeiten bleiben erhalten.
- Vorherige Eintragsstände archivieren und Health-Exportänderungen anzeigen; Apple Health wird nicht automatisch korrigiert.

## 1.24.0 — Nährwertetiketten lokal scannen

- Unter Eigene Zutaten ein Etikett fotografieren und erkannte Nährwerte pro 100 g vor dem Speichern prüfen.
- Tesseract mit Deutsch / Englisch im Docker-Image, ohne KI-API oder Gebühren.
- Erkannter Text bleibt in den Notizen, unklare Angaben werden nicht als Null übernommen; Salz wird in Natrium umgerechnet.

## 1.23.0 — Statistik für alle Nährstoffe

- Alle unterstützten Nährstoffe im Statistikdiagramm, in Summen / Durchschnitten und der Tageswerttabelle auswählbar.
- Vorhandene Tagesziele als beschriftete Linie mit passender Diagrammskala anzeigen.
- Kompatible Masseinheiten umrechnen, unbekannte / ungeprüfte Werte weiterhin kennzeichnen.

## 1.22.1 — Rezeptzutaten bearbeiten

- Zutatenzeilen im Rezept anklickbar machen: gespeicherte Lebensmittel, Mengen und Zeitpunkte direkt in der Eingabemaske bearbeiten.
- Neuberechnung für das Rezept; bereits gebuchte Rezeptportionen behalten ihren gespeicherten Stand.

## 1.22.0 — Rezepte duplizieren

- Ausgewähltes Rezept einschließlich Zutaten, Mengen, Notizen, Gesamtgewicht und zusätzlichem Wasser / Koffein / Alkohol als unabhängige Kopie anlegen.
- Gespeicherte Nährwerte und offene Zutaten erhalten; Kopie direkt zum Umbenennen und Bearbeiten öffnen.
- Doppelfreie Wiederholung bei Übertragungsfehlern; keine Buchung ins Tagebuch.

## 1.21.0 — Einträge kopieren

- Tagebucheinträge auf der Detailseite auf einen anderen Tag oder Zeitpunkt kopieren.
- Mengen und gespeicherte Nährwerte einschließlich Rezeptständen erhalten; Health-Status für die Kopie neu beginnen.
- Kopierherkunft, eigene Originaldateien und doppelfreie Wiederholung bei Übertragungsfehlern.

## 1.20.0 — FDDB-Linkimport

- Deutsche FDDB-Lebensmittelseiten unter Eigene Zutaten importieren, prüfen und speichern; keine API oder Anmeldung erforderlich.
- Veröffentlichte Werte pro 100 g, Einheiten und Quellenangaben übernehmen; Wasser-Prozent in g umrechnen, fehlende Angaben unbekannt lassen.
- FDDB-Kohlenhydrate unverändert übernehmen; die USDA-Ballaststoffkorrektur bleibt auf FoodData beschränkt.

## 1.19.0 — ChatGPT-Nährwerte importieren

- Optionale Nährwerte pro 100 g / 100 ml direkt übernehmen, in der Vorschau korrigieren oder durch Datenbankwerte ersetzen.
- Schätzungen kennzeichnen, Originaldaten erhalten und fehlende Mengen ohne neue Lebensmittelsuche ergänzen.
- DE/EN-Vorlage mit HealthKit-Feldern, europäischen Kohlenhydraten und klaren Einheiten.

## 1.18.1 — Nährwertanzeige

- Angezeigte Zahlen mit maximal zwei Nachkommastellen, Mikrogramm als µg. Berechnung und gespeicherte Werte behalten ihre Genauigkeit.
- Wasser in Lebensmitteln ohne separat gezähltes Trinkwasser; Rezeptzutaten und Beitragslisten werden dabei berücksichtigt.

## 1.18.0 — JSON-Import für externe Foto-/Texterkennung

- Kopierbare ChatGPT-Vorlage, JSON-Dateiupload und Einfügen von Text auf Mahlzeiten- und Rezeptseiten, ohne KI-Anbindung oder API-Gebühren.
- Standardformat friss-meal-v1 für Lebensmittel, Mengen und Hinweise; Vorschau mit BLS- / eigenen Zutaten-Treffern und Korrekturmöglichkeit.
- Gemeinsame, atomare Buchung, unveränderte Originaleingabe, doppelfreie Wiederholung mit derselben Import-ID. Unbekannte Mengen / Lebensmittel bleiben zur Nachbearbeitung erhalten.
- Import-Herkunft und Hinweise in den Eintragsdetails; Anleitung und Beispieldatei beigefügt.

## 1.17.0 — Beiträge zu Tageswerten öffnen

- Mengen auf Home und in den Zielkarten öffnen eine Liste der zugehörigen Tagebucheinträge mit Uhrzeit, verzehrter Menge und individuellem Nährwertbeitrag.
- Unterstützt Standard- und Mikronährstoffe, Koffein, Alkoholmenge und getrunkenes Wasser; Rezeptverzehr wird einmal als gebuchte Portion gezählt.
- Nullwerte und unbekannte Angaben separat aufklappbar; Links öffnen die jeweilige Detailseite. Gleiche Berechnung und Null-Einstellung wie die Tagesgesamtwerte.

## 1.16.1 — Nullannahmen auch für Spuren und Nachweisgrenzen

- Die aktivierte Null-Einstellung erfasst nun auch TR, <LOD, <LOQ und kombinierte Angaben wie „<LOD or <LOQ“.
- Summen und Rezeptanteile behalten bekannte Nährwerte; für die ersetzten Angaben entfallen „unvollständig“ und die Grenzmarker.
- Ausschalten stellt die Originalangaben wieder her. Numerische Werte mit ungeprüften Einheiten werden weiterhin nicht verändert.

## 1.16.0 — Option für fehlende Nährwerte

- Neue, standardmäßig ausgeschaltete Einstellung: fehlende Nährwerte bei der Auswertung als 0 annehmen.
- Einheitliche Anwendung auf bestehende / neue Einträge, Tageswerte, Rezepte, Statistik und zukünftige Health-Exporte; bekannte Rezeptanteile bleiben erhalten.
- Reversibel ohne Überschreiben von Rohdaten und gebuchten Snapshots. Fehlende Mengen, Lebensmittelzuordnungen, Spuren und ungeprüfte Einheiten bleiben sichtbar.
- Exportbatches und reservierte Einzelwerte bleiben eingefroren; Einstellung und Nullannahmen werden nachvollziehbar gekennzeichnet.

## 1.15.1 — Amerikanische Kohlenhydrate ohne Ballaststoffe

- FoodData-Import zieht bekannte Ballaststoffe von USDA-Gesamtkohlenhydraten ab. Zimt: 80,59 − 53,1 = 27,49 g pro 100 g.
- Ballaststoffe und Quellenergie bleiben unverändert; Originalwerte und Umrechnung werden gespeichert.
- Fehlende oder widersprüchliche Ballaststoffangaben ergeben keinen geratenen Kohlenhydratwert. Bestehende Zutaten lassen sich erneut importieren; gebuchte Snapshots bleiben unverändert.

## 1.15.0 — FoodData-Importer für eigene Zutaten

- Import per FoodData Explorer-Link: Nährwerte pro 100 g automatisch in die manuelle Eingabemaske übernehmen, vor dem Speichern prüfen und bearbeiten.
- Explizite Einheitenumrechnung, bekannte Nullwerte erhalten, fehlende / nicht unterstützte Werte nicht schätzen; Varianten nicht addieren.
- Quelle, Zeitpunkt und veröffentlichte Rohwerte dauerhaft in der Zutat und gebuchten Snapshots erhalten.
- Lebensmittelwasser als g unterstützen; USDA-Kohlenhydratdefinition kennzeichnen.
- API- und UI-Tests für den verlinkten Zimt-Datensatz, Speicherung, Umrechnung, Abruffehler und verspätete Antworten.

## 1.14.0 — Alkohol direkt ins Tagebuch

- Separate Simulation ersetzt durch Getränkeerfassung: reiner Alkohol in g oder ml und Volumenprozent, Name und bearbeitbare Uhrzeit.
- Alkohol-Schnellwahl nutzt bestehende Kacheln / alkoholhaltige Rezepte und die gewählte Eintragungszeit. Gramm-Eingaben auch in Schnellwahl, Favoriten und Nachbearbeitung.
- Tageskurve aus gespeicherten Einträgen und Körperprofil; Restalkohol vor Tagesbeginn, minütliche Punkte, Prognose gestrichelt. Home nutzt dieselbe Berechnung.
- Abbau endet bei null; spätere Getränke nach Nüchternphasen werden nicht mehr durch fortgesetzten Abzug unterschätzt.
- API- und UI-Tests für Speicherung, Zeitpunktänderungen, Löschen, Mengenformate, Tagesgrenzen und identische Wiederholung unklarer Übertragungen.

## 1.13.2 — Tagesziele auf Home

- Ein verspäteter Home-Abruf kann frisch gespeicherte Kalorien- und Makroziele nicht mehr durch alte Einstellungen ersetzen.
- Veraltete Abrufe nach Abmeldung werden verworfen.
- Regressionstest für Ziel speichern → verspäteter Abruf → Fortschrittsanzeige und API-Prüfung der Speicherung über Neustarts.

## 1.13.1 — Bestätigte BLS-4.0-Einheiten

- Originaltabelle bestätigt Einheiten und alle Werte pro 100 g; Mikronährstoffe werden berechnet und sind für Health verfügbar.
- Noch nicht exportierte BLS-Einträge werden beim Start aus ihren gespeicherten Originalwerten ergänzt, einschließlich eingefrorener Rezeptzutaten. Exportierte Einträge und reservierte Tage bleiben unverändert.
- TR/null bleiben unbekannt; nicht belegte Einheiten bleiben gesperrt. Lebensmittelwasser bleibt in g und wird nicht als Health-Wasservolumen exportiert.
- 46 Python-Tests sowie BAC- und JavaScript-Prüfungen bestanden.

# Changelog

## 1.13.0

Eigene Zutaten mit Deutsch-/Englisch-Namen und expliziten Nährwerten pro 100 g anlegen, bearbeiten und löschen. Auswahl in Mahlzeiten und Rezeptzutaten; Integration in zuletzt benutzt und Favoriten. Unbekannte Werte bleiben leer, Einträge behalten unveränderliche Definitions-Momentaufnahmen.

## 1.12.1

Mengenbeschriftung ohne „optional“, spätere Ergänzung bleibt möglich. Nachbearbeitung stellt bekannte Lebensmittel, Menge, Zeitpunkt und Getränkeparameter wieder her. Bereits erkannte OFF-Produkte werden bei Mengenergänzung aus gespeicherten Daten berechnet.

## 1.12.0

Lernende BLS-Suchsortierung nach ausgewählten Treffern pro normalisiertem Suchbegriff und Sprache. Häufigkeit, letzte Auswahl und Textrelevanz bestimmen die Reihenfolge vor der Trefferbegrenzung. Auswahl aus Mahlzeiten, Rezeptzutaten, Favoriten und Schnellwahl lernt gemeinsam; Speicherung lokal in SQLite.

## 1.11.0

Zuletzt benutzte Lebensmittel aus Tagebuch und Rezeptzutaten mit Deduplizierung und Vorschlagsmengen. Separate Favoritenseite zum Anlegen, Bearbeiten, Löschen und Verwenden; persistente Vorlagen ohne Health-Status. Auswahl füllt die bestehende Erfassungsmaske, ohne automatisch zu buchen.

## 1.10.0

Rezeptverzehr als Erfassungsoption statt separatem Mahlzeitenpanel. Anklickbare Tagebucheinträge mit Detailseite für Metadaten, Herkunft, Health-Status und sämtliche Mengenbeiträge. Zeitpunkt bearbeitbar, Originaldateien und Nährwert-Momentaufnahmen bleiben erhalten; betroffene Health-Tagesexporte werden als geändert markiert.

## 1.9.1

Barcode fotografieren über den iPhone-Datei-/Kamera-Dialog, lokal auf dem Server dekodieren und Nummer übernehmen. EAN-8, EAN-13 und UPC-A; Auswahl bei mehreren Treffern. In Mahlzeiten, Rezeptzutaten und Barcode-Schnellwahl verfügbar; manuelle Eingabe bleibt möglich.

## 1.9.0

Zutaten ohne Health-Status, Rezept-Momentaufnahmen erklärt. Einstellbare Kalorien-/Makroziele mit Fortschrittsanzeigen auf Home. Health-Tagesexport mit unveränderlichen Reservierungen, Download/Teilen für iPhone-Kurzbefehle, ausdrücklicher Erfolgsbestätigung und Änderungskennzeichnung. BLS-Einheitensperre bleibt erhalten.

## 1.8.3

Einzelne Tagebucheinträge und Rezeptzutaten löschen; ausgewählten Tagebuchtag zurücksetzen, jeweils mit Bestätigung. Rezepte und Originaldateien bleiben erhalten. Hinweis auf separat nötige Apple-Health-Korrekturen.

## 1.8.2

Größeres App-Icon mit gemeinsam ausgerichteter Grundlinie von f und Punkt. Neue Icon-Dateinamen für iOS und PWA.

## 1.8.1

Überschriftenblock unter der Navigation entfernt. Alle Menütasten bleiben ohne horizontales Scrollen sichtbar. Schnellwahlbilder füllen ihre Kacheln randlos aus; weiterhin vier Kacheln pro Reihe.

## 1.8.0

Zusätzliche Wasser-, Koffein- und Alkoholmengen pro Rezept mit gemeinsamer Portion-/Gramm-Skalierung. Rezept-Schnellwahltasten inklusive aller berechneten Nährwerte. Wasserzusätze fließen in Home und Statistik ein; Rezeptalkohol in den BAC-Modellwert.

## 1.7.1

Kleine Schnellwahl-Kacheln mit ausschließlich Piktogrammen, vier je Reihe auch auf dem iPhone. Eigene Bilder oder Standardsymbole; Beschriftung und Menge bleiben für Screenreader/Tooltip erhalten. Keine feste Button-Anzahlbegrenzung.

## 1.7.0

Statistikseite mit Zeitraumauswahl, Summen und Tagesdurchschnitten, interaktiven Verläufen und Tageswerttabelle. Fehlende Tage bleiben Lücken, unvollständige Werte sind markiert. Lokale Kalendergrenzen mit Sommerzeit-Unterstützung.

## 1.6.0

Home mit anpassbarer Schnellwahl und hochladbaren Button-Bildern. Einstellungen für Presets und explizite BAC-Modellparameter. Heutige Nährwerte als Liste, Koffein/Alkohol/BAC-Tabelle und vollständige weitere BLS-Nährstoffe mit ungeprüften Quelleinheiten klar gekennzeichnet.

## 1.5.0

Alkohol-Seite mit illustrativem BAC-Modell für mehrere Getränke, globalen und individuellen Parametern, interaktiver Zeitreihe und Prozent/Promille-Anzeige. Einheitenkorrektur und Modellgrenzen explizit erklärt; keine automatische Verzehrbuchung.

## 1.4.0

Drei navigierbare Seiten für Übersicht, Mahlzeiten und Rezepte. Schnellwahl für Wasser und Kaffee mit sichtbaren Mengen; getrennte Tages- und Zutatenlisten.

## 1.3.0

Gespeicherte Rezepte mit separaten Zutaten über alle bestehenden Erfassungsmethoden. Tagebuch-Verzehr per Portion, Bruchteil oder Gramm mit fertigem Gesamtgewicht. Unaufgelöste Zutaten blockieren Verzehr, Snapshots schützen bestehende Einträge vor späteren Rezeptänderungen.

## 1.2.2

Docker setzt Eigentümer und Leserechte der App explizit. Update-Skript verwendet restriktive Rechte nur für Backups, nicht für den Git-Checkout, und zeigt Logs bei Startfehlern.

## 1.2.1

Passwort-Label direkt im HTML korrigiert; versionierte Dashboard-Assets und no-store gegen veraltete Login-Anzeige.

## 1.2.0

Passwort-Anmeldung mit scrypt-Hash, widerrufbaren 30-Tage-Sitzungen und Login-Limit. Cookie-Anfragen prüfen den Origin. Update-Skript mit SQLite-Sicherung und Startprüfung. PWA-Manifest und Home-Screen-Icons.

## 1.1.0

Deutsch/englisches Dashboard auf `/`, Tagesfilter, Erfassung und Nachbearbeitung. Persönliche API-Daten weiterhin mit Bearer-Key geschützt. Konfigurierbarer äußerer Port (Standard 8001).

## 1.0.0

Erste Server-API mit SQLite, zweisprachiger BLS-Suche, Open Food Facts, JPEG-Upload, unveränderten Originalen und reserviertem Health-Export. Docker-Deployment und Legacy-Importer. BLS-Export bis zur Einheitenprüfung gesperrt. Kein fertiger iPhone-Kurzbefehl und keine Foto-KI.

