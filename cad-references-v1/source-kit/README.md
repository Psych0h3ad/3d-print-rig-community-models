# Build five static CAD references

`build.py` converts one pinned STEP assembly into a fixed-pose GLB, an assembly manifest and a machine profile, then produces gzip copies of all three files. It rebuilds the face meshes and boundary patches from the CAD input by default. The kit contains source code and file identities only. The build reads local inputs and makes no network requests.

## Supply the upstream files

Use the links below for the chosen model. Save each CAD file under its original filename in `public-input/<slug>/` beside the kit. Save the corresponding license in the same folder as `LICENSE`. Keep the upstream notices with the supplied sources. [sources.json](sources.json) identifies the full revisions, upstream paths, original byte counts, archive members and SHA-256 digests.

| Slug | Upstream CAD file | STEP filename | License at the same revision |
| --- | --- | --- | --- |
| `tridex` | [Tridex_Assembly v13.zip](https://raw.githubusercontent.com/FrankenVoron/Tridex/e81abf1519dcd1ead141bc3ad16c281365a4d6df/CAD/Tridex_Assembly%20v13.zip?raw=1) | `Tridex_Assembly v13.step` | [LICENSE](https://raw.githubusercontent.com/FrankenVoron/Tridex/e81abf1519dcd1ead141bc3ad16c281365a4d6df/LICENSE?raw=1) |
| `legacy` | [VORON_Legacy_Assembly.step](https://raw.githubusercontent.com/VoronDesign/Voron-Legacy/f89a32d7e21395170373096b9fd7d5918b2facdd/CAD/VORON_Legacy_Assembly.step?raw=1) | `VORON_Legacy_Assembly.step` | [LICENSE](https://raw.githubusercontent.com/VoronDesign/Voron-Legacy/f89a32d7e21395170373096b9fd7d5918b2facdd/LICENSE?raw=1) |
| `velta` | [Doron_Velta_R2 v20.zip](https://raw.githubusercontent.com/rogerlz/Doron-Velta/a82c296ccb510cbbfe7076c85b129f3d522aef9e/CAD/Doron_Velta_R2%20v20.zip?raw=1) | `Doron_Velta_R2 v20.step` | [LICENSE](https://raw.githubusercontent.com/rogerlz/Doron-Velta/a82c296ccb510cbbfe7076c85b129f3d522aef9e/LICENSE?raw=1) |
| `salad180` | [180 CAD.step](https://raw.githubusercontent.com/PrintersForAnts/Salad_Fork/194efb6e01a3322a893c5dad8d26a2e0d4a55a3d/CAD/180%20CAD.step?raw=1) | `180 CAD.step` | [LICENSE](https://raw.githubusercontent.com/PrintersForAnts/Salad_Fork/194efb6e01a3322a893c5dad8d26a2e0d4a55a3d/LICENSE?raw=1) |
| `tri120` | [Tri-Zero-Alpha6-2022-10-30.step.zip](https://raw.githubusercontent.com/zruncho3d/tri-zero/16ffa62ee27fda8cd667a1c7c67d906c60a2dd72/CAD/Tri-Zero-Alpha6-2022-10-30.step.zip?raw=1) | `Tri-Zero-Alpha6-2022-10-30.step` | [LICENSE](https://raw.githubusercontent.com/zruncho3d/tri-zero/16ffa62ee27fda8cd667a1c7c67d906c60a2dd72/LICENSE?raw=1) |

For a ZIP, supply the original archive or its single extracted STEP. The build checks the archive and its member list when present. It verifies both files if both are present. A supplied license is also checked. The STEP digest is mandatory in every case. Preserve the original bytes, including line endings.

For example, a Tridex build can start with this layout.

```text
source-kit/
    README.md
    build.py
    ...
public-input/
    tridex/
        Tridex_Assembly v13.zip
        LICENSE
```

## Install

Use 64-bit CPython 3.13 on Windows and a local NTFS output directory with hard-link support. Run the following commands in PowerShell from `source-kit`. The offline example assumes the dependency wheels are available in a sibling directory named `wheels`.

```powershell
py -3.13 -m venv ..\cad-env
$python = "..\cad-env\Scripts\python.exe"
& $python -m pip install --no-index --find-links ..\wheels --only-binary=:all: -r .\requirements.txt
```

For a package-index install, omit `--no-index --find-links ..\wheels`. The OCCT bindings are pinned. The NumPy and Shapely entries specify compatible API ranges. Shapely supplies the GEOS constrained triangulation used for Velta, Salad Fork and Tri-Zero. Exact NumPy, GEOS, Python patch and zlib versions can affect byte identity. Keep the versions from a successful build with its outputs.

## Build

Choose one command at a time. The output directory for that command must be new. A failed run leaves its intermediates there. Use a new directory for a retry. Keep Python optimization disabled.

```powershell
& $python -B .\build.py tridex   --inputs ..\public-input --out ..\out-tridex
& $python -B .\build.py legacy   --inputs ..\public-input --out ..\out-legacy
& $python -B .\build.py velta    --inputs ..\public-input --out ..\out-velta
& $python -B .\build.py salad180 --inputs ..\public-input --out ..\out-salad180
& $python -B .\build.py tri120   --inputs ..\public-input --out ..\out-tri120
```

Use the driver for all stages. `bounded.py` permits one build per Windows session and launches one worker at a time. Each worker runs on one logical CPU under a Windows Job Object with a 512 MiB process memory limit, working-set monitoring and a 120 second wall limit. A worker failure stops the build. The output tree includes hard-linked intermediate files. Leave the work files unchanged throughout the run.

## Build stages

1. `inputs.py` verifies and stages the STEP. `split.py` follows the assembly graph, preserves STEP entity IDs and occurrence transforms, checks millimeter units and emits STEP batches in `work/parts/<slug>/`.
2. `native_base.py`, `rank.py` and `export_native.py` transfer each body by its batch rank and export face spans, positions and triangle indices. OCCT uses absolute deflection 0.14 mm and angle 0.46 radians. `pack.py` makes the first mesh inventory.
3. `feature.py` identifies missing and isolated spans. `delabella.py` tries the alternate mesher on eligible bodies at 0.01 mm and 0.23 radians. `cone_boundaries.py` recovers the analytic trims. `rebuild.py` selects compatible alternates or reconstructs eligible rings using existing boundary vertices. `verify_bridge.py` checks winding, seam edge pairs and unaffected spans. The result is in `work/refined/parts/<slug>/`.
4. `make_apex.py` and `apex.py` construct the finite cone ends for Tridex and Legacy. `boundaries.py`, `loops.py` and `trim_mesh.py` use the native wires and neighboring vertices for the other three models. `stage.py` inserts the selected arrays into empty spans and writes `work/final/parts/<slug>/`.
5. `pack.py`, `check_glb.py` and `linkage.py` serialize and check both refined and final meshes. The checks cover bounds, source occurrences, body membership, transforms, positions, normals and indices. The final flat GLB must match the pinned SHA-256 before framing.
6. `frame.py` adds one right-handed root and converts millimeters to meters. `prepare_rig.py` adds stable occurrence keys and writes the two JSON files. Both stages verify that the GLB binary chunk stays unchanged. `compress.py` uses gzip level 6, an empty filename and a zero timestamp.

| Slug | Source directions for right, up, front | Cone rings | Boundary patches | Empty spans remaining |
| --- | --- | ---: | ---: | ---: |
| tridex | +X, +Z, −Y | 21 | 7 | 0 |
| legacy | −Z, +Y, +X | 37 | 1 | 8 |
| velta | +X, +Z, −Y | 4 | 50 | 0 |
| salad180 | −Y, +Z, −X | 6 | 1 | 0 |
| tri120 | +X, +Z, −Y | 3 | 1 | 1 |

These are static display meshes with body-level materials. They preserve the published missing spans and degenerate-triangle counts. Legacy retains eight empty spans. Tri-Zero retains body 47, span 112. The public GLB and manifest store the mesh counts under `meshReview` and `review`. These previews make no claims about installation, clearance, motion or manufacturing suitability.

## Optional replay from boundary patches

No separate face dumps or NPZ files are required for the default build. To replay the final boundary arrays, add `--patches ..\patches` to a build command. This skips only boundary patch generation. The STEP transfer, alternate meshes, ring reconstruction, staging and all output checks still run.

Provide a flat directory with the exact filenames and SHA-256 values in [patches.json](patches.json) for the chosen slug. All five sets may share it. Only the 60 final NPZ files are listed. Extra NPZ files beginning with the selected slug and a hyphen are rejected. Each `<slug>-<body>-<span>.npz` uses the numeric STEP body ID and the zero-based face position in OCCT exploration order. Each contains only `v` (N by 3 float64 local positions in millimeters) and `t` (M by 3 integer indices into that patch, starting at zero). Pickled arrays are disabled.

| Slug | Body IDs | Span indices per body |
| --- | --- | --- |
| tridex | 52464, 52471, 52481, 52491, 52577, 52605 | 20 |
| tridex | 53182 | 19 |
| legacy | 8467 | 19 |
| velta | 13819, 13820, 13822, 13823, 13829, 13830, 13832, 13833, 13882, 13883, 13889, 13894 | 1, 7, 13, 19 |
| velta | 13944 | 35, 55 |
| salad180 | 21579 | 21 |
| tri120 | 9605 | 325 |

Regenerated NPZ files go to `work/patch-work/`. Their ZIP container metadata may vary. The build checks the regenerated geometry through the flat GLB and final file digests. Supplied NPZ files must also match the individual file hashes.

## Verify the outputs

[outputs.json](outputs.json) holds the flat GLB hash and both the decoded and gzip byte counts and SHA-256 hashes. The build verifies every decoded file, every gzip file and a streamed decompression of each gzip file. It creates the final `<out>/<slug>/` directory only after all comparisons pass.

| Location relative to the chosen output | Contents |
| --- | --- |
| `work/final/models/<slug>.glb` | Flat model in source millimeters |
| `work/preview/<slug>.glb` | Framed model in meters before adding part keys |
| `work/community/<slug>/` | `model.glb`, `assembly_manifest.json`, `machine_profile.json` |
| `<slug>/` | `model.glb.gz`, `assembly_manifest.json.gz`, `machine_profile.json.gz` |
| `work/files.json` | File identities for this run |

If a comparison fails, check the original input bytes and the toolchain at the first failing stage. If only gzip differs, check the Python and zlib versions. Keep the reference hashes unchanged.
