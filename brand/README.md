# The Kind Galley — brand assets

This folder holds The Kind Galley's logo files and the scripts that generate them.
It is **excluded from the website build** (`brand` is listed under `exclude:` in
`_config.yml`), so nothing here is published on the site. The site uses its own
copies, listed under "Where the site uses them" below.

## The design

An anchor wound with ivy, with leaves sprouting from the flukes. The name is set in
Georgia Bold; the tagline, "Recipes for a kinder table", in Segoe UI. These match the
website, whose headings use Georgia and whose body text uses the system font
(Segoe UI on Windows).

| Colour | Hex | Used for |
|---|---|---|
| Navy | `#182b35` | tile, header background, dark text |
| Cream | `#faf6ee` | anchor, light text |
| Slate | `#40545a` | tagline on light backgrounds |
| Sage grey | `#aebdb9` | tagline on dark backgrounds |
| Deep green (leaf) | `#5f9a6a` | ivy leaves |
| Deep green (vein) | `#3b6b47` | leaf veins |
| Deep green (vine) | `#4f8a5c` | ivy vine |

Green is the one colour outside the website's palette, chosen on purpose so the
mark looks alive.

## What is here

| Folder or file | Contents |
|---|---|
| `Logos/symbol/` | The symbol alone. `dark` = navy tile, cream anchor (main version). `light` = cream tile, navy anchor. SVG, PNG (1024, 512 px), JPG. |
| `Logos/lockup-full/` | Symbol + name + tagline. `light` = for light backgrounds. `dark` = for dark backgrounds (no tile). SVG, PNG (2400, 1200 px wide, transparent), JPG. |
| `Logos/lockup-short/` | Symbol + name, no tagline. Same versions and formats as the full lockup. |
| `Logos/favicon/` | Browser and home-screen icons: `favicon.ico` (16/32/48), `favicon.svg`, 16 and 32 px PNGs, `apple-touch-icon.png` (180), `icon-192.png`, `icon-512.png`. The 16 px size shows the anchor and leaves without the vine, which is unreadable that small. |
| `Logos/web/kind-galley-header.svg` | Short lockup for the site header: cream on navy, no tile, no margin, so the byline lines up under it. |
| `kg_mark.py` | Draws the symbol. Every other script imports it, so all files always match. |
| `kg_type.py` | Turns text into outlines so logos look identical on every device. |
| `kg_make_symbol.py` | Makes `Logos/symbol/`. |
| `kg_make_lockup_full.py` | Makes `Logos/lockup-full/`. |
| `kg_make_lockup_short.py` | Makes `Logos/lockup-short/`. |
| `kg_make_favicon.py` | Makes `Logos/favicon/`. |
| `kg_make_header_logo.py` | Makes `Logos/web/kind-galley-header.svg`. |
| `concepts/` | The concept sheets the design was chosen from (for reference only). |
| `requirements.txt` | Python packages the scripts need. |

## Where the site uses them

The website does not read this folder. It uses copies:

| Site file | Copied from |
|---|---|
| `assets/favicon/*` | `brand/Logos/favicon/*` |
| `assets/logo/kind-galley-header.svg` | `brand/Logos/web/kind-galley-header.svg` |

If you regenerate these, copy them to the site locations above and push.

## Regenerating the files (Windows)

1. **One-time setup.** The scripts use Cairo for drawing. Install the GTK3 runtime for
   Windows (it provides Cairo) if it is not already installed. Georgia and Segoe UI come
   with Windows (`C:\Windows\Fonts`).
2. **Create a virtual environment** inside `brand/` so nothing is installed system-wide:

   ```powershell
   Set-Location <path to repo>\brand
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

   `.venv` must not be committed.
3. **Run the scripts you need**, from inside `brand/`:

   ```powershell
   python .\kg_make_symbol.py
   python .\kg_make_lockup_full.py
   python .\kg_make_lockup_short.py
   python .\kg_make_favicon.py
   python .\kg_make_header_logo.py
   ```

   Each prints the files it wrote into `Logos/`.
4. **If you changed the favicon or header logo**, copy them to the site (see the table
   above), commit and push. The deploy updates the live site and notifies search engines.

To change the design itself (colours, ivy, leaves), edit `kg_mark.py` and rerun every
script so all files stay in step.
