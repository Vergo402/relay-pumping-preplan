---
name: Relay Pumping Pre-plan
description: One page that plans a long supply hose lay and prints a one-page card.
colors:
  red: "#b3261e"
  red-soft: "#fbeceb"
  red-hover: "#971f18"
  blue: "#1f5fa8"
  blue-soft: "#e6f1fb"
  blue-text: "#0c447c"
  amber: "#c97a00"
  amber-soft: "#fff5e0"
  amber-text: "#6b4300"
  green: "#22723a"
  green-soft: "#e8f5ec"
  hose: "#ffd21f"
  ink: "#1c2126"
  muted: "#5d6670"
  line: "#d9dee3"
  bg: "#f4f6f8"
  panel: "#ffffff"
  control-border: "#aab3bc"
  field-border: "#b9c1c9"
  control-hover: "#eef1f4"
  header-subtext: "#c5ccd3"
  map-ground: "#dfe5ea"
  water-main: "#0a7d8c"
  print-black: "#111111"
  print-grey: "#444444"
  print-tint: "#f1f3f5"
typography:
  display:
    fontFamily: "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
    fontSize: "22px"
    fontWeight: 700
    lineHeight: 1.05
  headline:
    fontFamily: "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
    fontSize: "17px"
    fontWeight: 700
    letterSpacing: "0.2px"
  title:
    fontFamily: "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
    fontSize: "15px"
    fontWeight: 700
  body:
    fontFamily: "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.45
  hint:
    fontFamily: "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
    fontSize: "12px"
    fontWeight: 400
  label:
    fontFamily: "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
    fontSize: "11px"
    fontWeight: 700
    letterSpacing: "0.9px"
rounded:
  handle: "2px"
  card-fact: "4px"
  control: "6px"
  dialog: "8px"
  pill: "10px"
  full: "999px"
spacing:
  gap: "8px"
  row: "10px"
  section-top: "14px"
  gutter: "18px"
components:
  button:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "7px 11px"
    height: "34px"
  button-hover:
    backgroundColor: "{colors.control-hover}"
  button-primary:
    backgroundColor: "{colors.red}"
    textColor: "{colors.panel}"
    rounded: "{rounded.control}"
    padding: "7px 11px"
    height: "34px"
  button-primary-hover:
    backgroundColor: "{colors.red-hover}"
  button-selected:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.panel}"
  button-optional:
    backgroundColor: "{colors.blue-soft}"
    textColor: "{colors.blue-text}"
    rounded: "{rounded.control}"
  segment:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "8px 6px"
    height: "38px"
  segment-selected:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.panel}"
  field:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "7px 9px"
    height: "34px"
  field-required:
    backgroundColor: "{colors.red-soft}"
  setup-row:
    textColor: "{colors.ink}"
    padding: "10px 18px"
  setup-row-required:
    backgroundColor: "{colors.red-soft}"
    textColor: "{colors.red}"
  pill-ok:
    backgroundColor: "{colors.green-soft}"
    textColor: "{colors.green}"
    rounded: "{rounded.pill}"
    padding: "1px 8px"
  pill-relay:
    backgroundColor: "{colors.amber-soft}"
    textColor: "#7a4a00"
    rounded: "{rounded.pill}"
    padding: "1px 8px"
  pill-bad:
    backgroundColor: "{colors.red-soft}"
    textColor: "{colors.red}"
    rounded: "{rounded.pill}"
    padding: "1px 8px"
  pdp-box:
    backgroundColor: "{colors.bg}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "5px 9px 4px"
  header:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.panel}"
    padding: "13px 12px 13px 18px"
  card-flow-cell:
    backgroundColor: "{colors.print-tint}"
    textColor: "{colors.print-black}"
    width: "104px"
    padding: "8px 10px"
---

# Design System: Relay Pumping Pre-plan

This file records the design of the page as built (v0.31 source). Each value comes from `src/calculator.html`. The file does not set new rules.

## Overview

**Creative North Star: "The Pump Panel"**

The page looks like a pump panel: plain labels, large numbers, and colour that shows a condition. Nothing on the page is decoration. The user is a firefighter who needs the hose length, the engine positions, and each pump discharge pressure (PDP).

The screen has a white side bar for the steps and the result, a map, and a route profile. A dark header holds the name and the Settings button. The page is dense: 14 px text, 34 px controls, and thin grey lines between sections.

The page has two outputs with two different looks. The planner on the screen uses colour for conditions. The printed card text and hose marks are black on white, because a photocopy loses colour and small marks. From v0.34 the engine boxes have the map colours as an outline and a 17% fill (Alex, 2026-12-02).

**Key Characteristics:**
- System fonts only. No web font, no icon font, and one inline SVG icon (the Settings gear).
- Flat surfaces. A 1 px grey line divides sections. A shadow shows only on map markers and on the card preview.
- Colour shows a condition or an engine role. It is not decoration.
- Numbers use tabular figures, so columns of pressures align.
- One radius (6 px) for almost all controls and boxes.

## Colors

The palette is neutral grey with four condition colours. Each condition colour has a soft tint for backgrounds.

### Primary
- **Fire Red** (`red`, #b3261e): a required choice is missing, or a limit is broken. Also the primary button, the attack engine, the district line, and the pressure line in the profile.
- **Red Tint** (`red-soft`): the background of a required row or field, a broken-limit caution, and the Clear question.

### Secondary
- **Action Blue** (`blue`, #1f5fa8): an action or the selected flow. The focus outline, the link text in a setup row, the bar on the selected flow row, and the source engine.
- **Blue Tint** (`blue-soft`) with **Deep Blue** text (`blue-text`): the two optional action buttons, "Engine pump capacity" and "+ Add relay engine".

### Tertiary
- **Relay Amber** (`amber`, #c97a00): relay engines. The relay marker, the relay line in the profile, and the left edge of a caution.
- **Amber Tint** (`amber-soft`) with **Amber Text** (`amber-text`): the relay count pill, a caution, and the status line while the page is busy.
- **Check Green** (`green`, #22723a) and **Green Tint** (`green-soft`): done or checked OK. The setup check mark, the "Pumps OK" text, the "Source engine alone" pill, and the "Now" tag.
- **Hose Yellow** (`hose`, #ffd21f): the route line on the map, on a black line 8 px wide. Also the focus outline in the dark card bar.
- **Main Teal** (`water-main`, #0a7d8c): the water mains layer and its legend. No other part uses it.

### Neutral
- **Ink** (`ink`, #1c2126): body text, the header background, the selected segment, and the help text box.
- **Muted Grey** (`muted`): labels, hints, and units.
- **Line Grey** (`line`): the 1 px lines between sections, rows, and table rows.
- **Page Grey** (`bg`): the page background, the PDP box, the fact strip, and the hover colour of a row.
- **Panel White** (`panel`): the side bar, the profile, the dialog, and each control.
- **Control Border** (`control-border`) and **Field Border** (`field-border`): the edge of a button and the edge of an input.
- **Print Black**, **Print Grey**, and **Print Tint** (`print-black`, `print-grey`, `print-tint`): the card only. See the Print card part in Components.

### Named Rules
**The Condition Rule.** Red means a required choice is missing or a limit is broken. Green means done or checked OK. Blue means an action or the selected flow. Amber means relay engines.

**The Role Rule.** An engine badge has one colour for each role: source is blue, relay is amber, attack is red. The letter (S, R1, A) also gives the role, so the colour is not the only sign.

**The Tint Rule.** A condition box uses the soft tint for its background and the strong colour for its border, mark, or text.

## Typography

**Display Font:** the system font (-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif)
**Body Font:** the same system font
**Label/Mono Font:** none. Numbers use `font-variant-numeric: tabular-nums` in tables, the fact strip, and each PDP.

**Character:** One font family does all the work. Size, weight, and upper case give the levels.

### Hierarchy
- **Display** (700, 22px, 1.05): the GPM label in a flow block on the card. The card PDP and the card title use 19px.
- **Headline** (700, 17px, 0.2px letter space): the page name in the header and the dialog title.
- **Title** (700, 15px): a version in the update list and a number in the fact strip.
- **Body** (400, 14px, 1.45): all text that has no other rule. An engine name and a PDP on the screen are 14px at 600 and 700.
- **Hint** (400, 12px, muted): help text below a control. Notes and cautions use 12.5px and 13px.
- **Label** (700, 11px, 0.9px letter space, upper case, muted): a section heading. A setup row label uses 0.8px. A table heading uses 600 and 0.5px.

### Named Rules
**The Tabular Rule.** A number that the user compares with a different number uses tabular figures.

## Layout

**Desktop (more than 900 px wide).** The page is a grid of three columns: 400 px side bar, the pump panel, and the map area. The pump panel is 270 px wide and takes no space while it is hidden. The page is 100vh high and does not scroll. The side bar and the pump panel scroll inside. The header stays at the top of the side bar.

**Map area.** The map takes the free height. The route profile below it is 216 px high.

**Phone (900 px wide or less).** The page is one column and scrolls. The side bar comes first. The map is 60vh high and the profile stays 216 px. The pump panel covers the full screen.

**Rhythm.** The side bar gutter is 18 px. A section has 14 px above its heading and a 1 px line below. Rows have a 10 px bottom margin and an 8 px gap. No spacing variables exist. These values repeat in the rules.

**Setup steps.** Four setup rows are always in view: District, 1. Address, 2. Lay, 3. Route. Each row opens its body below. The body grows from 0 to its height in 240 ms and closes in 160 ms, with `cubic-bezier(.16,1,.3,1)`. With `prefers-reduced-motion`, the height does not animate.

**Touch.** On a coarse pointer, each route handle has a 44 px hit area. The map layers button and the dialog Close button are 44 px. The default control height is 34 px.

## Elevation & Depth

The page is flat. A 1 px line and a change of background colour divide the surfaces. No panel or control has a shadow.

### Shadow Vocabulary
- **Marker lift** (`box-shadow: 0 1px 4px rgba(0,0,0,.6)`): an engine marker and the address pin, so they stay clear on an aerial photo.
- **Handle halo** (`box-shadow: 0 0 0 1px #fff`): a white ring around a square route point.
- **Paper** (`box-shadow: 0 2px 14px rgba(0,0,0,.35)`): the card preview on its grey background. The print removes it.
- **Selected bar** (`box-shadow: inset 3px 0 0` in Action Blue): the left edge of the selected flow row. It is a mark, not depth.

The update dialog sits on a dark backdrop, `rgba(28,33,38,.6)`.

### Named Rules
**The Flat Rule.** A surface on the side bar has no shadow. A shadow is only for an object that sits on the map or for the paper preview.

## Shapes

Corners are a little round. Controls, boxes, cautions, and the PDP box use 6 px. The dialog uses 8 px. A fact box on the card uses 4 px. A pill uses 10 px, and an engine badge is a full round shape.

Round shapes mean an engine or a status mark. Square shapes mean a route point: a route point is a 12 px square with a 2 px radius, and a middle handle is a dashed circle.

A segmented control is one bar with round outer corners only. A caution has a 3 px left edge and round corners on the right side only. On the card, all blocks have square corners.

## Components

### Buttons
- **Shape:** gently round (6 px), 34 px minimum height, weight 600, a 1 px Control Border.
- **Default:** Panel White with Ink text. Hover gives the Control Hover grey.
- **Primary:** Fire Red with white text, for the main step in a group: "Auto draw route", "Send report", "Close", and "Clear route". Hover is the darker red.
- **Optional action:** Blue Tint with Deep Blue text and a blue border: "Engine pump capacity" and "+ Add relay engine".
- **Small:** 28 px minimum height and 12.5 px text: "Remove", "Close", "Undo".
- **Disabled:** 45% opacity.
- **Focus:** a 2 px Action Blue outline with a 1 px offset. On a dark bar the outline is white or Hose Yellow.

### Segmented control
- **Style:** two or three buttons in one bar, 38 px high, weight 600. The selected button is Ink with white text.
- **Required:** when no button is selected, each button has a red border and a Red Tint background.

### Inputs / Fields
- **Style:** Panel White, a 1 px Field Border, 6 px radius, 34 px minimum height. The label sits above in 12 px Muted Grey.
- **Focus:** the 2 px Action Blue outline.
- **Required and empty:** a red border and a Red Tint background.
- **Help mark:** a 16 px "?" circle beside a label. Its text opens in an Ink box on hover, on focus, and on a click.

### Setup row (signature)
- **Structure:** a 16 px mark, an 11 px upper case label, the current value, and an action word on the right.
- **Not done:** Red Tint background, a red ring, red text, and a red pill with white text for the action word.
- **Done:** a green check mark, the value in Muted Grey, and the action word in Action Blue.
- **Hover:** Page Grey, with a 160 ms change.

### Status line and boxes
- **Status line:** one line below the setup rows, 13 px, 6 px radius. It has four conditions: information (pale blue), busy (Amber Tint), error (Red Tint), and OK (Green Tint).
- **Caution:** 13 px, Amber Tint with a 3 px amber left edge. A broken limit uses Red Tint with a red edge.
- **Caution count:** a full-width red-border button below the flow table. It moves the view to the cautions.
- **Confirm box:** Red Tint with a 1 px red border, a question in bold, and two buttons.

### Flow table and pills
- **Table:** one row for each flow. Headings are 11 px upper case. Rows have a 1 px line below. Numbers align right.
- **Selected row:** a pale blue background and a 3 px blue bar on the left. A row works with a click and from the keyboard.
- **Pills:** 12 px, weight 600, 10 px radius. Green is "Source engine alone". Amber is a relay count. Red is "Over the limit".

### Engine row and PDP box (signature)
- **Structure:** a 28 px round badge, the engine name with one line of detail, an optional "Remove" button, and the PDP box.
- **PDP box:** Page Grey with a 1 px line, 6 px radius, minimum 44 px wide. The number is 14 px at 700. The word "PDP" below is 10.5 px with a 0.6 px letter space.
- **Limit broken:** the number or the detail line shows in Fire Red.

### Navigation
- **Header:** Ink background, the page name in 17 px white, and one line of 12 px pale grey text. The version is an underlined button that opens the update list.
- **Settings:** a 36 px gear button with a 1 px border. When Settings is open, the button is white with an Ink icon. A "Back to the plan" text button in blue returns to the planner.

### Map and profile
- **Route:** a Hose Yellow line 4 px wide on a black line 8 px wide. The last part is dashed when it leaves the road.
- **Engine markers:** 30 px circles with a 2 px white edge, in the role colours.
- **Hydrants:** 4 px dots, red in the selected district and grey outside.
- **Profile:** a green ground area with a dark green line, a red pressure line, and a dotted red line at the maximum PDP. Engine marks at the top use the role colours.

### Print card (signature)
The card is the product that a crew reads in the field. It has its own rules.

- **Black text and hose marks, by decision.** A photocopy loses colour and small marks. Flow blocks, arrows, and cautions use Print Black. Small text uses Print Grey. The flow cell uses Print Tint. From v0.34 the engine boxes have the map colours as an outline and a 17% fill (Alex, 2026-12-02).
- **One letter page.** `@page` is letter portrait with a 0.45 inch margin. The preview paper is 8.2 inch wide with 0.3 inch of padding.
- **Head:** the plan name in 19 px with a 3 px Ink line below, then a strip of five fact boxes.
- **Map and profile:** the card map is 3.15 inch high. A long card makes it shorter, down to 1.8 inch. The profile is 1.75 inch high. Engine markers show at 70% size.
- **Flow block:** a 1 px black border with a 3 px black top edge. The left cell is 104 px wide and holds the GPM in 22 px. The right cell holds one 19 px PDP for each engine and one arrow for each hose section.
- **Cautions:** each caution prints in its flow block, in black, with a 1 px line above.
- **Preview bar:** an Ink bar with "Map shows" and three flow buttons, "Print card", and "Back to planner". The print does not show it.
- **Narrow screens.** A letter page prints at 816 px wide. A rule for narrow screens that changes the card must say `@media screen and (max-width:900px)`. Without `screen`, the rule also changes the print.
- **Colour in print.** The print sets `print-color-adjust: exact`, so the tint and the map colours stay.

## Do's and Don'ts

### Do:
- **Do** use red only for a required choice that is missing, for a limit that is broken, and for the uses in the Colors part.
- **Do** give each condition a text or a mark in addition to its colour: a check, a ring, a word, or a letter.
- **Do** use the 6 px radius, the 1 px Line Grey divider, and the 34 px control height for a new control.
- **Do** use tabular figures for each pressure, length, and flow.
- **Do** keep the card text and hose marks in black. From v0.34 the engine boxes have the map colours as an outline and a 17% fill. Check that it stays on one letter page.
- **Do** write `screen` in each narrow-screen rule that changes the card.
- **Do** keep a 44 px hit area for a control that a user touches on the map.
- **Do** turn off each new transition under `prefers-reduced-motion`.

### Don't:
- **Don't** add a shadow to a panel, a box, or a button on the side bar.
- **Don't** use colour as the only sign of a condition on the card. A photocopy loses it.
- **Don't** use amber for a part that is not a relay engine, a caution, or a busy status.
- **Don't** add a web font or an icon font. The page is one file and uses system fonts.
- **Don't** show the water mains on the card.

## Known inconsistencies

This part lists what the page does today. Nothing here is fixed.

1. **Red has more than one meaning.** The primary button, the attack engine, the district line, and the profile pressure line are red, and none of them is a warning.
2. **Blue has more than one meaning.** The source engine badge is blue, and it is not an action.
3. **Two greys for control borders.** Buttons and segments use #aab3bc. Inputs and the report text box use #b9c1c9. The gear uses #4a525b, the card bar segments #7a838c, and the Undo bar #777. None is a variable.
4. **`--hose` has no use.** The variable holds #ffd21f. The route line and the card bar focus outline write the hex value.
5. **Literal colours beside variables.** The map and profile script writes #b3261e, #1f5fa8, #c97a00, #5d6670, and #1c2126 as literals. The header subtext #c5ccd3 and the hover grey #eef1f4 repeat with no variable.
6. **Three pale blues.** The selected flow row is #eaf1fa, the information status is #eef3f9, and `--blue-soft` is #e6f1fb.
7. **Two dark ambers and two dark reds for text.** Amber text is #6b4300 in the status line and #7a4a00 in the relay pill. Red text is #7c1a14 in the status line and #8a1c16 in the caution count.
8. **Two hover greys.** A button hover is #eef1f4. A setup row and a flow row hover use `--bg`.
9. **Hydrant red.** A hydrant dot is #d0211c, not `--red`.
10. **The card head is not pure black.** It uses `--ink`, `--muted`, and `--line`. The flow blocks use #111 and #444.
11. **Three font stacks.** The body stack, a shorter stack on map markers and Leaflet, and a third stack on the water main label.
12. **Fourteen font sizes** from 9.5 px to 22 px, with steps of half a pixel (10.5, 11.5, 12.5, 13.5).
13. **Radius.** A pill uses 10 px, and the required pill in a setup row uses 999 px. The water main label uses 3 px.
14. **Control heights.** 28, 30, 34, 36, 38, and 44 px all occur. Only the map layers button, the dialog Close button, and the route handles on a touch screen are 44 px.
15. **Focus outline colour.** Blue on the page, white on the gear, and yellow in the card bar.
16. **The setup row rule occurs two times.** The second rule replaces the columns and the padding of the first.
17. **Inline styles.** The markup has 22 `style` attributes, most for margins.
18. **Breakpoint.** One breakpoint, written as `max-width:900px` and `min-width:901px`. No variable holds it.
