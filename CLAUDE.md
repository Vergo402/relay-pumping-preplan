# Relay Pumping Pre-plan

This repo is one HTML page that plans a long supply line lay for Yorktown Heights Fire District (YHFD). A repo is a project folder that Git tracks. Git saves each version of the files.
The user traces a hose route on a map. The page reads the ground height along the route. It then shows the hose, the climb, the relay engines, and the pump discharge pressure (PDP) for each engine.
The plan has three parts: Find, Calculate, and Carry. Only Calculate is built. This repo holds Calculate.
Status: pilot v1.0. The version after v0.37 is v1.0 (Alex, 2026-12-04: "Label this version 1.0"). No v0.38 was published. Alex approved the v0.2 direction. No field check is done yet. The history of each version, v0.3 to v0.37, is in `docs/handoff-2026-11-24.md`.
The GitHub repo is public (Alex, 2026-11-27). Its name is relay-pumping-preplan (renamed from yhfd-relay-calculator). The folder on this Mac keeps the old name. Live page: https://vergo402.github.io/relay-pumping-preplan/ . `.github/workflows/pages.yml` builds and publishes it after each push to main. Do not put secrets or personal data in this repo.

## Files

| Path | Content |
|---|---|
| `src/calculator.html` | The page source. Markup, styles, and two scripts: `core` (hydraulics) and `appjs` (map and screen). |
| `build.py` | Puts Leaflet, the QR code script (`qrcode-generator`), the district boundary, and the hydrant list into one HTML file. It adds a town hydrant only when no county hydrant is in 50 ft (1,378 added). |
| `data/fire-districts.geojson` | 60 named Westchester fire district boundaries. Yorktown Hgts FD is id 253. |
| `data/hydrants.json` | 22,499 hydrants, all of Westchester County. 823 have the YHFD code `YKTWN`. The county list is not complete: Hartsdale FD has 3, Fairview FD 24, Peekskill FD 1. |
| `data/hydrants-greenburgh.json` | 1,813 Town of Greenburgh hydrants in service, with the code `TOG`. |
| `scripts/fetch_hydrants.py` | Gets the hydrant list again from the county. |
| `scripts/fetch_greenburgh_hydrants.py` | Gets the town hydrants again from the Town of Greenburgh. |
| `scripts/fetch_districts.py` | Gets the district boundaries again from the county. |
| `tests/test_core.js` | 129 math checks: against the chauffeur chart, for whole hose lengths, for the road draft, for dual 3 inch lines, for pump capacity, and for the card code. Runs in Node. |
| `tests/test_ui.py` | 467 page checks in Chrome through Playwright. No internet needed. |
| `package.json` | Version 1.0.0. It holds the `build`, `test`, and `test:ui` commands. |
| `docs/handoff-2026-11-24.md` | The handoff notes: open items and history. |
| `DESIGN.md` | The design record of the page: colours, type, layout, components, and 18 known inconsistencies. Impeccable wrote it from the v0.31 page on 2026-11-30. Alex has not reviewed it. |
| `docs/user-guide.html` | The source of the user guide: page 1 for the officer, page 2 for the chauffeur. Print it to `docs/Relay Pumping Pre-plan - User Guide.pdf` with Chrome. It names the page version. Update it when a page label changes. |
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
| `npm test` | Builds, then runs the 129 math checks and the 13 helper checks (`tests/test_helper.js`). |
| `npm run test:ui` | Builds, then runs the 467 page checks. It calls `.venv/bin/python`. |

Set `CHROME_PATH` to the Chrome program if Playwright cannot find Chrome. For v1.0, 129 of 129 math checks, 13 of 13 helper checks, and 467 of 467 page checks passed on macOS with Google Chrome on 2026-12-04. In a cloud session, set `CHROME_PATH=/usr/bin/google-chrome`. Older results are in `docs/handoff-2026-11-24.md`.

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

Recorded SHA-256 of `dist/Relay Pumping Pre-plan.html`: `14e08e230d98f53f0b3f5e2766e15180f25c86947ef9b0de6eedf9e21a23c01f`
This is the v1.0 build, made on 2026-12-04. Alex approved this value on 2026-12-04 ("Yes record commit and push"). Claude committed and pushed it on 2026-12-04, and the live page had this SHA-256. The New Canaan fork is v1.0 from the same day, a version label only (it has no water main layer). The v0.37 value was `71c2efb9d34b71e1fff41516aab9a263a64ce5f1bf292a4bbe2f2a54bb8c7d4e`. Claude committed and pushed v0.37 on 2026-12-04, on a direct request from Alex. The v0.36 value was `6f90bb03b8a8c114b697aa8311521cba3320dc9f6a4f83ad2a08110399a63f4e`. Older values are in `docs/handoff-2026-11-24.md`. On 2026-12-04 the copy Alex uses in OneDrive is the v1.0 build, `Relay Pumping Pre-plan.html`. Claude replaced that copy thirty-two times (v0.3, v0.4, v0.6 to v0.10, v0.13 to v0.34, v0.36, v0.37, and v1.0), each on a direct request from Alex. Rule 3 still applies.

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
- Hose length (v0.37, Alex, 2026-12-04): supply hose comes only in whole 100 ft lengths. Each hose section, from one engine to the next, is a whole number of lengths. The friction loss and the "Lays" label use that same number.
- For a section with G ft of ground (map distance and slope) and the slack setting s (10% default): hose = the larger of (G x (1 + s), to the nearest 100 ft) and (G x (1 + s/2), up to the next 100 ft). Alex: "Nearest 100, keep half the slack". A 0.5 ft tolerance guards against map noise. `RelayCore.hose100` holds the rule.
- Engines can stop at each point of the route. Between two engines the page spreads the extra hose evenly for the pressure at each point.
- Ground height: one sample each 25 ft, 400 samples maximum for a route. From v0.35 the page rounds each route point to 6 decimal places before it makes the samples, as the card code does.
- Pump capacity (v0.31, optional): with no pump capacity the page makes no check. This is the main mode. Each pump and the water source can then give each flow.
- With a pump capacity (750 to 2,500 GPM), the page uses the NFPA 1901 rating points: 100% to 165 PSI net pump pressure, 70% at 200 PSI, 50% at 250 PSI.
- Between the rating points the page uses a straight line (Alex, 2026-11-30). This line is a page rule. No published rule exists for it.
- Net pump pressure: PDP minus the intake pressure setting. At a source that is not a hydrant, the page uses the PDP. The draft height is not included (stage 2).
- With a pump capacity, the automatic layout holds each PDP at a value where the pump gives the flow. It adds relay engines when necessary (Alex, 2026-11-30: "as the engine's pump GPM is changed by the user, update the number of engines needed"). The pump limit rounds down to 5 PSI. This replaces the first decision, "Caution only".
- A flow above a pump rating does not change the layout. It gets a caution: more relay engines do not help, because each engine passes all of the water.
- A layout moved by hand keeps its positions. The pump check then gives a caution, true only at the PDP shown.
- The attack engine has one check: the flow is not above its rating.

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

The decisions for v0.3, v0.4, and v0.6 are in `docs/handoff-2026-11-24.md` (moved on 2026-12-03).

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
- An Impeccable critique of an earlier draft is in `.impeccable/critique/` on this Mac. Git does not track that folder. Its main lesson: black marks only, because a photocopy loses colour and small marks. v0.34 changed this for the engine boxes only.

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
- v0.17 (Impeccable live mode): each engine PDP sits in a grey box. A gear in the header opens a Settings view with "My defaults" and "Rules this page uses". The planner does not show them. On a desktop the header stays in view. v0.18 (bug fix): the print step does not fit the card map again, because that made the street map print blank. v0.19: Alex renamed the product and the file to "Relay Pumping Pre-plan". "YHFD defaults" reads "built-in defaults". The storage keys and the plan file id keep the old names. v0.20 (Impeccable live mode): each setup row starts with a mark. A done step shows a green check. The first step that is not done is a solid blue row. Red still means a required choice is missing. v0.21 (direct request): all four setup steps are required and red until done, so no row is blue. The route buttons read "Auto draw route to closest hydrant" (or "to water source" for a source that is not a hydrant) and "Manually draw route". A route needs an address or a plan name first. The setting label reads "Intake pressure residual". v0.22 (Impeccable live mode): the "Hose slack allowance" label has a "?" button. Its help text opens on hover, focus, or a click. v0.23 (direct request): Settings has a report form, "Problems and ideas". It needs no account. The page sends the report to a helper, a Google Apps Script on Alex's Google account (`helper/Code.gs`, published with `clasp`). The helper makes a GitHub issue with the label `from the page`. The GitHub key is the script property `GITHUB_TOKEN`, never in the repo. Limits: 1,000 characters, 20 reports each day, a hidden trap field. v0.24 (direct request): the page always starts empty. It saves no work in the browser. Only "My defaults" stay. A plan file is the way to keep a plan. v0.25 (direct request): the map layer list has a title and a close button. The layers button opens it again. It starts open on a computer and closed on a phone. The card preview bar has "Map shows" with 500, 1,250, and 2,000 GPM. The card map, the profile, the "On the map" mark, and a "Map: N GPM" tag follow it, and the print matches. The card starts on the planner flow (1,250 GPM when that flow is not on the card). Back to planner gives the planner flow again. v0.26 (Alex, 2026-11-28, approved plan and mockup): the map has a layer "Water mains (Yorktown, zoom in)". It starts off. At zoom 16 or closer the page reads the mains live from the Town of Yorktown layer `https://services3.arcgis.com/eV8mfscEDwBdWYoS/arcgis/rest/services/Water_Utilities/FeatureServer/27`. The page sends read requests only: that layer lists edit rights, so never write to it. Line width shows the pipe size. The card never shows the mains. No main data is in the repo, because the layer has no licence text. The hydraulic rules did not change. v0.27 (Alex, 2026-11-29, approved plan and mockup): the layer reads "Water mains (zoom in)" and has ten sources: Yorktown, Cortlandt, Montrose, Somers, Greenburgh, Yonkers, Bronxville, Tuckahoe, Rye Brook, and Sleepy Hollow. The table `MAINS_SRC` in the page holds each address, map box, and field name. The page reads only the sources whose box meets the map view, with read requests only. The popup names the owner and shows a material or a street only when the source gives one. A map popup stays clear of the zoom buttons. The addresses and the limits are in the handoff notes. v0.28 (Alex, 2026-11-29, approved plan): four fixes from the adversarial review of 2026-11-29. (1) The page never shows a result for a route that it does not belong to. While the page reads ground heights, and after a failed read, the result, the engine markers, and the profile do not show, and Make card is disabled. A failed read shows "No result for this route" with a Try again button. (2) The card prints each caution in its flow block, in black: a downhill run above the hose limit, a section longer than the hose on one engine, and relays moved by hand. One function, `cautions`, gives the text to the planner and to the card. A card with cautions in all three blocks can need a second page. (3) Clear also removes the plan name and the notes. (4) The engine markers do not drag on the card preview. The hydraulic rules did not change. Alex, 2026-11-29: "The PDP is a minimum needed to get the flow. If PDP can be increased without dropping intake pressure below 20 PSI, then it is OK." The rules list says this. The card footer says "Each PDP is a minimum." Alex, 2026-11-29: "reduce the rules in the bottom". The card footer now holds the settings and the safety text only: hose, maximum PDP, intake, slack, hose on each engine, "Each PDP is a minimum", the source flow note, and "Planning aid only". The card does not show the friction and climb rules, the lay explanation, or the data sources. The Settings view keeps them. When a card is too long with the map at 1.8 inch, the Notes box loses its 0.45 inch minimum height. The review report is at https://claude.ai/artifact/JRnTugokrY7S31cm29eUsh . The review items that stay open are in the handoff notes. v0.29 (Alex, 2026-11-29, approved plan and mockup): review item M4. The page checks each value in a plan file when the file opens. A setting that is not valid uses the default. A lay, a source type, or a relay position that is not valid is not used. The status line names each value that was not valid. The hydraulic rules did not change. The mockup is `docs/mockups/v0.29-plan-file-status.png`. v0.30 (Alex, 2026-11-29, approved plan and mockup): a popup, "What is new", lists the updates, newest first, from v0.26. It opens one time for each version in each browser. The version in the header opens it again. The browser keeps one seen mark for each version and no plan data. The hydraulic rules did not change. The mockup is `docs/mockups/v0.30-whats-new.png`. Standing rule: with each new version, add one section at the top of that list (`#news` in `src/calculator.html`). Its version must equal the version in the header. v0.31 (Alex, 2026-11-30, approved plan and mockup): review item M10, stage 1 of 3. A button, "Engine pump capacity", opens a panel right of the side bar. The button is at the top of step 2, above the water source type (Alex, 2026-11-30, Impeccable live mode, variant 1 of 3, density 0.6). The user can give one pump capacity for all engines, and a different value for the source engine, the relay engines, and the attack engine. The data is optional and is plan data: a plan file keeps it, Clear removes it, and it is not a default. The flow table and the engine rows show a mark only for what the page checked: "Pumps OK" or "Some pumps OK" with "source not checked", or "Over pump capacity". The card prints the caution in its flow block. The card footer did not change. `RelayCore.pumpCap` and `RelayCore.pumpCheck` hold the rule. The user can add or remove a relay engine by hand for the selected flow: "+ Add relay engine" below the engine rows, "Remove" in each relay row, and a click on a relay engine on the map (Alex, 2026-11-30; mockup `docs/mockups/relay-add-remove-mock-7.png`). The new engine goes to the middle of the longest hose section. The old warning text "Add a relay engine" is gone. Four fixes from the Impeccable critique of 2026-11-30 (score 25 of 40, report in `.impeccable/critique/`; Alex approved all four and mockup `docs/mockups/v0.31-polish-mock-8.png`): with pump data the card footer names the pump capacity and says "A higher PDP lowers the pump capacity."; a card block that is "Not practical as a relay" prints its cautions; on a phone screen the card preview bar wraps and the card moves sideways inside the page; one line below the flow table counts the cautions for the selected flow. A CSS rule for narrow screens must say `screen`: a letter page prints at 816 px, so a rule without it also changes the print. The mockup is `docs/mockups/m10-stage1-mock-6.png`. Text and layout changes (Alex, 2026-11-30, Impeccable live mode): the status line is directly below the header, above the setup rows, and the Settings view does not show it; the district row reads "Fire District" and its hint is gone; step 2 reads "2. Water Supply" with the placeholder "Select source and lay"; the name field reads "Pre-Plan Name" and the page text says "pre-plan name"; the label column of the setup rows is 104 px; the "Engine pump capacity" button has 14 px of space above it (Alex, 2026-12-02). v0.32 (Alex, 2026-12-02, approved plan and mockup `docs/mockups/no-cloud-warning-mock-3.png`): a popup, "Nothing is saved online", opens on each page open. It says how to keep a plan file and a card, and recommends one folder only for pre-plan files and cards in the cloud storage of the user. "I understand" closes it. "I understand, never show this warning again" also keeps the browser mark `yhfd-relay-nocloud-off`. "What is new" opens after the warning closes. A leave guard: when a route exists and changed after the last save or open of a plan file, the browser asks before the tab closes or reloads. The browser writes that question. The hydraulic rules did not change. v0.33 (Alex, 2026-12-02, approved plan and mockup `docs/mockups/v0.33-card-qr-mock-1.png`): each card has a QR code, 1.1 inch, right of the Notes box and the footer. The code holds the address of the live page and the plan after `#p=`: the route, the source, the lay, the settings, the relay positions, the pump data, the name, and the address. It does not hold the notes (Alex: "Full plan, no notes"). A browser does not send the part after `#` to a server. A scan opens the page with the plan loaded, through `loadPlan`, and the page then removes `#p=`. `RelayCore.planToLink` and `RelayCore.linkToPlan` hold the format. Its first field is the format number 1: a later version must still read format 1, because printed cards keep it. Route points have 6 decimal places. A link above 660 characters (`QR_MAX`) prints "No code" in place of the QR code. County roads near Yorktown give about 21 route points for each mile. The Notes box fills the height of the QR row. A Mac decoded the code from a screenshot. Alex reported on 2026-12-02 that the code works ("it all works"). Claude did not see the scan. v0.34 (Alex, 2026-12-02, approved plan and mockup `docs/mockups/v0.34-card-box-colours-mock-1.png`): on the card, each engine box has the colour of its map marker: a 2 px solid outline and a 17% fill. The source is blue, a relay is amber, and the attack engine is red (Alex: "17% with amber relays"). The text and the hose marks stay black, so a photocopy still shows each label. Two differences from the mockup keep the card on one letter page: the box padding is 3 px, not 5 px, and the space above and below the row is smaller. The box is not higher than the v0.33 row. The hydraulic rules did not change. No print or photocopy check is done. v0.35 (Alex, 2026-12-02, approved plan and mockup `docs/mockups/v0.35-drawing-state-mock-1.png`): four fixes from the adversarial review of 2026-12-02. (1) In drawing mode ("Add points"), a point that is added, moved, or removed hides the result, the engine markers, and the profile, and disables Make card. The result area says "The route changed. Select Finish to calculate it." A settings change does not calculate from old samples. (2) `RelayCore.roundPts` rounds the route points to 6 decimal places before the samples, so a scanned card code gives the same samples as the page that printed it. A plan made before v0.35 can show a different PDP on a small share of routes. (3) A click on the route line in the card preview does not add a point. (4) The address search ignores a reply that is not from the newest search, and Clear and a plan file open cancel a search in flight. A math check had a wrong order of `&&` and `||`; it is correct now and passes. The hydraulic rules did not change. The review findings that stay open are in the handoff notes. v0.36 (Alex, 2026-12-03, approved plan; mockup `docs/mockups/v0.36-hydrants-on-top-mock-1.png`): seven fixes, each made in its own session and checked by a different reviewer. (1) The page refuses a plan file or a card code with a route point that is not a map position, or with more than 400 points (`RelayCore.MAX_PTS`, `RelayCore.ptsBad`). The page does not let a route grow above 400 points. (2) In the card preview the route line and the engine markers show the default cursor. (3) `build.py` puts the licence texts of Leaflet (BSD 2-Clause) and `qrcode-generator` (MIT) in the built page. `qrcode-generator` has no licence file, so the build uses the standard MIT text with the copyright line of the script. (4) A report sends `page`, the page name and version, and the helper prints "Page: ...". (5) The helper gives the daily count back when GitHub refuses a report or the send fails. Alex accepted this limit: with a bad GitHub key the daily limit does not stop repeated requests ("Keep as built"). (6) `.github/workflows/pages.yml` runs `npm test` before it publishes. (7) The hydrants have their own map pane (`hydrants`, z-index 450), above the mains, the route line, and the district line, and below the S, R, and A markers (Alex: "Below engines"). The pipe size labels of the mains have the pane `mainlabels` (425), below the hydrants (Alex: "Labels below hydrants"). (8) On the card the diagram has the v0.33 spacing again, and each colour box is only as wide as its text (Alex, 2026-12-04: "return the formatting of the entire diagram, sans color, to its original format"; he chose "B: box around the text"; mockup `docs/mockups/v0.36-card-layout-mock-1.png`). The colour is an outline and a fill, so the layout does not change. The side padding gets smaller on a narrow column, so a card with 5 relay engines stays on one page. This replaces the v0.34 box size. The hydraulic rules did not change. Claude published the helper with `clasp` on 2026-12-04 (Alex: "Yes, both"): `clasp push -f`, then `clasp deploy -i` with the deployment id in `REPORT_URL`, so the address did not change. It is helper version 2. v0.37 (Alex, 2026-12-04, approved plan and mockup `docs/mockups/v0.37-whole-lengths-mock-1.png`): the page calculates each PDP for whole 100 ft hose lengths. Alex: "Supply hose is only in 100' sections, it cannot be shortened or lengthened. so when 700' come off, 700' of hose is pumped through." Before v0.37 the math used the exact length and only the label rounded up. The hose rule is in "Hydraulic rules". "at N ft" is the hose laid before that engine, the sum of the "Lays" numbers; the attack engine shows the total. In a result, `segs[i].at` is that sum and `segs[i].x` is the chart position. The chart keeps its old scale (ground plus the full slack). The "hose to lay" total and the card total are `hoseAll` of the selected flow; Claude made this choice, and Alex has not confirmed it. The automatic layout keeps the lowest equal PDP, so the last section is frequently shorter than the others. Most PDPs are higher than in v0.36, most of all at high flow; some are lower, because half of the slack can go. The chart "Max Relay Distance" values that are not whole lengths (2,850, 1,625, 2,250, 550 ft) give the next lower whole length on the page. A card printed before v0.37 shows different PDPs than the page shows after a scan of its code. The card code format did not change. On the card, the grey flow cell of each block shows the friction loss for each 100 ft, for example "FL 12.5 PSI per 100 ft" (Alex, 2026-12-04, mockup `docs/mockups/v0.37-card-fl-mock-1.png`). Three differences from the mockup keep each block at its v0.36 height, so the card stays on one letter page: the cell is 128 px wide (was 104 px), "GPM" is on the line of the flow number, and the lines have 3 px of space. Alex accepted them as built on 2026-12-04 (`docs/mockups/v0.37-whole-lengths-built.png`). The New Canaan fork has this change from 2026-12-04 (its notes are in `new-canaan/NOTES-build.md`). v1.0 (Alex, 2026-12-04, approved plan and mockup `docs/mockups/v0.38-mains-zoom-mock-1.png`; the work name was v0.38, and the mockup files keep that name; the header still says "Pilot", because Alex gave only the number): the water mains show from zoom 14, the same zoom as the hydrants (Alex: "Change water main viewing level to match hydrants"). The limit was zoom 16. The pipe size labels stay at zoom 17. A check on 2026-12-04 at zoom 14 gave complete data for Yorktown (975 mains, 1 page) and Greenburgh (4,713 mains, 3 pages; the page reads 5 pages maximum for each source). v1.0 also removes the City of Yonkers source (Alex, 2026-12-04, approved plan), so `MAINS_SRC` has nine sources: Yorktown, Cortlandt, Montrose, Somers, Greenburgh, Bronxville, Tuckahoe, Rye Brook, and Sleepy Hollow. On 2026-12-04 the Yonkers service `COY_Mains/FeatureServer/0` answered "Token Required" to each request, and it was not in the public service list of the city. The city closed the data, so the page must not try to get around the token. No public replacement was found. If the city opens the service again, the old row is in the Git history of v0.37. The user guide says v1.0 and "nine places". The hydraulic rules did not change. Stage 2 (not built): water source data for the four source types, tied to the source point. Decisions for stage 2 (Alex, 2026-11-30): a hydrant flow test sets the source flow limit only, and the source engine always uses the intake setting; the suction hose count field offers 0, 1, or 2; the page says "draft height", not "lift"; the draft height limit comes from the NFPA 1901 test conditions only ("layer 1"), with a caution and no GPM value above it; the NFPA 291 rules apply (static below 40 PSI rates at half of static, and a drop below 25% is a weak test); no front intake choice. Stage 3 (not built): a saved engine list, "My engines", in Settings. In the public repo, name the NFPA standard. Do not copy its tables.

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
