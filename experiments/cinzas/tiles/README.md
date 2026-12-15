# Native room textures

| Files | Rooms |
|---|---|
| 0.tiles | Contact test |
| 1.tiles through 12.tiles | Twelve original Ash Garden scenes in atlas order |
| elenco.4bpp | 18 actors in catalogue order (skip the lily and Gardener), followed by four second forms in wing order. Each has a 16-colour CLUT and eight packed body keys. Rebuild this and the lily via `node experiments/cinzas/elenco.mjs ART_DIRECTORY` with FFmpeg and the twelve local sheets named in the script. |
| lirio.4bpp | 16-colour palette and 256 × 224 texture, including the seed. |
| actors.4bpp | Four CLUTs and the 256 × 224 actor, lift and attack sheet. |
| jardineira.4bpp | Room 12 only. Effects palette, 256 × 112 effects, 48 poses of 160 × 112 pixels and the cloth palette. Run `node experiments/cinzas/weave.mjs` to rebuild effects using the embedded artwork. To replace the artwork, pass the three original local concept sheets (`poses.png poses2.png renascida.png`, 1254 × 1254, FFmpeg required). |
| wings.pack | ZIP resource bank with the 4bpp scenes for rooms 13–44, their reverse layouts at 113–144 and four actor sheets with bridge and quest props. Read by name, never extracted. |
