# Bakeries / Bäckereien · v1.49.0

## Deutsch

Unter **Einstellungen → Bäckereien** die **Bäckereiseite aktivieren** und speichern. Der zusätzliche Menüpunkt ist zunächst ausgeschaltet. Es werden keine Bäckereiseiten automatisch abgerufen. Ausschalten blendet die Verwaltungsseite aus; gespeicherte Lebensmittel bleiben über die normale Suche, Favoriten und Rezeptzutaten verwendbar, und bestehende Einträge bleiben erhalten.

### Moss-Sortiment und Import

1. **Bäckereien → Moss-Sortiment laden** zeigt Brote und Brötchen aus den öffentlichen Moss-Kategorien. Name/Bäckerei filtern und die Nährwerte pro 100 g aufklappen. Der Katalog wird bis zu fünf Minuten zwischengespeichert. Fehlende oder nicht eindeutig lesbare Werte bleiben unbekannt.
2. **Prüfen und übernehmen** liest die Produktseite und prüft dort ausdrücklich die 100-g-Bezugsmenge. Alternativ einen Moss-Link wie `https://baeckerei-moss.de/produkt/dinkel-kaiser/` einfügen. Die Vorschau speichert noch nichts und löst keinen Verzehr aus.
3. Namen, Zahlen und Einheiten mit der Quelle vergleichen. Gespeichert werden Nährwerte, Quellenlink, Bäckerei, Abrufdatum und ursprüngliche Nährwertangaben; Zutaten-/Allergentext steht in den Notizen, soweit veröffentlicht. Die Ernährungstabelle umfasst die unterstützten tatsächlich veröffentlichten Angaben, nicht automatisch sämtliche Mikronährstoffe.
4. **Speichern** legt das Lebensmittel an. Wird derselbe Produktlink erneut geladen, öffnet sich die vorhandene Definition zur Aktualisierung. Es wird keine zweite Definition derselben Quelle angelegt.

Moss veröffentlicht europäische Kohlenhydrate ohne Ballaststoffe. Diese bleiben unverändert. Salz wird in Natrium umgerechnet: **Salz in g × 400 = Natrium in mg**. Beim Beispiel Dinkel Kaiser entsprechen 1,7 g Salz genau 680 mg Natrium; veröffentlicht sind außerdem 234 kcal pro 100 g. Lösliche/unlösliche Ballaststoffe werden nicht zum bereits angegebenen Gesamtwert addiert. Angaben mit `<`/`>` werden nicht als exakte Werte übernommen. Kalorien werden aus dem veröffentlichten kcal-Wert übernommen, nicht aus Makros geschätzt.

### Verwenden und verwalten

- **Als Mahlzeit verwenden** wählt das Produkt in der Erfassung aus. Grammzahl und Zeitpunkt prüfen, dann speichern.
- **Als Rezeptzutat verwenden** öffnet die Rezeptseite. Rezept auswählen/anlegen und die Zutat mit ihrer Menge speichern. Es entsteht erst beim ausdrücklichen Speichern eine Zutat.
- Die gemeinsame Lebensmittelsuche findet Namen und Bäckerei, beispielsweise „Moss“, mit eigenem Bäckerei-Tag. Die vorhandene Lernsortierung und Favoriten funktionieren weiter.
- **Bearbeiten** öffnet den gewohnten Nährwerteditor direkt auf der Bäckereiseite. **Quellwerte neu laden** holt bei Moss die aktuelle Produktseite als Vorschlag. Danach entweder **nur für zukünftige Einträge speichern** oder ausdrücklich **bisherige Einträge korrigieren** wählen. Bereits an Apple Health geschriebene Daten müssen dort wie bisher separat korrigiert werden.
- **Löschen** entfernt nach Rückfrage die Vorlage; gebuchte Einträge behalten ihre gespeicherten Werte. Gewöhnliche eigene Lebensmittel werden weiterhin auf **Manuell** verwaltet; Bäckereiprodukte auf der neuen Seite.
- **Manuell anlegen** unterstützt weitere Bäckereien mit Bäckereinamen, HTTPS-Quellenlink, Produktnamen und bekannten Nährwerten pro 100 g. Der automatische Web-Importer unterstützt zunächst ausschließlich Moss; andere Seiten werden nicht automatisch ausgelesen.

Mengen sind Gramm, keine geratenen Stück-/Scheibengewichte. Bei einem Brötchen die tatsächliche Masse verwenden. Bekannte Nullwerte sind erlaubt; fehlende Werte bleiben leer, außer die bereits vorhandene globale Einstellung „fehlende Werte als null“ wird bewusst genutzt.

### Offline und Sicherung

Gespeicherte Produkte und Einstellungen liegen in den vorhandenen lokalen Tabellen `manual_ingredients` und `preferences` und sind Teil der vollständigen ZIP-Sicherung. Es ist kein separater Bäckereidaten-Download nötig. Bei einer vollständigen lokalen Friss-Installation kann man sie offline suchen, bearbeiten und buchen. Sortiment und Quellenaktualisierung benötigen Internet. Für Wiederherstellung/Verwaltung Version 1.49.0 oder neuer auf beiden Installationen verwenden; es gibt weiterhin kein Zusammenführen paralleler Datenstände.

## English

Enable **Settings → Bakeries → Enable bakery page** and save. It is off by default. Turning it off hides the management page and preserves all foods/entries; saved products stay usable in normal search, favorites and recipe capture. Moss is only contacted on request.

**Load Moss range** browses public bread and roll categories, with per-100-g nutrition and a five-minute catalogue cache. Filter by product/bakery name. **Review and import** verifies the actual product HTML's per-100-g heading before presenting an editable draft. A product link can be pasted directly. Review every value and explicitly save; previews never create foods or diary entries. Reimporting the same URL updates its existing definition rather than duplicating it.

Saved foods retain the source URL, bakery, retrieval time and original nutrition values; published ingredients/allergen text is retained in notes. Missing data remains unknown; fibre is not subtracted from European carbohydrates or counted twice from subcomponents. **Salt in g × 400 = sodium in mg**. For the supplied Dinkel Kaiser example, 1.7 g salt gives 680 mg sodium, and the published energy is 234 kcal per 100 g. No piece weights or energy values are guessed.

Use the meal/recipe buttons and supply the consumed grams. Normal search finds the food by product or bakery name with a distinct bakery badge. Edit/reload on the bakery page and choose the existing future-only or explicit retrospective correction action; already written Apple Health data requires separate correction. Deleting a food template does not delete logged nutrient snapshots. Other bakeries can be maintained with **Create manually**, an HTTPS source link and known per-100-g values; automated extraction currently supports Moss only.

Saved foods/settings use existing backup tables and work offline in a full laptop installation. Remote catalogue/source refresh needs internet. Use v1.49.0 or newer when restoring/managing bakery foods; backup restore still replaces the entire dataset.

## API

All endpoints require the existing authentication.

- `GET /settings`, `PUT /settings`: new boolean `bakery_enabled`, default `false`; existing version checks apply.
- `GET /bakeries/moss/catalogue`: published bread/roll names, canonical product URLs, category and supported nutrient previews, plus retrieval time/warnings. Disabled feature returns 409 before any remote request. Each category is bounded to three pages of 100 products; the response warns if capped or a category fails.
- `POST /bakeries/import` with `{"url":"https://baeckerei-moss.de/produkt/dinkel-kaiser/"}`: read-only food draft with verified basis, nutrients, notes and source. Only supported HTTPS Moss product paths can be fetched; redirects are revalidated, scripts ignored, time/response size bounded. Unsupported URLs/ambiguous nutrition fail rather than fabricating data.
- Save/edit/delete through existing `/manual-ingredients` APIs. Bakery sources use `provider: "Bakery"`, `bakery_name`, HTTPS `url`, timezone-aware `imported_at`, `basis_g:100`, `basis_ml:null` and original `values`. Values must use `basis_unit:"g"`. Generic other-bakery source links are display metadata and are not fetched by the server.
- Capture through existing `/entries` with `type:"manual"`, `manual_id` and gram quantity; include `recipe_id` for a recipe ingredient. Existing snapshots, copying, amendments, totals and Health export rules apply.
- Shared `/search` returns internal `source:"manual"` with `category:"bakery"` and bakery `brand`. This retains existing clients and learned selection identities; the UI displays a bakery badge. Entries retain `type:"manual"` and an explicit Bakery provider/source URL.

No new database table or backup format is introduced. Source pages can change, so review refreshed data before applying it to history.
