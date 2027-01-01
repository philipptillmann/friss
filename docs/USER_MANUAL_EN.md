# Friss user manual

**For version 1.53.0**
[Deutsches Handbuch](USER_MANUAL_DE.md) · [Project overview](../README.md)

Friss is a self-hosted food and drink diary. Your server stores entries, original inputs, recipes and nutrient data. You can use the browser on a computer or add the site to your iPhone Home Screen. It is a web app, not a native iPhone app. Apple Health writes require a separate iPhone Shortcut.

## Contents

1. [Getting started](#1-getting-started)
2. [Home and daily values](#2-home-and-daily-values)
3. [Meals and food search](#3-meals-and-food-search)
4. [Entry details, corrections and copying](#4-entry-details-corrections-and-copying)
5. [Drinks, quick adds and BAC](#5-drinks-quick-adds-and-bac)
6. [Recipes](#6-recipes)
7. [Favorites and recently used foods](#7-favorites-and-recently-used-foods)
8. [Manual foods, website import and label scanning](#8-manual-foods-website-import-and-label-scanning)
9. [Understanding nutrients and missing data](#9-understanding-nutrients-and-missing-data)
10. [Statistics and daily audit](#10-statistics-and-daily-audit)
11. [Export to Apple Health](#11-export-to-apple-health)
12. [Settings](#12-settings)
13. [AI imports and iPhone Shortcuts](#13-ai-imports-and-iphone-shortcuts)
14. [Backup and restore](#14-backup-and-restore)
15. [Server setup and updates](#15-server-setup-and-updates)
16. [Troubleshooting](#16-troubleshooting)

17. [Meal planning, fridge inventory and shopping](#17-meal-planning-fridge-inventory-and-shopping)

18. [Unfinished-entry inbox](#18-unfinished-entry-inbox)

19. [Link barcodes to BLS](#19-link-barcodes-to-bls)

20. [Recipes as ingredients](#20-recipes-as-ingredients)

21. [Refresh empty Open Food Facts nutrition](#21-refresh-empty-open-food-facts-nutrition)

22. [Open Food Facts vitamins and minerals](#22-open-food-facts-vitamins-and-minerals)

23. [Manual barcodes and label reference amounts](#23-manual-barcodes-and-label-reference-amounts)

24. [Recover a text-only OCR result](#24-recover-a-text-only-ocr-result)

25. [Browse and search the complete diary](#25-browse-and-search-the-complete-diary)

26. [Bakery foods](#26-bakery-foods)

27. [Recipe version history](#27-recipe-version-history)

## 1. Getting started

Open your server's Friss address, for example `http://spiesserver:8001/`, and sign in with the configured password. Use the actual hostname/IP and port of your installation. The server must be reachable from your device; away from home, connect your VPN first. Friss does not support offline capture.

On iPhone, open the site in Safari, choose **Share → Add to Home Screen**, and launch it from the new icon. Safari and the installed web app may have separate login sessions. Sessions last up to 30 days; signing out or changing the server password ends the applicable sessions. Apple Passwords can help fill the login form.

Choose English or German at the top. The navigation contains **Home, Meals, Journal, Drinks, Recipes, Favorites, Manual, Statistics, Export, Settings**, plus **Meal planner, Fridge, Shopping list and Inbox**, and **Bakeries** when enabled. Labels below refer to the English interface; button wording may vary slightly with language.

For a first test, set your goals in Settings, search for a food under Meals, enter its amount and save. Check Home and Statistics before setting up Health export or automation.

## 2. Home and daily values

Home always shows **today in your browser's local timezone**. Selecting another date on Meals does not change the day on Home.

- The short progress text and goal cards compare recorded calories/macros with your saved daily targets. Goals are optional and independently configurable.
- The **search** icon opens the food search on Meals. The **barcode** icon opens the barcode capture flow.
- **Nutritional values** lists calories, macros and related main values; **Caffeine / Alcohol** includes caffeine, pure alcohol grams and current estimated BAC; **Micronutrients** contains the further tracked nutrient values.
- Click a nutrient amount to see the entries contributing to it, with any other relevant incomplete entries listed separately.
- Numbers are displayed with at most two decimal places. This does not round the stored source values.

Drink quick-add tiles are on **Drinks**, not Home.

## 3. Meals and food search

Choose the desired diary day and capture method. Check the entry time: it normally starts at now and can be changed. Saving records the entry immediately; Apple Health transfer is separate.

### Shared search

Enter a food name. Friss searches the local **BLS** database, **Open Food Facts**, your **manual foods**, and saved **food/drink recipes** where appropriate. Source tags distinguish the results; favorites carry a star. Food recipes and drink recipes have distinct tags and selections.

Choose the actual result, enter the consumed amount and save. Match details such as raw/cooked, fat percentage and preparation. The search remembers which result you select for that search phrase and language. BLS search also matches word parts: searching **Salz** can suggest **Speisesalz**. Exact names and shorter matches are favored, while your learned choices and explicit synonyms retain priority.

Local results can appear before online Open Food Facts results. If Open Food Facts is unavailable, local searching still works. A product's presence does not guarantee a complete nutrient profile.

Search matches text anywhere in either German or English BLS names, e.g. **salt → table salt**. Below the shared results, **BLS: … of … matches loaded** shows the total. Use **Show more BLS results** to load up to 30 additional matches at a time until every matching BLS food is reachable. The initial page contains up to 15 BLS results; a long result list does not mean only names starting with the query match. Favorites and learned selections also work on later pages. [Details and API](BLS_SEARCH.md).

### Capture methods

| Method | What to do |
| --- | --- |
| Search | Select a BLS/manual food or recipe and enter the amount in the required unit. BLS uses grams. |
| Barcode | Type the barcode or photograph it. Select the detected code, enter the amount and save. Product data comes from Open Food Facts. |
| Photo | Capture/upload a food photo and retain it as the original input. Ordinary photo capture does not itself recognize the food or its nutrients; assign the food and amount, or use the external AI-import workflow. |
| Text | Enter a description. Ambiguous or unresolved inputs need a database assignment and amount afterward. |
| Recipe / drink | Choose a saved definition and log portions, a fraction, grams or supported milliliters. See the recipe rules below. |
| Manual food | Select one of your saved foods and enter grams or milliliters matching its reference basis. |
| Recently used / favorites | Reuse a previously used food or saved favorite, checking amount and time before saving. |
| JSON import | Paste/upload supported AI JSON, review the draft, then save. See section 13. |

The barcode camera flow uses a photograph rather than a continuous live scanner. A scan alone does not book a meal. If the code cannot be read, try a sharper photograph or enter its digits manually.

An amount may initially be left empty in normal capture. The entry remains for review and can be completed later. This is different from the BLS batch API, which requires a positive gram amount.

### Direct JSON by exact BLS name

Under **Meals → Import exact BLS names from JSON**, paste/upload `{"entries":[{"timestamp":"2027-01-01T12:30:00+01:00","grams":150,"bls_name":"EXACT BLS NAME"}]}`. Unique exact German/English names save directly. Unknown/ambiguous names retain their time/amount with **!** beside the BLS tag; open the entry to correct its food. No nutrient guesses or automatic Health writes. Each row has its own time; the import supports multiple days. [Complete template, matching rules and API](BLS_NAME_IMPORT.md).

### Import a recipe and log intake together

**Meals → Import recipe and intake from JSON** accepts recipe metadata, whole-recipe BLS ingredient amounts and a separate `intake` amount/unit/time. It saves the editable recipe and one scaled recipe diary entry together. Unknown references remain with **!**; fix ingredients and use **Save and correct previously logged entries** to complete pending intake. [Complete JSON template and API](RECIPE_INTAKE_IMPORT.md).

**Undo import** on a result, or **Import history and undo** under Meals, previews affected records before removal. Edited/reused recipe definitions and unrelated later records are kept; exported Health values require separate iPhone correction. An undone import cannot be replayed. [Undo behavior and API](IMPORT_UNDO.md).

## 4. Entry details, corrections and copying

Click an entry under Meals to open its details. These show name, source tag/capture method, amount, time, processing and Health status, and all nutrient contributions in the same order as Home. Attached original photos can be opened there.

- **Change time:** adjust date/time and save. Drink entries can also have a finish time.
- **Reprocess/edit:** the existing food and entered fields are restored. Add the missing amount or change the relevant values, rather than starting the search again.
- **Copy entry:** choose the destination date/time. A new entry retains the saved food/recipe snapshot and nutrients; the original stays in place. The copy starts with Health pending. For drinks, the duration is retained when shifting the time.
- **Delete:** delete an individual entry after confirmation. The day-reset option removes the diary entries for the selected day after confirmation. Check the date carefully.

Recipe ingredients are not separate diary consumption. Edit them inside the recipe rather than copying them as standalone diary meals.

Changes/deletions in Friss do **not** remove or correct samples already written to Apple Health. Original input files are retained on the server even after an entry is deleted; deleting a diary entry is not a full erasure of its archived originals or backups.

## 5. Drinks, quick adds and BAC

The first section on **Drinks** contains quick-add image tiles, four per row. Configure them in Settings. One tap logs the configured drink/recipe and quantity at the current time. A recipe-based cappuccino records its milk/espresso nutrients as well as any known caffeine; it is not merely a caffeine counter.

Below the tiles, choose or create a drink recipe. Food and drink recipes are separate categories. The manual drink entry remains available for water, caffeine and alcohol.

For alcohol, enter either:

- **Pure alcohol in grams**, or
- **Drink volume in ml and alcohol percentage (ABV)**.

Friss calculates pure alcohol as `volume × ABV / 100 × 0.789`. Manual alcohol/ABV capture does not automatically supply all drink calories or other nutrients. Use a product or drink recipe when these are needed.

### Start, finish and the BAC curve

Set the entry time to the first sip. Optionally enter **Last sip**. For a drink crossing midnight, use the next date for the finish. The finish cannot precede the start.

The BAC calculation uses logged alcohol, your body parameters in Settings, absorption and elimination. When a finish is supplied, it assumes uniform drinking between start and finish. Without one, intake is treated as immediate followed by absorption. Several drinks are combined, including those spanning midnight; midnight does not reset the modeled alcohol amount. A future finish makes the remainder a projection.

The drink's **whole nutrient/alcohol amount belongs to the diary day of its start**. The finish only changes the BAC timing. The model cannot know individual sip patterns. BAC is an estimate, not a measurement or a basis for deciding whether it is safe to drive.

## 6. Recipes

For a Shortcut that **creates a saved recipe from real BLS foods**, use `GET /bls/search` followed by `POST /bls/recipes`. Friss validates codes/optional exact names and calculates nutrition from BLS. IDs are generated on the server; identical retries do not duplicate or overwrite later edits. Creating the recipe does not log consumption. [Exact Shortcut actions, AI prompts and API examples](BLS_RECIPE_API.md).


On **Recipes**, create a food recipe with a name and total number of portions. Add ingredients using the normal capture methods. Verify that the capture destination is the intended recipe. Ingredients contribute to the recipe, not directly to today's totals or Health.

Click an ingredient row to edit its amount, food or time. An unresolved food or amount must be completed before the recipe can be consumed. Ingredient dates are retained for reference.

### Logging part of a recipe

| Unit | Fraction of recipe used |
| --- | --- |
| Portions | Consumed portions ÷ total portions |
| Fraction | Enter the fraction directly, e.g. `0.25` for one quarter |
| Grams | Consumed grams ÷ **finished total weight** |
| Milliliters, for drinks | Consumed ml ÷ finished total volume |

Example: a recipe with four portions and a finished weight of 800 g gives the same contribution for **one portion**, **0.25 of the recipe**, or **200 g**.

The finished weight means the whole prepared dish after cooking. Friss does **not** automatically substitute the sum of ingredient weights. Without a finished weight, use portions or fractions; gram consumption requires that weight. Portion calculations do not need it. Changing portion count divides the existing ingredients differently; it does not multiply all ingredient quantities. Cooking losses are not automatically modeled.

### Delete complete recipes and drinks

Under **Recipes** or **Drinks**, select a saved definition, then press **Delete recipe** or **Delete drink**. The confirmation names the definition. Confirming removes it, its current working ingredients and linked quick-add buttons including their images. Cancel keeps everything.

Logged portions with their nutrients/Health status, frozen versions, saved uses in other recipes and meal plans, and original files remain. Existing plans can still be edited and marked eaten. To remove an already consumed drink from intake, delete its diary entry separately. There is no direct undo for working definitions; restoring an older ZIP backup replaces the entire dataset with that earlier state. [Details and API](RECIPE_DELETION.md).

### Water, caffeine and alcohol additions

Optional extra water (ml), caffeine (mg) and pure alcohol (g) apply to the **whole recipe** and are scaled with the consumed fraction. Add only quantities not already represented by ingredients. Adding water does not automatically adjust the finished weight.

A drink recipe can also have finished volume and the **final ABV of the complete drink**. This final ABV replaces alcohol calculated from ingredients and requires total volume; do not combine it with extra pure-alcohol grams. Other nutrients still come from the ingredients.

### Duplicating, moving and correcting recipes

- **Duplicate recipe** creates an independent editable copy, including ingredients and saved metadata. It does not book consumption.
- **Move to Drinks** changes a food recipe's category while keeping its identity and quick-add links. Existing diary entries retain their values. Moving back is possible; remove final ABV first if required.
- **Save for future entries only** uses the current definition for future recipe consumption. Existing logged portions retain their snapshot.
- **Save and amend existing entries** recalculates previously logged portions of that recipe after confirmation. Their consumed amounts and times are retained. This applies the current whole recipe, so check all ingredients first.

Ingredient edits are stored on the recipe as you make them; the final recipe save choice controls historical recalculation. An independent duplicated recipe is not amended when correcting its original.

### Importing from Chefkoch

Choose the Chefkoch recipe importer, paste a public recipe link and load the draft. Review title, portions, instructions and ingredients. Assign BLS foods and gram amounts where needed, then save as a new recipe. Spoonfuls, pieces, ranges and “to taste” remain original text unless you supply a usable quantity. Imported recipes do not automatically become diary meals. [Detailed importer guide](RECIPE_IMPORT.md) (German).

## 7. Favorites and recently used foods

**Recently used** offers foods used in diary entries or recipes. **Favorites** lets you create, edit and delete reusable favorites; use them from meal/ingredient capture. Check the suggested quantity rather than assuming it is today's amount. Shared search and direct manual/barcode capture can suggest the last-used amount.

A favorite is a reusable food entry, not a drink quick-add tile. Configure one-tap tiles separately in Settings. Removing a favorite does not delete its diary entries.

## 8. Manual foods, website import and label scanning

Open **Manual** to create your own food. Enter names, optional notes and known nutrient values. Select the reference basis **per 100 g** or **per 100 ml**. Consumption must use the matching unit. An empty English name falls back to the German name.

Leave unknown values empty; enter 0 only for a known zero. At least one known nutrient is required. Energy is kcal; other fields use their displayed g/mg/µg/ml units. Pure alcohol has its own field. The read-only **salt equivalent** under sodium uses **salt = sodium × 2.5**, with the appropriate mass conversion. It is not an additional nutrient to add again.

### Import from a website

Paste a supported **FDDB** product URL (`fddb.info` or `fddb.mobi`) or **FoodData Explorer** ingredient URL (`fooddata.the50.store`). Load the nutrient preview, check basis/values/names, then save. Loading alone creates no food.

- FDDB's explicitly stated 100-g/100-ml basis is respected. European carbohydrates are not reduced by fiber again.
- For supported USDA-style FoodData values, total carbohydrates are converted to European available carbohydrates by subtracting known fiber. If that conversion cannot be justified, the field remains unknown.
- Published units are converted where supported. Unsupported or missing values stay unknown. Source information is retained.
- Changing the reference basis manually does **not** convert the numbers. A density is needed to convert mass and volume.

Imports depend on the source site's availability and structure. [FDDB guide](FDDB_IMPORT.md) (German).

### Photograph or upload a nutrition label

Choose **Photograph nutrition label** or **Upload label image**. Use a sharp, straight image containing a clear **per-100-g** column. Friss runs German/English OCR on your server and fills suggestions; enter the name and check every value and unit before saving.

For a per-serving/tablet or per-100-ml table, explicitly confirm the reference amount before scanning (section 23). US carbohydrate labels and ambiguous columns still require manual review. Recognized salt may be converted to sodium and kJ to kcal. The scan image itself is not archived by this flow; recognized text is retained in notes. This is label OCR, not AI recognition of a plated meal.

### Changing a saved manual food

Choose future-only saving or amendment of existing uses. Future-only changes do not alter old diary entries or existing recipe ingredients. Even a newly consumed portion of an old recipe still uses that recipe's stored ingredient snapshot until corrected.

Amending existing uses replaces this food in direct diary uses, recipe ingredients and historical recipe snapshots containing it. Other ingredients and the historical portion/weight/volume parameters are preserved. By contrast, amending a whole recipe applies its current whole definition. Unit conflicts or active Health exports can block a correction instead of partially applying it. [Correction details](CORRECTING_HISTORY.md) (German).

## 9. Understanding nutrients and missing data

- **Incomplete:** one or more contributions are unknown. A displayed numeric sum may be only a known part of the actual intake.
- **TR, <LOD, <LOQ:** source trace/detection-limit labels, not exact numeric zero.
- **Source unit unverified:** Friss cannot safely interpret a legacy/source unit. A displayed raw number must not be treated as a verified amount; affected Health export may be blocked.
- **Estimated:** external AI or supplied data is an estimate, not independently measured by Friss.
- **µg** means micrograms; JSON may use `mcg` internally. `1 mg = 1,000 µg`.

**Drinking water** is explicitly recorded water, including applicable recipe water additions. **Water in foods** is the remaining source-reported food water, kept separate so drinking water is not listed twice. BLS coffee/tea water does not automatically count as explicitly tracked drinking water. Neither a drink's entire volume nor a food's weight is assumed to be water. Food water may remain in grams.

In **Settings**, the missing-values option treats absent fields and trace/limit labels as assumed zero in calculations; it does not repair the source data. It is reversible and affects existing as well as new entries, recipe calculations, summaries and exports. Missing food identities/quantities or nonempty values with unverified units still need review. The daily audit deliberately continues to show the original gaps.

## 10. Statistics and daily audit

In **Statistics → Trends**, choose 7/30/90 days or a custom range up to 366 days, then select a tracked nutrient. The chart, sums, averages and day table follow that selection. Current daily targets for calories, protein, carbohydrates and fat appear as a dashed goal line when configured. They are today's settings, not historical goal records.

Days without usable entries remain gaps. Averages use days with calculated values, not automatically every calendar day. Incomplete days remain marked. Day boundaries follow the browser timezone and daylight saving changes.

**Statistics → Daily audit** is intended for a computer. Select a date or use previous/next/today. Each diary entry is a row and every tracked nutrient a column. Scroll horizontally/vertically; headers and entry names remain visible. Click a name to open details in a new tab.

- `0`: known zero. Hover to inspect small values beyond display rounding.
- Dash/orange: missing source value.
- Red: qualifier, unverified unit or incompatible unit; inspect the tooltip.
- `*`: a missing source value may be assumed zero elsewhere because of your setting.

The footer adds **known, verified compatible values** and counts gaps per column. Recipe ingredients are excluded; consumed portions are included. BAC is not an individual nutrient contribution and has no column. After editing a detail, reselect the day to refresh the audit. [Audit details](DAILY_AUDIT.md) (German).

## 11. Export to Apple Health

Friss's browser cannot write to Apple Health directly. The **Export** page prepares a daily file; a separately configured iPhone Shortcut must read it and log the samples in Health. No ready-to-install Health Shortcut is supplied.

1. Complete/review the diary day, then open Export.
2. Choose **Export day**. Friss reserves an immutable daily export.
3. Download/share the file to your Health-writing Shortcut.
4. The Shortcut reads `samples`, maps every `identifier` to its supported Health logging action, and uses each sample's **value, unit and timestamp**. Grant the required Health permissions on iPhone. Do not silently skip unsupported categories.
5. Only after all writes succeed choose **Confirm Health write** in Friss. Downloading a file alone is not success and Friss does not automatically verify Health.
6. After a failure or partial write choose **Export failed / uncertain** and inspect Health manually before any further export.

Export status distinguishes not exported, prepared, confirmed, uncertain/review, and changed since export. Unresolved entries, unverified BLS units and previous individual exports can block daily preparation. If missing-as-zero is enabled, export may contain explicitly flagged assumed zeros; otherwise missing values are not fabricated.

Daily samples use noon in the chosen day timezone. Alcohol grams and BAC are not exported as Health nutrition samples. Follow the units in the file rather than assuming they match the screen's display unit.

Editing, deleting, changing zero assumptions or restoring an old backup can make Friss and Health disagree. Friss never automatically deletes/rewrites old Health samples. Resolve those on iPhone before re-exporting; blindly repeating writes can double-count.

## 12. Settings

Use **Settings** for daily macro/calorie goals, missing-value assumptions, body/BAC parameters, drink quick-add definitions/images, search preferences, API-key access and backup/restore.

Quick-add presets can reference a food or recipe so all its nutrients are recorded. Upload an image to identify the tile; keep amounts and recipe links correct. Images fill small tiles, four across on Drinks. Updating an image does not change the food's nutrient content.

Under **Search terms and BLS synonyms**, create a phrase, choose its language, select the intended BLS food and save. A synonym can find a BLS food even without a matching name. Manage or forget learned selections there too. This changes suggestions, not BLS nutrient data or old meals. [Search preferences guide](SEARCH_PREFERENCES.md) (German).

Under **API for Shortcuts**, explicitly reveal/copy the existing API key. Use it in your Shortcut's Authorization header, not as your dashboard password or part of a shared URL. Hide it afterward; navigation/logout clears the displayed value. If no key is configured, it must be set on the server.

## 13. AI imports and iPhone Shortcuts

Friss does not run an external AI model or use a paid AI API on your behalf. Use your chosen AI app/Shortcut separately. There are three distinct formats:

| Workflow | Input and nutrient basis |
| --- | --- |
| Browser JSON import / `/json-import/preview` and `/commit` | `friss-meal-v1` items with database references or explicit nutrition basis (`100g`, `100ml`, or `total` as supported by the format). Review before saving. |
| One-step `POST /json-import` | `timestamp`, `original_message`, `ai`; model nutrients are **totals for the whole consumed meal**. |
| BLS `GET /bls/search`, `POST /bls/meals/preview`, `POST /bls/meals` | Search real BLS codes, then supply `items` with `bls_code` and `grams`. **Friss calculates nutrients.** |

Do not interchange these request formats or multiply meal-total nutrients by weight again. Requests use `Authorization: Bearer YOUR_API_KEY`; JSON POSTs use `Content-Type: application/json`. Timestamp needs a timezone, e.g. `2026-11-07T12:30:00+01:00`.

For one-step AI import, keep `ai` as the model's response text in the Shortcut; JSON serialization handles escaping. Server IDs are automatic. Retry the exact same request with the same timestamp/AI text to avoid duplicates. Changed data makes a new import rather than editing an existing one.

For BLS import, let the model identify foods, make HTTP searches in the Shortcut, give results back to the model, then submit only real codes and positive gram amounts. Preview first. The model does not automatically gain access to your private server merely because its URL is in a prompt. A batch creates one diary entry per food, not a saved recipe.

Optional original meal photos can be uploaded after a successful import to `PUT /entries/{id}/photos` as binary image files. A failed photo upload does not undo the meal. Keep the returned entry ID and retry the file upload. HEIC must first be converted to JPEG; static JPEG/PNG/WebP are supported, up to 15 MiB/40 megapixels each and 20 photos per entry. Identical bytes for the same entry are not duplicated.

Full examples: [AI Shortcut and photos](AI_SHORTCUT.md) · [BLS workflow and prompt](BLS_API.md) (German) · [Browser JSON format](JSON_IMPORT.md) (German) · [Example AI request](examples/ai-meal.json).

## 14. Backup and restore

In **Settings → Backup and restore**, choose **Download backup** and save the ZIP somewhere separate from your server. It contains data JSON, effective BLS foods, diary and recipe snapshots, manual foods, favorites, settings, search preferences, quick-add images, export status and archived original files/photos.

It does **not** contain passwords, API keys, `.env`, login sessions or application code. It is unencrypted personal data; keep it private. An Apple Health day export is not a backup.

To restore:

1. Select a compatible Friss ZIP and choose **Check backup**.
2. Review the preview; inspection changes nothing.
3. Choose **Restore data** and confirm replacement. Restore **replaces**, not merges, the current datasets and original/BLS files.
4. Friss keeps a pre-restore recovery ZIP under `data/recovery/`. After reload, check diary, recipes and settings before discarding your downloaded backup.

Server credentials remain as configured. Apple Health is not restored or modified; restored export flags describe the backup's time and may lag actual Health writes. Inspect Health before exporting again. Use the standard single-worker setup and avoid concurrent external database/file scripts during backup/restore. [Full backup guide and limits](BACKUPS.md).

## 15. Server setup and updates

For an existing installation, use the repository directory and run:

```bash
./update.sh
```

This updates the `server` branch, builds/restarts Docker and checks startup. If using a fork, synchronize its branch first. The updater's database/configuration backups are not a substitute for a complete downloadable ZIP or server backup.

For a new Debian/Docker installation, the basic administrator steps are:

```bash
git clone --branch server --single-branch https://github.com/philipptillmann/friss.git
cd friss
cp .env.example .env
mkdir -p data/bls data/originals
```

Edit `.env`: set a random API key of at least 32 characters, a server LAN/VPN bind IP and an unused port (default 8001). Configure a password with `python3 scripts/set-password.py`. Copy your compatible BLS JSON to `data/bls/`, then:

```bash
sudo chown -R 10001:10001 data
docker compose up -d --build
```

BLS source data is not bundled in Git; a compatible Friss backup can also restore the effective foods. Use the lowercase repository URL. The directory name of an existing installation may still be `Friss`.

Keep the service on your trusted LAN/VPN. Use HTTPS for access outside a trusted encrypted connection; do not simply forward the port to the public internet. For HTTPS set `FRISS_COOKIE_SECURE=true` as appropriate. Camera/file choices depend on browser; full PWA features require a secure context.

Changing password: run the password script and recreate the container; old sessions are invalidated. The password script does not rotate the API key. Keep `.env` and infrastructure backups separately.

## 16. Troubleshooting

Slow saves: v1.50.1 removes repeated full-history recipe/day reads and reduces refresh round trips/response size. Update, reopen the page and compare an ordinary BLS/manual/water entry on LAN versus VPN. Barcode providers, imports and OCR can add separate wait time. [Performance measurements and diagnosis](PERFORMANCE.md).

| Symptom | Check/action |
| --- | --- |
| Site unreachable | Server/Docker running, correct port/IP/hostname, VPN connected. Try the IP if local hostname resolution fails. |
| Container fails to start | Run `docker compose logs --tail=100`. A busy port requires a free `FRISS_PORT`; data permissions must allow UID 10001. Do not reset/delete data to fix startup. |
| API says login required | Set the Authorization header to `Bearer ` plus the API key. A browser session does not authenticate a separate Shortcut request. |
| Invalid JSON | Use the endpoint's correct format and let Shortcuts serialize dictionaries/text. Check reported line/column; do not add/remove brackets blindly. |
| No BLS results | Check that compatible BLS data was loaded. Try a shorter term or an explicit synonym; `/bls/search` reports total database count. |
| Product not found / online importer fails | Barcode may be absent from Open Food Facts, or source site unavailable/changed. Create a manual food or use another supported source. |
| Entry remains unresolved | Reopen it; check selected food, amount, g/ml basis and source units. Zero assumptions do not fix an unknown food or quantity. |
| Goals not visible | Save Settings, return to Home and reload if needed; verify you are on the same server URL/session. |
| Health export blocked or uncertain | Read its reason, complete entries/check units, and inspect existing Health samples before retrying. |
| Interface looks stale after an update | Reload/reopen the site. Home Screen icon changes may require removing/re-adding the web app; this does not delete server data. |

When reporting a problem, include app version, page, exact steps and the error text. Redact API keys/passwords and personal information from logs or screenshots.

## 17. Meal planning, fridge inventory and shopping

Use **Meal planner** to schedule saved food/drink recipes, portions and preparation notes. Mark **Prepared** to track meal prep; **Mark eaten** with the actual time creates the diary entry. Plans retain their saved recipe version. **Fridge** stores source-linked quantities and expiry reminders. **Shopping list** combines ingredients for your range and subtracts matching stock, with purchased checkboxes and manual items.

Under Settings, planning and inventory can be switched off independently without deleting their data. Shopping stays available. Stock quantities are maintained manually: eating and checking purchases do not change them. Backups include all new records. [Complete English/German workflow, boundaries and API](PLANNING.md).

## 18. Unfinished-entry inbox

Use **Inbox** to capture text, pictures or both with their original date/time. Unfinished items do not affect nutrition, statistics, BAC or Health. Open a draft, review originals and select a food or recipe with its amount/time to complete exactly one diary entry. Text and photos remain attached. Keep unknown amounts pending until you can complete them.

A Shortcut can POST timestamp/text/title to `/inbox`, then PUT picture files to its returned `photo_upload_url`. No nutrients, AI output or client UUID is needed. Identical retries avoid duplicates. Inbox data is included in backups. [Complete English/German instructions and API](INBOX.md).

## 19. Link barcodes to BLS

Choose **Barcode → BLS** when entering a meal or recipe ingredient. Scan/type the barcode; if unknown, search BLS, select a food and save the link first. Future scans use its BLS nutrients directly. Enter grams; normal Barcode still uses Open Food Facts.

Links can be changed/removed without altering existing entries. The chosen BLS profile is a substitute, not verified product data. [Complete bilingual guide and API](BARCODE_BLS.md).

## 20. Recipes as ingredients

Saved recipes/drinks can be ingredients of other recipes. In the parent recipe, search for the child or select Recipe/Drink as ingredient. Portions and fractions do not need a weight; grams require the child's finished weight, ml its volume. Only consuming the parent adds diary intake.

Child versions stay frozen. Edit amount in ingredient details, or remove/re-add to refresh the child or change units. Cycles are rejected; up to eight recipe levels are supported. Shopping expands to base foods. [Full guide and API](NESTED_RECIPES.md).

## 21. Refresh empty Open Food Facts nutrition

A red **!** beside the Open Food Facts tag means its original nutritional profile has no positive values (missing/all zero). Tap and confirm to refresh after fixing the product on Open Food Facts. Any direct OFF entry also has a **Refresh from Open Food Facts** button in details.

Only the selected entry/ingredient is recalculated at its saved amount/time. Failed fetches preserve old values; prior revisions are archived. Existing recipe consumption snapshots and Health samples are not rewritten. [Full guide and API](OFF_REFRESH.md).

## 22. Open Food Facts vitamins and minerals

OFF imports include supported vitamins, minerals, cholesterol and unsaturated fats when present. Existing entries can gain them through **Refresh from Open Food Facts** in details; new entries use the expanded mapping automatically. Old snapshots do not silently change when viewed.

Values use the source per-100-g basis and consumed gram weight. Do not assume supplement quantities are per tablet. [Full bilingual explanation and example product](OFF_MICRONUTRIENTS.md).

## 23. Manual barcodes and label reference amounts

Manual foods can store barcodes, typed or photographed. Normal barcode capture checks these before Open Food Facts and uses the matched food's g/ml basis. Explicit Barcode → BLS stays separate; previous entries keep their snapshots.

Photograph/upload a label in Manual. Barcode/name remain; review OCR and save. For per-tablet labels explicitly enter a known reference such as 6 g; values normalize to 100 g, so logging 6 g reproduces the label amount. No weight/density is inferred. [Full bilingual guide and API](MANUAL_BARCODES_OCR.md).

## 24. Recover a text-only OCR result

If OCR returns text but no nutrients, read the specific reason and confirm the actual reference amount. The recognized-text section opens automatically. Compare/correct its editable text against the package, then press **Reprocess text**; no new photo is needed. Explicit kcal now wins over a separate kJ line.

Missing units, unclear decimals and < / > values are not guessed. Name/barcodes remain; review the filled fields before saving. [Detailed recovery guide and API](OCR_RETRY.md).

## 25. Browse and search the complete diary

Open **Journal** in the navigation to see logged meals and drinks from every date, newest first. Search saved food names in either language, descriptions, notes, original AI messages or barcodes. Matching ignores case and accents; multiple words must all occur. Blank search shows the entire diary. **Previous / Next** browse 50 results at a time; the count covers all matching entries, including older records beyond the daily list’s 1,000-entry limit.

Each row shows date/time in your browser’s timezone, source tag, amount, available calories and processing/Health status. Click the name to open the existing detail screen and edit, copy or delete using its normal controls. **Back to journal** preserves your search and page; results refresh when you return. Use **Refresh** after changes made in another browser. Recipe-definition ingredients remain on their recipe pages; logged recipe portions appear in the journal. Unfinished inbox captures appear after conversion into diary entries.

The search uses the local Friss dataset, so it works without internet when Friss is hosted on your laptop. It does not search the external food databases or change your nutritional totals. [Guide and API](JOURNAL.md).

## 26. Bakery foods

Enable **Settings → Bakeries → Enable bakery page**, then save. **Bakeries** appears in the menu. It is off by default. Turning it off hides the page and keeps all saved foods/entries; they remain usable in normal food search.

Choose **Load Moss range** to browse the published breads and rolls. Filter by product/bakery name and expand **Nutrition per 100 g**. **Review and import** checks the actual product page and opens editable nutrient fields. You can also paste a Moss product link. Review, adjust names and explicitly save; browsing/import preview does not create food or diary records. Salt is converted to sodium and missing nutrients remain unknown.

Saved products show source links and retrieval dates. **Use as meal** opens capture with the food selected; enter grams and time, then save. **Use as recipe ingredient** opens Recipes; select/create a recipe and save the ingredient quantity. Imported foods are also found by product/bakery name in the shared search with a bakery tag.

Use **Edit** or **Reload source values**, review and choose the existing save options: future entries only, or explicitly correct previous uses. There are no scheduled website refreshes. **Create manually** supports other bakeries: fill bakery name, HTTPS source link, food name and known per-100-g nutrients. Automated website extraction currently supports Moss only.

Saved foods, source metadata and the toggle are part of ZIP backups and work in your laptop installation offline. Catalogue/source refresh needs internet. No piece weight is guessed from a product name; amounts are entered in grams. [Detailed guide and API](BAKERIES.md).

## 27. Recipe version history

Recipes and drinks keep one name/identity with numbered versions. Before first use, edits are a **Draft v1**. Logging a meal freezes the complete definition: ingredients and their source snapshots, quantities, nutrients, servings, finished weight/volume, additions and notes. Logging it again unchanged reuses that version. Later edits to ingredients or recipe fields become the next draft; several edits before its first use stay in that draft.

On Recipes/Drinks, select a recipe and open **Version history**. **View version** shows frozen ingredients and whole-recipe nutrition without editing the archive. Logged meals show their version in the daily list, Journal and details; details can open the same frozen view. When adding a recipe meal or nested recipe ingredient, choose **Current recipe** or a frozen version under **Version to use**. Old versions use their own servings/weight/volume even if today's recipe changed or has incomplete ingredients.

Existing meals keep their version. **Save and correct previously logged entries** remains an explicit correction: old archives are retained and affected meals reference corrected content. The same applies to retrospective manual-food corrections. Health samples on the iPhone are not rewritten. Copies keep the original version; planned meals freeze the saved planned definition when marked eaten, so their version numbers follow first preservation order. Duplicating a recipe starts a separate history.

Legacy history is recovered from actual existing meal snapshots. Version labels alone do not mark Health exports as changed. ZIP backups include history; use v1.50.0 or newer when restoring. Edits before a version's first use are not individually archived. [Details and API](RECIPE_VERSIONS.md).
