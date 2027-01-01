# Printer design credits for 3D Print Rig

**Conversion notice, 1 January 2027.** 3D Print Rig converted the upstream STEP assemblies into triangulated GLB models for interactive viewing. The upstream contributors retain copyright in their designs. No upstream endorsement is implied.

Each project publishes its design under the **GNU General Public License, version 3 (GPLv3)**. GPLv3 also covers the corresponding model conversions. The models come [without warranty][gpl-warranty]. Each STEP link uses the exact project revision shown. Component links identify related projects and their terms. They document design history and build options, including alternatives to the parts shown.

## Source and changes

Use the revision-specific CAD downloads below for the original design files. The **[conversion source](source-kit/)** includes settings and local changes. The [asset list](assets.json) gives SHA-256 values for the upstream input, license, gzip transfer and decompressed output. Each printer directory includes its full upstream license. All five conversions are available under GPLv3. The viewer's separate terms do not limit the rights granted for these models.

3D Print Rig retained the assembly occurrences at their source poses, tessellated the parts, converted the display frame to metres with Y up, assigned part-level colours and built a fixed part index. The viewer reports bounds in millimetres with Z up. Some individual face colours are omitted. Selected triangulation gaps use the original boundary vertices, including the rod ends in Doron-Velta. The conversion does not repair the source solids. VORON Legacy has eight surfaces without triangles, and Tri-Zero has one. These are static visual references. Check fit, travel and machine dimensions against the original design.

The Doron-Velta export is a frame reference. Its CAD lacks an identifiable complete effector, and its rod centres are about 210 mm apart. The project's sample firmware specifies 215 mm. The frame keeps the CAD positions. No other head has been substituted.

### Download the converted files

The [boundary inputs](patches/) and [conversion scripts](source-kit/) are provided under [GPLv3](legacy/LICENSE). Use the matching STEP files and the scripts below to edit or rebuild a model. Each directory contains its model, part index, fixed profile and license. These models are for inspection only.

- [Tridex v13](tridex/)
- [VORON Legacy](legacy/)
- [Salad Fork 1.1](salad180/)
- [Tri-Zero Alpha 6](tri120/)
- [Doron-Velta R2 frame](velta/)

## Salad Fork 1.1, 180 mm

[PrintersForAnts/Salad_Fork commit `194efb6e01a3`][salad180] · [Project notes][salad180-readme] · [GPLv3][salad180-license]

[Download `180 CAD.step`][salad180-step]

[Yeriwyn][salad180-change] and the Printers for Ants contributors adapted Voron Design’s [Trident][trident-terms] for a 1515 extrusion frame. Version 1.1 uses [mini-BFI tensioners][bfi-parts] from clee’s [BFI project][bfi-terms]. The default configuration pairs the [Mini Stealthburner][v0-terms] with [Klicky][klicky-terms] by jlas1. [Boop][boop-terms] is an alternative probe. The separate [Captive Pins mod][sf-mod] carries an [MIT notice from Midnite3DP][sf-pins].

## VORON Legacy

[VoronDesign/Voron-Legacy commit `f89a32d7e213`][legacy] · [Project notes][legacy-readme] · [GPLv3][legacy-license]

[Download `VORON_Legacy_Assembly.step`][legacy-step] · [Fusion assembly][legacy-fusion]

Voron Design and its contributors released Legacy. [eddietheengineer][legacy-change] contributed the STEP export. The project’s [X carriage files][legacy-tools] include an [Afterburner][after-terms] umbilical anchor and printhead options for E3D V6, Slice Mosquito and TriangleLab Dragon.

## Tridex v13

[FrankenVoron/Tridex commit `e81abf1519dc`][tridex] · [Project notes][tridex-readme] · [GPLv3][tridex-license]

[Download `Tridex_Assembly v13.zip`][tridex-step] containing `Tridex_Assembly v13.step`.

[eddietheengineer][tridex-change] and the FrankenVoron contributors adapted [Voron Trident][trident-terms] for two independent carriages. Their [assembly guide][td-guide] specifies two [Stealthburner and Clockwork 2][sb-terms] toolheads, with a modified rear piece on the left and a custom endstop mount on the right.

## Doron-Velta R2 v20

[rogerlz/Doron-Velta commit `a82c296ccb51`][velta] · [Project notes][velta-readme] · [GPLv3][velta-license]

[Download `Doron_Velta_R2 v20.zip`][velta-step] containing `Doron_Velta_R2 v20.step` · [Fusion assembly][velta-fusion]

rogerlz and DoubleT developed the CAD for this independent delta printer. The [R2 notes][dv-log] credit chirpy for the [CraneFly effector][crane-project] ([GPLv3][crane-terms]), matrixray for the logo, timmit99 and seti118 for the fan mount, and timmit99 for the UHP-200 mount. The [parts list][dv-bom] treats Klicky as optional.

## Tri-Zero Alpha 6

[zruncho3d/tri-zero commit `16ffa62ee27f`][tri120] · [Project notes][tri120-readme] · [GPLv3][tri120-license]

| Variant | STEP download | File inside the ZIP | Fusion assembly |
| --- | --- | --- | --- |
| Standard, 120 mm | [STEP ZIP][tri120-step] | `Tri-Zero-Alpha6-2022-10-30.step` | [F3Z][tri120-fusion] |

Zruncho and the Tri-Zero contributors adapted [Voron Zero][v0-terms] for three belt-driven Z axes. [F-Zero][fzero-terms] informed the early design. The Alpha 6 MGN9C carriage draws on [Double Dragon][dd-terms] and [Dueling Zero][dv-terms]. The project specifies [ZeroClick][zero-terms] for probing. Its enclosure options include [BoxZero][box-terms] and [ZeroPanels][zp-terms] in [Tecnologic’s configuration][tecn-terms].

The [design credits][t0-credits] trace the tensioner to [MCMBen’s Block-and-Tackle Z][mcm], the 4.3-inch display mount to [Jeoje’s touchscreen mount][jeoje] and the Mini 12864 mount to [Gola’s V0 Trident Skirt Mix][gola]. Both [Fleafa’s fork][fleafa-terms] and [Voron Design’s VoronUsers repository][users-terms] publish GPLv3 terms.

## Probe design credits

[Klicky’s authors][klicky-source] acknowledge the [Quickdraw probe][quick-terms] by Annex Engineering and the [Euclid probe][euclid]. Their original designs have separate terms under the [Annex agreement][annex-terms] and [CC BY-NC-SA 4.0][cc], respectively. [ZeroClick’s authors][zero-credit] credit oldfar-t’s [Side Swipe v2.5 probe block][swipe-block] as the basis of their printable version.

[salad180]: https://github.com/PrintersForAnts/Salad_Fork/commit/194efb6e01a3322a893c5dad8d26a2e0d4a55a3d
[salad180-license]: https://github.com/PrintersForAnts/Salad_Fork/blob/194efb6e01a3322a893c5dad8d26a2e0d4a55a3d/LICENSE
[salad180-readme]: https://github.com/PrintersForAnts/Salad_Fork/blob/194efb6e01a3322a893c5dad8d26a2e0d4a55a3d/README.md
[salad180-change]: https://github.com/PrintersForAnts/Salad_Fork/commit/63d7afab36f604f96c7becb0a0139c5da4c124f5
[legacy]: https://github.com/VoronDesign/Voron-Legacy/commit/f89a32d7e21395170373096b9fd7d5918b2facdd
[legacy-license]: https://github.com/VoronDesign/Voron-Legacy/blob/f89a32d7e21395170373096b9fd7d5918b2facdd/LICENSE
[legacy-readme]: https://github.com/VoronDesign/Voron-Legacy/blob/f89a32d7e21395170373096b9fd7d5918b2facdd/README.md
[legacy-change]: https://github.com/VoronDesign/Voron-Legacy/commit/4fa391a6e68de3cffed23abe58c37f92d1087d26
[tridex]: https://github.com/FrankenVoron/Tridex/commit/e81abf1519dcd1ead141bc3ad16c281365a4d6df
[tridex-license]: https://github.com/FrankenVoron/Tridex/blob/e81abf1519dcd1ead141bc3ad16c281365a4d6df/LICENSE
[tridex-readme]: https://github.com/FrankenVoron/Tridex/blob/e81abf1519dcd1ead141bc3ad16c281365a4d6df/README.md
[tridex-change]: https://github.com/FrankenVoron/Tridex/commit/573d3ced379be56956d2a678f51ab38b30a106a7
[velta]: https://github.com/rogerlz/Doron-Velta/commit/a82c296ccb510cbbfe7076c85b129f3d522aef9e
[velta-license]: https://github.com/rogerlz/Doron-Velta/blob/a82c296ccb510cbbfe7076c85b129f3d522aef9e/LICENSE
[velta-readme]: https://github.com/rogerlz/Doron-Velta/blob/a82c296ccb510cbbfe7076c85b129f3d522aef9e/README.md
[tri120]: https://github.com/zruncho3d/tri-zero/commit/16ffa62ee27fda8cd667a1c7c67d906c60a2dd72
[tri120-license]: https://github.com/zruncho3d/tri-zero/blob/16ffa62ee27fda8cd667a1c7c67d906c60a2dd72/LICENSE
[tri120-readme]: https://github.com/zruncho3d/tri-zero/blob/16ffa62ee27fda8cd667a1c7c67d906c60a2dd72/README.md
[salad180-step]: https://raw.githubusercontent.com/PrintersForAnts/Salad_Fork/194efb6e01a3322a893c5dad8d26a2e0d4a55a3d/CAD/180%20CAD.step?raw=1
[legacy-step]: https://raw.githubusercontent.com/VoronDesign/Voron-Legacy/f89a32d7e21395170373096b9fd7d5918b2facdd/CAD/VORON_Legacy_Assembly.step?raw=1
[legacy-fusion]: https://github.com/VoronDesign/Voron-Legacy/blob/f89a32d7e21395170373096b9fd7d5918b2facdd/CAD/VORON_Legacy_Assembly.f3d
[velta-step]: https://raw.githubusercontent.com/rogerlz/Doron-Velta/a82c296ccb510cbbfe7076c85b129f3d522aef9e/CAD/Doron_Velta_R2%20v20.zip?raw=1
[velta-fusion]: https://github.com/rogerlz/Doron-Velta/blob/a82c296ccb510cbbfe7076c85b129f3d522aef9e/CAD/Doron_Velta_R2%20v20.f3d
[tri120-step]: https://raw.githubusercontent.com/zruncho3d/tri-zero/16ffa62ee27fda8cd667a1c7c67d906c60a2dd72/CAD/Tri-Zero-Alpha6-2022-10-30.step.zip?raw=1
[tri120-fusion]: https://github.com/zruncho3d/tri-zero/blob/16ffa62ee27fda8cd667a1c7c67d906c60a2dd72/CAD/Tri-Zero-Alpha6-2022-10-30.f3z
[tridex-step]: https://raw.githubusercontent.com/FrankenVoron/Tridex/e81abf1519dcd1ead141bc3ad16c281365a4d6df/CAD/Tridex_Assembly%20v13.zip?raw=1
[trident-terms]: https://github.com/VoronDesign/Voron-Trident/blob/3f72c630e81515ee4fc47098dd55d5a4538a2643/LICENSE
[sb-terms]: https://github.com/VoronDesign/Voron-Stealthburner/blob/c7b88ecfbfd3642aba2748cfd7762ecda2b7fc39/LICENSE
[v0-terms]: https://github.com/VoronDesign/Voron-0/blob/a0d5d1bc91d1b3bc0af6109384d8704f2bf97d10/LICENSE
[klicky-terms]: https://github.com/jlas1/Klicky-Probe/blob/ab86f91d47ac7353a0a7c7e0de26542dca00f63e/LICENSE
[boop-terms]: https://github.com/PrintersForAnts/Boop/blob/be0b3edd3bb4141debc22949c40d4d30cf10b5bb/LICENSE
[crane-terms]: https://github.com/chirpy2605/voron/blob/cc2e749d09d7f24418f9f8c73c90bcefb1e29584/LICENSE
[zero-terms]: https://github.com/zruncho3d/ZeroClick/blob/15a5d084ef9ea179b5a695fca5706c417b2433d6/LICENSE
[box-terms]: https://github.com/zruncho3d/BoxZero/blob/54bc228c5d81fba967d7a6b9e2fd85915297c2e9/LICENSE
[zp-terms]: https://github.com/zruncho3d/ZeroPanels/blob/1031df28c67faa700f402e3fb245da094e0c9d12/LICENSE
[fzero-terms]: https://github.com/zruncho3d/f-zero/blob/06a560c466f3c0f02115cc6d32788d100000c1cc/LICENSE
[dv-terms]: https://github.com/zruncho3d/DuelingZero/blob/7a85927dd0ee221bc8fa4290032449a11e584b16/LICENSE
[users-terms]: https://github.com/VoronDesign/VoronUsers/blob/8e5067f4f6457da8a552983dd210ec48c40be2ca/LICENSE.md
[fleafa-terms]: https://github.com/Fleafa/VoronUsers/blob/c321a816661e7267ab9fe54b58862ac82410174d/LICENSE.md
[dd-terms]: https://github.com/zruncho3d/double-dragon/blob/a620b045686d485edcfea3915def13ea8697b5bd/LICENSE
[after-terms]: https://github.com/VoronDesign/Voron-Afterburner/blob/3c03b4457e23b3b5e065233691127fd70c8889d4/LICENSE
[bfi-terms]: https://github.com/clee/VoronBFI/blob/3ae9aceab5db11d579f20dc23cccdab06e089ec1/LICENSE.txt
[quick-terms]: https://github.com/Annex-Engineering/Quickdraw_Probe/blob/90ffc6ad86e9b21b09139dd89395dd152c9ed2ea/LICENSE.md
[annex-terms]: https://github.com/Annex-Engineering/ANNEX-Engineering-License-Agreement/blob/3d70dee4f4bbef3ab149159d68260d5b848d1152/LICENSE.md
[tecn-terms]: https://github.com/Tecnologic/ZeroPanels/blob/e2d7055ca812e10dd084e7b386e7cc4a466355db/LICENSE
[sf-pins]: https://github.com/PrintersForAnts/Salad_Fork/blob/194efb6e01a3322a893c5dad8d26a2e0d4a55a3d/mods/pins/LICENSE
[sf-mod]: https://github.com/PrintersForAnts/Salad_Fork/blob/194efb6e01a3322a893c5dad8d26a2e0d4a55a3d/mods/pins/README.md
[legacy-tools]: https://github.com/VoronDesign/Voron-Legacy/tree/f89a32d7e21395170373096b9fd7d5918b2facdd/STLs/Gantry/X%20Carriage
[td-guide]: https://github.com/FrankenVoron/Tridex/blob/e81abf1519dcd1ead141bc3ad16c281365a4d6df/Documentation/1_assembly_instructions.md#L129-L137
[dv-bom]: https://github.com/rogerlz/Doron-Velta/blob/a82c296ccb510cbbfe7076c85b129f3d522aef9e/BOM.md#L42-L46
[dv-log]: https://github.com/rogerlz/Doron-Velta/blob/a82c296ccb510cbbfe7076c85b129f3d522aef9e/README.md#L44-L51
[crane-project]: https://github.com/chirpy2605/voron/blob/cc2e749d09d7f24418f9f8c73c90bcefb1e29584/general/CraneFly/README.md
[t0-credits]: https://github.com/zruncho3d/tri-zero/blob/16ffa62ee27fda8cd667a1c7c67d906c60a2dd72/README.md#L152-L162
[mcm]: https://github.com/Fleafa/VoronUsers/blob/c321a816661e7267ab9fe54b58862ac82410174d/printer_mods/MCMBen/Voron0_Block_and_Tackle_Z_Belt/README.md
[jeoje]: https://github.com/VoronDesign/VoronUsers/blob/8e5067f4f6457da8a552983dd210ec48c40be2ca/printer_mods/jeoje/4.3_Inch_Touchscreen_Mount/README.md
[gola]: https://github.com/VoronDesign/VoronUsers/blob/8e5067f4f6457da8a552983dd210ec48c40be2ca/printer_mods/golas/v0-trident-skirt-mix/README.md
[zero-credit]: https://github.com/zruncho3d/ZeroClick/blob/15a5d084ef9ea179b5a695fca5706c417b2433d6/README.md#L209-L215
[swipe-block]: https://github.com/oldfar-t/Side-Swipe-Magnetic-Probe/blob/fa06b432ab94f7f9a6814cbdab4366d8d2a2b4aa/Side_Swipe_STLs/Probe_Block_v2.5.STL
[euclid]: https://github.com/nionio6915/Euclid_Probe/blob/347b34cff38ccf146dc9a4df012c57b36d932fcf/README.md#L20
[cc]: https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode.en
[klicky-source]: https://github.com/jlas1/Klicky-Probe/blob/ab86f91d47ac7353a0a7c7e0de26542dca00f63e/README.md#L24-L48
[gpl-warranty]: https://github.com/VoronDesign/Voron-Legacy/blob/f89a32d7e21395170373096b9fd7d5918b2facdd/LICENSE#L589-L610
[bfi-parts]: https://github.com/clee/VoronBFI/blob/3ae9aceab5db11d579f20dc23cccdab06e089ec1/README.md#L39-L53
