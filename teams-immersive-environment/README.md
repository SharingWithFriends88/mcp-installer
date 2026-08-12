# Team Harbor Plaza — Teams Immersive GLB Environment

Custom `.glb` meeting environment for **Microsoft Teams Immersive events**.

## Deliverables

| File | Purpose |
| --- | --- |
| `assets/TeamHarborPlaza.glb` | Uploadable custom environment |
| `assets/TeamHarborPlaza_thumbnail.png` | Environment picker thumbnail |
| `assets/TeamHarborPlaza_manifest.json` | Stats + upload checklist |

## Space layout

**Team Harbor Plaza** is a walkable amphitheater for team meetings and all-hands style immersive events:

- Circular plaza floor with entrance path on +Z
- Raised central stage and lectern focus block
- Three concentric seating arcs facing the stage
- Perimeter columns, low outer wall, and open canopy rings
- Clean backdrop wall (no Teams-managed screens embedded — add those in Customize)
- Side gathering nooks with planter accents

Hierarchy root: `TeamHarborPlaza` (single root node). No cameras, no baked lights, no Mesh/Teams runtime objects.

## Teams requirements checklist

Per [Use custom environments in Teams immersive events](https://learn.microsoft.com/en-us/microsoftteams/teams-immersive-custom-environments):

- Format: binary glTF (`.glb`)
- File size: recommended ≤ 100 MB (hard upload limit 250 MB)
- Draw calls: recommended &lt; 500
- Textures: under 60 megapixels total (this asset uses solid PBR colors only)
- Remove cameras / baked lights / legacy Mesh objects before upload

Validate in the [Babylon.js Sandbox](https://sandbox.babylonjs.com/) before uploading.

## Upload to Teams

1. Open **Teams desktop** → **Events** → **Manage** → **View Immersive Collections**
2. Create or open a Collection → **Environments** → **Upload environment**
3. Name it `Team Harbor Plaza`, upload `TeamHarborPlaza.glb`, and attach `TeamHarborPlaza_thumbnail.png`
4. Under **Actions**, choose **Create template**
5. Schedule an immersive event and select the new template
6. Optional: **Customize in immersive** to add SharePoint/OneDrive images, videos, or extra `.glb` models

Docs: [Immersive Collections](https://learn.microsoft.com/en-us/microsoftteams/teams-immersive-collections)

## Local preview

Serve the folder (browsers block `file://` GLB loads), then open the preview page:

```bash
cd teams-immersive-environment
python3 -m http.server 8765
# open http://localhost:8765/preview/
```

Or drag `assets/TeamHarborPlaza.glb` into the [Babylon.js Sandbox](https://sandbox.babylonjs.com/).

## Regenerate

```bash
pip install -r requirements.txt
python scripts/generate_meeting_environment.py
```

Optional output directory:

```bash
python scripts/generate_meeting_environment.py --out-dir ./assets
```

## Notes

- Keep the backdrop wall clear; Teams provides screen-share / content objects at runtime during customization.
- Geometry is intentionally low-poly and merged by material (6 draw calls) for min-spec devices.
- This folder is independent of the root `mcp-installer` package.
