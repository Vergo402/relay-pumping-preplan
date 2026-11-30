# Relay Pumping Pre-plan

This repo is one HTML page that plans a long supply line lay for Yorktown Heights Fire District (YHFD). A repo is a project folder that Git tracks. Git saves each version of the files.
The user traces a hose route on a map. The page reads the ground height along the route. It then shows the hose, the climb, the relay engines, and the pump discharge pressure (PDP) for each engine.
The plan has three parts: Find, Calculate, and Carry. Only Calculate is built. This repo holds Calculate.
Status: pilot v0.30. Alex approved the v0.2 direction. No field check is done yet. The history of each version, v0.3 to v0.30, is in `docs/handoff-2026-11-24.md`.
The GitHub repo is public (Alex, 2026-11-27). Its name is relay-pumping-preplan (renamed from yhfd-relay-calculator). The folder on this Mac keeps the old name. Live page: https://vergo402.github.io/relay-pumping-preplan/ . `.github/workflows/pages.yml` builds and publishes it after each push to main. Do not put secrets or personal data in this repo.

## Files

| Path | Content |
|---|---|
| `src/calculator.html` | The page source. Markup, styles, and two scripts: `core` (hydraulics) and `appjs` (map and screen). |
| `build.py` | Puts Leaflet, the district boundary, and the hydrant list into one HTML file. It adds a town hydrant only when no county hydrant is in 50 ft (1,378 added). |
| `data/fire-districts.geojson` | 60 named Westchester fire district boundaries. Yorktown Hgts FD is id 253. |
| `data/hydrants.json` | 22,499 hydrants, all of Westchester County. 823 have the YHFD code `YKTWN`. The county list is not complete: Hartsdale FD has 3, Fairview FD 24, Peekskill FD 1. |
| `data/hydrants-greenburgh.json` | 1,813 Town of Greenburgh hydrants in service, with the code `TOG`. |
| `scripts/fetch_hydrants.py` | Gets the hydrant list again from the county. |
| `scripts/fetch_greenburgh_hydrants.py` | Gets the town hydrants again from the Town of Greenburgh. |
| `scripts/fetch_districts.py` | Gets the district boundaries again from the county. |
| `tests/test_core.js` | 70 math checks: against the chauffeur chart, for the road draft, and for dual 3 inch lines. Runs in Node. |
| `tests/test_ui.py` | 330 page checks in Chrome through Playwright. No internet needed. |
| `package.json` | Version 0.30.0. It holds the `build`, `test`, and `test:ui` commands. |
| `docs/handoff-2026-11-24.md` | The handoff notes: open items and history. |
| `docs/mockups/` | The mockups that Alex accepted. A build must match its mockup. |
| `dist/` | Build output. Git ignores it. |
| `out/` | Test output. Git ignores it. |
| `node_modules/` | Leaflet 1.9.4, the map library. Git ignores it. |
| `.venv/` | The Python virtual environment for Playwright. Git ignores it. |

Leaflet is a map library. Node runs JavaScript outside a browser. Playwright is a tool that drives a browser for a test.

## Commands

One-time setup. Run each step in the repo folder.

1. Run `npm install`. This gets Leaflet. npm is the package tool for Node.
2. Run `python3 -m venv .venv`. This makes a virtual environment, a private folder for Python packages.
3. Run `.venv/bin/pip install playwright`.

Homebrew Python blocks a global pip install. For this reason Playwright lives in `.venv/`.
No Playwright browser download is necessary. The page test uses the installed Google Chrome.

| Command | Result |
|---|---|
| `python3 build.py` | Writes `dist/Relay Pumping Pre-plan.html`. |
| `npm test` | Builds, then runs the 70 math checks. |
| `npm run test:ui` | Builds, then runs the 330 page checks. It calls `.venv/bin/python`. |

Set `CHROME_PATH` to the Chrome program if Playwright cannot find Chrome. On 2026-11-29, 70 of 70 math checks and 312 of 312 page checks passed for v0.28 on Linux with Google Chrome 158, in a cloud session. In a cloud session, set `CHROME_PATH=/usr/bin/google-chrome`. On the same day, 70 of 70 math checks and 312 of 312 page checks also passed for v0.28 on macOS with Google Chrome. For v0.29, 70 of 70 math checks and 317 of 317 page checks passed on macOS with Google Chrome on 2026-11-29. For v0.30, 70 of 70 math checks and 330 of 330 page checks passed on macOS with Google Chrome on 2026-11-29.

## Rules

1. Show the plan first. Wait for Alex to approve it before each change.
2. Do not change `src/calculator.html`, the hydraulic rules, or the data files. Change them only when Alex asks for it in that session.
3. Never write to the OneDrive YHFD folder. Alex uses this copy: `~/Library/CloudStorage/OneDrive-Personal/02 - YHFD (Yorktown Heights Engine Co 1)/Operations/Water Supply Pre-Plans/Relay Pumping Pre-plan.html`
4. Keep the repo out of OneDrive. OneDrive sync caused problems for Alex before. Code lives in `~/Developer`.
5. Do not make `MEMORY.md` files. Put lasting facts in this file.
6. Write all documents in ASD-STE100. This is a controlled form of English with short, plain sentences.
7. Use plain language. Define each technical term the first time you use it.
8. After a build, check the SHA-256. The SHA-256 is a fingerprint of a file. It must equal the recorded value below.
9. Change the recorded value only when Alex approved a source change. Then record the new value here.

Recorded SHA-256 of `dist/Relay Pumping Pre-plan.html`: `5135442daa45ee443b942073aebebe345370845badc0bf6d545e92afe38c8187`
This is the v0.30 build. Older values are in `docs/handoff-2026-11-24.md`. On 2026-11-29 the copy Alex uses in OneDrive is the v0.29 build, `Relay Pumping Pre-plan.html`. Claude replaced that copy twenty-four times (v0.3, v0.4, v0.6 to v0.10, and v0.13 to v0.29), each on a direct request from Alex. Rule 3 still applies.

## Hydraulic rules

All values come from the YHFD chauffeur reference chart (PDF).

- Friction loss, one rule: `C x (GPM/100)^2` PSI for each 100 ft. C = 0.08 for 5 inch hose and 0.2 for 4 inch hose.
- Dual 3 inch lines: the chart says to divide the total flow in half and to calculate for one 3 inch line (C = 0.8). This equals C = 0.2 on the total flow.
- The chart table values are the formula values, rounded for the pump panel (Alex, 2026-11-27). The page does not use the table.
- Values for each 100 ft at 500, 750, 1,000, 1,250, 1,500, and 2,000 GPM: 2, 4.5, 8, 12.5, 18, 32 for 5 inch. 5, 11.25, 20, 31.25, 45, 80 for 4 inch and dual 3 inch lines.
- Maximum pressure for 3 inch hose: 250 PSI (Alex, 2026-11-26). This value is not in the chart.
- Climb: 0.5 PSI for each foot.
- Maximum LDH pressure: 200 PSI. The page warns when a downhill run goes above it.
- Minimum pressure in the hose at each point: 10 PSI.
- Intake pressure to hold at each engine: 20 PSI (setting: 20 or 50).
- Maximum PDP: 185 PSI (setting: 150, 175, 185, or 200). The chart has Max Relay Distance values for 150 and 200 PSI only.
- Minimum PDP: 50 PSI, a pump at idle.
- PDP always rounds up to the next 5 PSI (Alex, 2026-11-27). 31 gives 35. 30 stays 30. A pump operator can set a pressure to about 5 PSI.
- Hose length: map distance and slope, plus a slack allowance (setting, 10% default).
- Ground height: one sample each 25 ft, 400 samples maximum for a route.

Relay placement: the page finds the fewest engines at the maximum PDP.
It then lowers the pressure to the lowest equal value that keeps that engine count.
The user can drag a relay engine. The page then shows the PDPs for that position and flags a limit that is broken.

## Decisions Alex made

- Calculator pilot first, before the district screen.
- Show 500, 750, and 1,000 GPM together. (v0.8 changed this list. See the decisions for v0.8.)
- The product is a tool to plan, plus printed cards.
- Hydrants come from public county data.
- A reverse lay / forward lay selector with no default. The user picks one for each new route.
- The lay sets the click order. Reverse: attack engine first, water source last. Forward: the opposite.
- The lay sets which engine lays each hose section. The page shows the lay order.
- Hard limit: no hose section is longer than the supply hose on one engine. The page adds relay engines to hold it.

The route points are always stored in water order: source first, attack engine last.

Decisions for v0.3 (Alex, 2026-11-26):

- Any Westchester district can be selected. From v0.16 the page starts on "Select district", with no default. The page keeps the YHFD chart rules. From v0.19 the name is "Relay Pumping Pre-plan" and the page text does not say YHFD.
- After the address search, the page drafts a route from the nearest hydrant by road to the address. The user edits the draft.
- The draft shows only when the route is empty. With no road or no hydrant in 1 mile, the user traces by hand.
- The page holds all county hydrants. The picker lists the 60 named districts.

Decisions for v0.4 (Alex, 2026-11-26):

- A user can save the page to a device and set their own defaults.
- The 5 defaults are: hose size, maximum PDP, intake pressure, slack, and hose on each engine. The lay and the district are never defaults. (v0.10 removed the friction basis. v0.16 removed the district.)
- Three layers, and a later layer wins: the built-in YHFD values, the values in a saved copy of the page, and the values saved in the browser.
- Clear sets the settings back to the defaults. A plan file keeps its own settings.
- A saved copy uses its own browser storage keys.

Decisions for v0.6 (Alex, 2026-11-26):

- Add the Town of Greenburgh hydrants to the page. Keep all county hydrants.
- Research on 2026-11-26 found no public hydrant data for Peekskill, Buchanan, Ossining, or Harrison. OpenStreetMap is not useful.
- Croton Falls FD and South Salem FD say that they have no standard hydrants. Their zero count is correct.

Decisions for v0.7 (Alex, 2026-11-26):

- Dual 3 inch lines are a supply hose option. YHFD does not carry dual 3 inch lines. Other departments can.
- With dual lines, the hose setting means the length of dual line that one engine lays. The page does no division.
- When the address point is less than 100 ft from the road, the road draft stops on the road.
- The user can drag the S and A markers. S snaps to a hydrant in 75 ft.
- The chart is in the YHFD folder: `Operations/Apparatus & Equipment/yhfd-chauffeur-reference-chart.pdf`. Read only.

Decisions for v0.8 (Alex, 2026-11-26):

- The page shows 500, 750, 1,000, 1,250, 1,500, and 2,000 GPM. The six-flow list is the reading that Claude made of the request. Alex has not confirmed it.
- The card prints 500, 1,250, and 2,000 GPM. It stays on one letter page.
- When the selected flow is not on the card, the card map and profile show 1,250 GPM.
- A long card makes the card map shorter, from 3.15 inch down to 1.8 inch. Claude added this rule to keep one page.
- The card shows one block for each flow (Alex, 2026-11-27): a large GPM label, only the engines that the flow needs, one large PDP for each engine, and one arrow for each hose section. The arrowhead is where the engine stops and pumps.
- The card does not show "ft out" or the climb for each section. The planner on the screen keeps them.
- An Impeccable critique of an earlier draft is in `.impeccable/critique/` on this Mac. Git does not track that folder. Its main lesson: black marks only, because a photocopy loses colour and small marks.

Decisions for v0.9 (Alex, 2026-11-27):

- The address search only finds the address. It makes no route.
- Step 2, "Set up the lay", holds the water source type, the lay, and the settings (six in v0.9, five from v0.10). The user sees them before a draft.
- The page drafts only on the "Draft route by road" button. The water source type and the lay start empty.
- A road draft is 5,280 ft maximum by road. Before v0.9 the limit was a search box, and a draft could be longer.
- For a draft site, a tanker dump site, or other, the user clicks the source on the map. The page drafts by road from that point. Claude added this.
- These decisions replace two v0.3 decisions: the draft after the address search, and the box of 1 mile.

Decisions for v0.10 (Alex, 2026-11-27):

- The chart table is "2 am fireman math": the formula, rounded for the pump panel. This closes chart conflict 2 in the handoff notes.
- A PDP always rounds up to the next 5 PSI.
- A card printed to PDF gets the file name `YY-MM-DD_Plan Name_Address`. The plan file keeps the found address.
- The page has one friction rule and no selector. Claude read the answer from Alex as a yes to this. Alex has not said the word yes.

Decisions for v0.11 to v0.15 (Alex, 2026-11-27). All came from an Impeccable critique. The report is in `.impeccable/critique/`.

- A card block shows a flow only when the flow needs 5 relay engines or fewer.
- With 6 or more relay engines, the block says "Not practical as a relay" and gives the real count. It shows no PDP and no arrows.
- The limit is a fixed value, `CARD_MAX_RELAYS`. It is not a setting. The planner screen still shows all engines.
- v0.12: the card map fits the route with 20 px of padding. The card shows the engine markers at 70% size. The mockup is in `docs/mockups/`.
- v0.13: when a route result exists, the four setup sections fold to one line each. Each engine row shows a large PDP. A phone scrolls to the result.
- v0.14: Clear asks first. Route handles are larger. A click on a point offers "Remove point". Flow rows work from the keyboard. The pressure demand box is gone.
- v0.15: the hose lay order table has one line for each lay. On a phone the map layer list starts closed. No real phone check is done.
- v0.16 (direct request, not the critique): the setup lines are always folded, one open at a time, with an animation. District, source type, and lay are required and show red until set. PDP is 14 px, square points 12 px. The map has a one-level Undo. Details are in the handoff notes.
- v0.17 (Impeccable live mode): each engine PDP sits in a grey box. A gear in the header opens a Settings view with "My defaults" and "Rules this page uses". The planner does not show them. On a desktop the header stays in view. v0.18 (bug fix): the print step does not fit the card map again, because that made the street map print blank. v0.19: Alex renamed the product and the file to "Relay Pumping Pre-plan". "YHFD defaults" reads "built-in defaults". The storage keys and the plan file id keep the old names. v0.20 (Impeccable live mode): each setup row starts with a mark. A done step shows a green check. The first step that is not done is a solid blue row. Red still means a required choice is missing. v0.21 (direct request): all four setup steps are required and red until done, so no row is blue. The route buttons read "Auto draw route to closest hydrant" (or "to water source" for a source that is not a hydrant) and "Manually draw route". A route needs an address or a plan name first. The setting label reads "Intake pressure residual". v0.22 (Impeccable live mode): the "Hose slack allowance" label has a "?" button. Its help text opens on hover, focus, or a click. v0.23 (direct request): Settings has a report form, "Problems and ideas". It needs no account. The page sends the report to a helper, a Google Apps Script on Alex's Google account (`helper/Code.gs`, published with `clasp`). The helper makes a GitHub issue with the label `from the page`. The GitHub key is the script property `GITHUB_TOKEN`, never in the repo. Limits: 1,000 characters, 20 reports each day, a hidden trap field. v0.24 (direct request): the page always starts empty. It saves no work in the browser. Only "My defaults" stay. A plan file is the way to keep a plan. v0.25 (direct request): the map layer list has a title and a close button. The layers button opens it again. It starts open on a computer and closed on a phone. The card preview bar has "Map shows" with 500, 1,250, and 2,000 GPM. The card map, the profile, the "On the map" mark, and a "Map: N GPM" tag follow it, and the print matches. The card starts on the planner flow (1,250 GPM when that flow is not on the card). Back to planner gives the planner flow again. v0.26 (Alex, 2026-11-28, approved plan and mockup): the map has a layer "Water mains (Yorktown, zoom in)". It starts off. At zoom 16 or closer the page reads the mains live from the Town of Yorktown layer `https://services3.arcgis.com/eV8mfscEDwBdWYoS/arcgis/rest/services/Water_Utilities/FeatureServer/27`. The page sends read requests only: that layer lists edit rights, so never write to it. Line width shows the pipe size. The card never shows the mains. No main data is in the repo, because the layer has no licence text. The hydraulic rules did not change. v0.27 (Alex, 2026-11-29, approved plan and mockup): the layer reads "Water mains (zoom in)" and has ten sources: Yorktown, Cortlandt, Montrose, Somers, Greenburgh, Yonkers, Bronxville, Tuckahoe, Rye Brook, and Sleepy Hollow. The table `MAINS_SRC` in the page holds each address, map box, and field name. The page reads only the sources whose box meets the map view, with read requests only. The popup names the owner and shows a material or a street only when the source gives one. A map popup stays clear of the zoom buttons. The addresses and the limits are in the handoff notes. v0.28 (Alex, 2026-11-29, approved plan): four fixes from the adversarial review of 2026-11-29. (1) The page never shows a result for a route that it does not belong to. While the page reads ground heights, and after a failed read, the result, the engine markers, and the profile do not show, and Make card is disabled. A failed read shows "No result for this route" with a Try again button. (2) The card prints each caution in its flow block, in black: a downhill run above the hose limit, a section longer than the hose on one engine, and relays moved by hand. One function, `cautions`, gives the text to the planner and to the card. A card with cautions in all three blocks can need a second page. (3) Clear also removes the plan name and the notes. (4) The engine markers do not drag on the card preview. The hydraulic rules did not change. Alex, 2026-11-29: "The PDP is a minimum needed to get the flow. If PDP can be increased without dropping intake pressure below 20 PSI, then it is OK." The rules list says this. The card footer says "Each PDP is a minimum." Alex, 2026-11-29: "reduce the rules in the bottom". The card footer now holds the settings and the safety text only: hose, maximum PDP, intake, slack, hose on each engine, "Each PDP is a minimum", the source flow note, and "Planning aid only". The card does not show the friction and climb rules, the lay explanation, or the data sources. The Settings view keeps them. When a card is too long with the map at 1.8 inch, the Notes box loses its 0.45 inch minimum height. The review report is at https://claude.ai/artifact/JRnTugokrY7S31cm29eUsh . The review items that stay open are in the handoff notes. v0.29 (Alex, 2026-11-29, approved plan and mockup): review item M4. The page checks each value in a plan file when the file opens. A setting that is not valid uses the default. A lay, a source type, or a relay position that is not valid is not used. The status line names each value that was not valid. The hydraulic rules did not change. The mockup is `docs/mockups/v0.29-plan-file-status.png`. v0.30 (Alex, 2026-11-29, approved plan and mockup): a popup, "What is new", lists the updates, newest first, from v0.26. It opens one time for each version in each browser. The version in the header opens it again. The browser keeps one seen mark for each version and no plan data. The hydraulic rules did not change. The mockup is `docs/mockups/v0.30-whats-new.png`. Standing rule: with each new version, add one section at the top of that list (`#news` in `src/calculator.html`). Its version must equal the version in the header.

## Data sources

In the table, `...` means the county server base: `https://giswww.westchestergov.com/arcgis/rest/services`

| Data | Source | Notes |
|---|---|---|
| Ground height | USGS 3DEP `https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/getSamples` | 1 metre LiDAR grid here. Values in metres. Fallback: `https://epqs.nationalmap.gov/v1/json`. |
| Hydrants | `https://giswww.westchestergov.com/arcgis/rest/services/DataHub_Infrastructure/MapServer/147` | County date: October 5, 2015. No flow values. |
| Hydrants, Town of Greenburgh | `https://services5.arcgis.com/7CI4QzLwCwxDf9WB/arcgis/rest/services/WaterDistributionSystem_V3/FeatureServer/32` | Owner: Town of Greenburgh GIS. Edited 2026-11-24. No flow values that the page can use. No licence text. |
| Street map | `.../WestchesterCountyBasemap_WGS84/MapServer` | Tiles. |
| Aerial photo 2025 | `.../MappingWestchesterCounty_AerialPhoto2025/MapServer/export` | Image export. |
| 2 ft contours | `.../2FtContours_WGS84/MapServer` | Tiles from zoom 18 only. |
| Driveways and buildings | `.../DataHub_BasemapPlanimetrics/MapServer` layers 10 and 5 | Driveways are polygons. 10,140 in the district box. Useful for the Find part. |
| Address search | `.../geocoding/GeocodeServer/findAddressCandidates` | County geocoder. The page sends the district box as `searchExtent` (JSON form). |
| Fire districts | `.../Datahub_Boundaries/MapServer/153` | 64 records. The build keeps the 60 named districts. |
| Roads | `.../MappingWestchesterCounty_Roads/MapServer/11` | Street centerlines. The page reads them live for the road draft. 1,000 records for each request. |
| Topo map | `https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer` | Tiles to zoom 16. |

The page needs an internet connection. Both servers allowed requests from a page opened as a local file.

## Answers to open items

- **Open item 1, hose loads (Alex, 2026-11-25):** each YHFD engine carries 1,500 ft of 5 inch supply hose.
- **Open item 2, relay pressure policy (Alex, 2026-11-26):** the department maximum PDP for relays is 200 PSI.
- **Page defaults (Alex, 2026-11-26):** the page plans with 1,000 ft on each engine and 185 PSI maximum PDP. Alex said that these values and the two facts above are all true.
- Do not change the built-in defaults without Alex's approval.

## Open items and history

Open items and history are in `docs/handoff-2026-11-24.md`. Read that file before you plan new work.
