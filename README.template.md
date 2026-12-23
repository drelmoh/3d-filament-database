# 3D Filament Database

{TOTAL} Bambu Lab filaments across {TYPES} types, with colors, spool weights, temperatures and density. Every entry says where it came from.

| File | What it is for |
|---|---|
| [filaments.csv](filaments.csv) | Open it in Excel or Google Sheets |
| [filaments.json](filaments.json) | Everything, for apps and websites |
| [filament-list.json](filament-list.json) | A small version with only names, colors and spool weights |
| [types](types) | One page for each type, with color pictures |

## Types

| Type | Colors | Spool weight | Nozzle temperature | Density |
|---|---|---|---|---|
{TABLE}

## Where the information comes from

1. **[Bambu Studio](https://github.com/bambulab/BambuStudio/tree/master/resources/profiles/BBL/filament)**, Bambu Lab's own slicer. Names, colors, product codes, temperatures, density and the cost guide come from here. {OFFICIAL} of the {TOTAL} filaments are on Bambu Lab's list.
2. **[SpoolmanDB](https://github.com/Donkie/SpoolmanDB)**, made by the community. Spool weights come from here. It also fills in settings that Bambu Studio does not have.
3. **[Bambu Filaments](https://github.com/piitaya/bambu-filaments)**, made by a fan from real spool tags. {FAN} filaments that Bambu Lab's list does not have come from here.

When two sources disagreed on a color, Bambu Lab's own value was used:

| Filament | Bambu Lab (used) | Bambu Filaments |
|---|---|---|
{FIXES}

## Good to know

- **The cost guide is not a store price.** It is the number Bambu Studio uses to estimate print cost, in US dollars per kilogram. Real prices change with sales and country.
- **Some filaments may no longer be sold.** The sources do not say which ones.
- **New filaments can be missing** until the sources add them.
- **Screen colors are close, not exact.** See-through, silk, sparkle and glow filaments look different in real life.
- **Fully clear filaments are shown as white** and marked as see-through.
- Unknown means no source had the number. Nothing was guessed.

## Update it

Run `python3 build.py`. It downloads the sources again and rebuilds every file.

This project is not made by Bambu Lab. Credits are in [CREDITS.md](CREDITS.md).
