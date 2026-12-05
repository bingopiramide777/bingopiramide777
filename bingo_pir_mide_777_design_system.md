---
name: "Bingo Pirámide 777"
description: "Vibrant, festive arcade-inspired design system for Bingo Pirámide 777, pairing lush emerald game tables with royal blue jackpot banners, crimson daubers, and crisp 5x5 bingo cards."
---

## Overview

Bingo Pirámide 777 is an online 75-ball bingo platform built for lively, social play in bolívares. The visual language is **Tactile Arcade & Festive Modern**: a luminous emerald-to-lime game table sets an energetic stage, anchored by a royal blue jackpot banner, jewel-toned called balls, crisp off-white 5×5 bingo cards, and bold crimson-to-coral action buttons.

The interface is designed in **light mode** for high-visibility daytime and evening play, keeping card numbers effortlessly scannable at a glance while celebrating wins, jackpots, and active players with playful, high-contrast color.

## Colors

The palette combines the semantic light/dark roles derived from our royal blue primary (`#0B48D1`), emerald green secondary (`#16A34A`), and crimson tertiary (`#E11D48`) with dedicated game-table and bingo-ball tokens.

- **Primary & Banner:** Deep royal blue (`primary-container: #0B48D1` / `primary: #0033A0`) anchors the jackpot bar and navigation headers, paired with crisp white and warm gold (`jackpot-gold: #FFC107`) for prize amounts.
- **Game Table & Surfaces:** A rich emerald-to-lime table gradient (`table-emerald: #109B6B`, `table-lime: #8BE038`) frames crisp, high-contrast off-white bingo cards (`card-ivory: #F4F9F4`) so dark slate numerals remain legible.
- **Daubers & Action:** Vibrant crimson (`dauber-crimson: #E11D48`) and coral-orange (`bingo-coral: #F97316`) mark called numbers and power the primary "Bingo" call-to-action buttons.
- **Bingo Balls:** Distinct, high-saturation hues identify each letter column (`ball-b`, `ball-i`, `ball-n`, `ball-g`, `ball-o`).

```yaml
colors:
  table-emerald: "#7C3AED"
  table-forest: "#4C1D95"
  table-lime: "#C026D3"
  jackpot-gold: "#FFC107"
  dauber-crimson: "#E11D48"
  bingo-coral: "#F97316"
  card-ivory: "#F4F9F4"
  card-border: "#D4E4D8"
  ball-b: "#1D70E8"
  ball-i: "#E11D48"
  ball-n: "#D99B00"
  ball-g: "#52A814"
  ball-o: "#7E22CE"
  light:
    primary: "#0033A0"
    on-primary: "#FFFFFF"
    primary-container: "#0B48D1"
    on-primary-container: "#FFFFFF"
    secondary: "#006E2D"
    on-secondary: "#FFFFFF"
    secondary-container: "#7CF994"
    on-secondary-container: "#003914"
    tertiary: "#830023"
    on-tertiary: "#FFFFFF"
    tertiary-container: "#BE0037"
    on-tertiary-container: "#FFFFFF"
    error: "#BA1A1A"
    on-error: "#FFFFFF"
    error-container: "#FFDAD6"
    on-error-container: "#93000A"
    background: "#F9F9FF"
    on-background: "#111C2D"
    surface: "#F9F9FF"
    surface-dim: "#CFDAF2"
    surface-bright: "#FFFFFF"
    surface-container-lowest: "#FFFFFF"
    surface-container-low: "#F0F3FF"
    surface-container: "#E7EEFF"
    surface-container-high: "#DEE8FF"
    surface-container-highest: "#D8E3FB"
    on-surface: "#111C2D"
    surface-variant: "#E0E1F4"
    on-surface-variant: "#434654"
    outline: "#747686"
    outline-variant: "#C4C5D7"
    inverse-surface: "#263143"
    inverse-on-surface: "#ECF1FF"
    inverse-primary: "#B6C4FF"
    shadow: "#000000"
    scrim: "#000000"
  dark:
    primary: "#B6C4FF"
    on-primary: "#00277F"
    primary-container: "#0B48D1"
    on-primary-container: "#BDCAFF"
    secondary: "#62DF7D"
    on-secondary: "#003914"
    secondary-container: "#1CA64D"
    on-secondary-container: "#00250B"
    tertiary: "#FFB3B6"
    on-tertiary: "#68001A"
    tertiary-container: "#AF0032"
    on-tertiary-container: "#FFBBBD"
    error: "#FFB4AB"
    on-error: "#690005"
    error-container: "#93000A"
    on-error-container: "#FFDAD6"
    background: "#081425"
    on-background: "#D8E3FB"
    surface: "#081425"
    surface-dim: "#081425"
    surface-bright: "#2F3A4C"
    surface-container-lowest: "#040E1F"
    surface-container-low: "#111C2D"
    surface-container: "#152031"
    surface-container-high: "#1F2A3C"
    surface-container-highest: "#2A3548"
    on-surface: "#D8E3FB"
    surface-variant: "#434654"
    on-surface-variant: "#C4C5D7"
    outline: "#8D90A0"
    outline-variant: "#434654"
    inverse-surface: "#D8E3FB"
    inverse-on-surface: "#263143"
    inverse-primary: "#1E51D9"
    shadow: "#000000"
    scrim: "#000000"
```

## Typography

We pair **Ranchers** for expressive, festive display titles (room emblems, jackpot callouts, and Bingo headers) with **Truculenta** for crisp, legible card numerals, player names, and UI labels, and **Spline Sans Mono** for tabular references and monetary codes.

```yaml
typography:
  display-lg:
    fontFamily: "Ranchers"
    fontSize: 44px
    fontWeight: 400
    lineHeight: 48px
    letterSpacing: 0.5px
  display-lg-mobile:
    fontFamily: "Ranchers"
    fontSize: 30px
    fontWeight: 400
    lineHeight: 34px
    letterSpacing: 0.25px
  headline-lg:
    fontFamily: "Ranchers"
    fontSize: 32px
    fontWeight: 400
    lineHeight: 38px
    letterSpacing: 0.25px
  headline-md:
    fontFamily: "Truculenta"
    fontSize: 24px
    fontWeight: 800
    lineHeight: 30px
    letterSpacing: -0.2px
  title-lg:
    fontFamily: "Truculenta"
    fontSize: 20px
    fontWeight: 700
    lineHeight: 26px
    letterSpacing: 0px
  title-md:
    fontFamily: "Truculenta"
    fontSize: 16px
    fontWeight: 700
    lineHeight: 22px
    letterSpacing: 0px
  body-lg:
    fontFamily: "Truculenta"
    fontSize: 16px
    fontWeight: 500
    lineHeight: 24px
    letterSpacing: 0px
  body-md:
    fontFamily: "Truculenta"
    fontSize: 14px
    fontWeight: 500
    lineHeight: 20px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Truculenta"
    fontSize: 14px
    fontWeight: 700
    lineHeight: 18px
    letterSpacing: 0.2px
  label-sm:
    fontFamily: "Truculenta"
    fontSize: 12px
    fontWeight: 700
    lineHeight: 16px
    letterSpacing: 0.2px
  mono-md:
    fontFamily: "Spline Sans Mono"
    fontSize: 13px
    fontWeight: 600
    lineHeight: 18px
    letterSpacing: 0px
```

## Layout & Spacing

The desktop game room uses a centered **Fixed-Max-Width Grid** (`max-w-7xl`, 1280px) over the full-bleed emerald-lime game table. A strict **4px/8px spacing scale** keeps the called-ball strip, jackpot banner, player roster, and 4-column bingo card grid aligned cleanly. On smaller viewports, the 4-card grid collapses gracefully from 4 columns to 2 columns on tablet and 1–2 columns on mobile.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section: 40px
  page-margin: 24px
```

## Elevation & Depth

Depth is achieved through **crisp tonal separation and soft ambient drop shadows** (`shadow-md`, `shadow-lg`) that lift the royal blue jackpot banner, spherical bingo balls, and 5×5 bingo cards off the vibrant green table. Interactive "Bingo" buttons use a subtle white inner/outer border and warm elevation shadow so they feel tactile and ready to press.

## Shapes

Rounded, friendly geometry defines every surface: `rounded-full` for called bingo balls, dauber tokens, and player avatars; `rounded-xl` (16px) for the jackpot banner and bingo card frames; and `rounded-lg` (12px) for the primary "Bingo" action buttons.

```yaml
rounded:
  sm: 4px
  DEFAULT: 8px
  md: 12px
  lg: 16px
  xl: 24px
  full: 9999px
```

## Motion & Micro-interaction

Interactions feel snappy and tactile. Daubing a number or pressing a Bingo button responds within `100ms`, while newly called balls and modal overlays enter with a crisp `220ms` deceleration curve. All animations honor `prefers-reduced-motion` and animate only `transform` and `opacity`.

```yaml
motion:
  state-change:
    duration: 100ms
    delay: 0ms
    timingFunction: ease-out
  ball-pop:
    duration: 220ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  surface-exit:
    duration: 150ms
    delay: 0ms
    timingFunction: cubic-bezier(0.3, 0, 1, 1)
```

## Voice & Content Strategy

- **Tone of voice:** Energetic, clear, and welcoming in natural Venezuelan/Latin American Spanish. No corporate jargon or filler.
- **Capitalisation:** Title case for room names (`Dubai`, `Roma`, `Estelar`) and primary game actions (`Bingo`, `Comprar Cartón`); sentence case for status badges (`3 en Espera`, `10 Fichas`).
- **Terminology:** Always use **Salas** (`Dubai`, `Roma`, `Estelar`), **Bote** (jackpot), **Cartón / Cartones** (cards), **Fichas** (chips/cards), and **Bs.** (Bolívares, formatted `Bs. 26.000,00`). Never rename the house rooms (`Dubai`, `Roma`, `Estelar`).

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Avatar** → `@components/avatar.html` — `avatar-image`, `avatar-editable`
- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
