# Weapon template sprites — digest of DoubleStar's guide

**Source:** DoubleStar, [How to create sprites for custom weapon shapes](https://mod.io/g/crypt/r/how-to-create-sprites-for-custom-weapon-shapes), a mod.io community guide. The page showed 7 min read and Updated 3y 11mo ago (captured 2026-12-18); user confirmed the guide is official-liked. Provenance, capture time and extract SHA-256 are in the communityGuides block of [data/snapshot.json](../data/snapshot.json).
**Scope:** how to read, paint and pack the sprite sheet (weapon template) for a custom weapon shape. It does not teach the APIs that register weapon shape, material or weaponPattern; for those search docs for CustomWeapons.Shape / customWeapons or read a bundled mod.
**Evidence level:** this is a digest of a 2022 community guide. This pass only read the guide text; I did not run NecroWeaponTemplateHelper or put a template into the game. The layer roles and colour conventions come from the guide and were not re-tested item-by-item against v4.2.1 assets. For exact field names and the final look, docs, real assets and the game remain authoritative.

## The five parts of a weapon template

The guide splits the information in a weapon template into five kinds (one image usually has several split panels: you first make a single drawn sheet, then a helper converts it to "split" format):

1. **Base** — the weapon itself. The material's primary/secondary colour recolours it; directional multi-frame art (crossbow, rifle, ...) is also drawn in Base.
2. **Shine** — three separate highlight patterns; a material uses one or a blend. For example Gold uses left, Glass middle, Obsidian right. Make it monochrome.
3. **Glow** — an emissive outline plus small sparkles. Used by materials for certain state/bonus effects.
4. **Auxiliary** — three supporting layers: the first for jeweled / frost weapon details; the other two are gradients.
5. **Overlay** — a layer drawn unchanged on top (for example the gem on a Staff or the smoke on a Rifle). It occupies the top half of the right-hand panel; the bottom half is empty.

## What the Base colours mean

The guide gives two ways to say the same thing:

- **Practical view:** body grey; outline black; red/yellow/brown → handle, blue → grip, magenta → guard, cyan → tip, green → detail.
- **Technical view:** a material has a primary colour and a set of secondary colours. A Base pixel's **saturation** chooses primary (low saturation) or secondary (high saturation); its **hue** chooses which secondary (adjacent hues blend).

| hue (0-360) | Material field |
|---|---|
| 0 (red), 60 (yellow) | handleColor |
| 120 (green) | detailColor |
| 180 (cyan) | tipColor |
| 240 (blue) | gripColor |
| 300 (magenta) | guardColor |

These are starting colours, not hard rules: draw the shape first and adjust colour later. The guide recommends finishing the shape before colouring; draw multi-frame orientations now too. **A checkable order:** draw Base → convert to split → paint shine/glow/aux/overlay → convert back to game format → set the merged image as the shape's texture.

## Per-layer notes

- **Glow:** the outline must be pure white `#ffffff`; you can hand-edit the outline (e.g. to sharpen the tip). For sparkles use `#bfbfbf` first, then `#535353` for larger spots or extra stars.
- **Shine:** three monochrome silhouettes in the upper panel, each with a distinct pattern (Gold=left, Glass=middle, Obsidian=right). Mod materials can use any one or mix them at different strengths. Fill all three, not just one.
- **Auxiliary 1:** jeweled gems, frost dots and similar detail; also monochrome. The guide suggests starting from the vanilla template; trial and error is normal.
- **Auxiliary 2/3:** two monochrome gradients. The first usually follows the blade (bottom-middle of the split sheet), the second is usually perpendicular to it (bottom-right). Vanilla is not perfectly consistent — look at real examples.
- **Overlay:** the **upper half** of the top-right panel, unchanged; leave the lower half empty. Use it only if you want extra unmodified pixels on top of the weapon.
- The guide notes there is no absolute style rule; vanilla assets are the most direct examples, and mod materials can reuse and blend shine.

## Tool workflow (NecroWeaponTemplateHelper)

The workflow described by the guide:

1. Draw a single Base image first (including multi-frame art) in any editor that supports transparency. The author also shares a link to the vanilla weapon template images (Dropbox link in the guide).
2. Open [NecroWeaponTemplateHelper](https://github.com/doublestar621/NecroWeaponTemplateHelper/releases) (Java 6+), then Select Image → `Template to Split` → Convert. This makes a `split-...` image, which you edit in your image editor.
3. To convert a vanilla game-format sheet to split, choose `Game to Split` the same way.
4. Paint glow, shine, aux and overlay on the split sheet. Save it.
5. Back in the helper: Select Image → `Split to Game` → Convert to get the `merged-...` image.
6. Put it in the mod's gfx directory and point `texture` at it in the shape definition (the guide's last screenshot; check current docs/search results for CustomWeaponShape for the exact field). In-game asset paths are usually `mods/<Namespace>/...` or a mod-relative asset path — follow same-version docs and a bundled running example.

**Caveat:** the guide only says "set the texture to path"; it is not the authority for the API field name or path convention. Check [scripting-contract.md](scripting-contract.md) and the docs before writing the shape.

## What to look up now

- Converting text to the helper changes panel layout: use the actual split sheet produced by NecroWeaponTemplateHelper. This page has no exact pixel coordinates.
- `docs.py search "customWeapons.Shape"`, `docs.py search "weaponPattern"`; or `source.py search "weaponPattern" --scope scripts --limit 20`.
- [Rendering](topics/technical-concepts/rendering.md), [Animations](topics/technical-concepts/animations.md), [new-item.md](new-item.md) (for a normal pickup item and its 24x24 sprite).
- Not checked: the helper's current release, whether the vanilla template download link still works, whether every layer layout from the 2022 guide is unchanged in v4.2.1, and the mod-material blend-strength field.
