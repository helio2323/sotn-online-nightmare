# Nightmare artwork

Original AI-generated artwork for the Nightmare launcher. No game disc data.
The two areas are visual concepts. They do not install stages, affect collisions or write to saves.

| File | Purpose |
|---|---|
| eclipse.png | Title scene |
| jardim.png | Jardim das Cinzas, view of the greenhouse |
| jardim-elenco.png | Lily, moth, lantern guardian and the blind gardener |
| arquivo.png | Arquivo das Molduras, view of the gallery |
| arquivo-elenco.png | Mask, scribe, lady and the restorer |

The room grid, sprite bounds, scale and floor anchors live in launcher/ui/screens/nightmare.py.
The atlas uses the arrow keys to change areas and inspect entries. Enter cycles through the scene, map and bestiary.

The garden uses cinzas/Jardim.png, a 2048 × 1536 atlas of 31 cells,
and four transparent native-resolution portraits (0.png to 3.png).
cinzas/atlas.json stores the 12 room rectangles in castle coordinates
with origin (2,32), door anchors in pixels and platform runs in 16 px
units. The older jardim illustrations above remain as concept references.
Click a numbered room to inspect the scene. Up and down browse rooms.

The garden artwork now follows the approach, ossuary and laboratory palettes.
Its 12 scenes can also be tested in a separate experimental local session.
The launcher itself only browses the preview.
