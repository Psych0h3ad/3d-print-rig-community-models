# Printer motion studies

3D Print Rig converted these STEP assemblies on 2 January 2027 for free, noncommercial design study. The authors retain their respective rights. These are independent conversions with no endorsement or warranty. Each model and its motion data keep the individual terms below, separate from the application.

## Delta Flyer Refit

[Rolohaun Design and Kanrog](https://www.printables.com/model/1327596-delta-flyer-3d-printer/files) · [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Source file CAD/delta-flyer-refit.step, Printables file 7101161, SHA-256 `8b23deb5fd82e6c38e99184f4c1b6de39eeff4f161ef706b7588387a6bede232`.

[Mesh and motion](delta/) use the 147.2 mm rod spacing in this revision. The three carriages and six rods follow a calculated pose, including an estimated roll at the ball joints. The XY boundary and the position-dependent Z cap describe the preview. There are overlaps around joints, belts and rails in the reference assembly.

## BabyBelt

[Rob Mink, Printcepts](https://github.com/RobMink/Babybelt/tree/49f0c6f97736a6ab4561d0bf8e321e0d6e24f952) · [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) · [original notice](https://github.com/RobMink/Babybelt/blob/49f0c6f97736a6ab4561d0bf8e321e0d6e24f952/License.md). Source bb.stp, SHA-256 `ba0337c626b5245b44128da3b5215b01f0ca3d23d2af29c26aabb7b05520bcd1`.

[Mesh and motion](baby/) show the original machine. The roller turns independently of the reduction gear and belt. Gear and roller axes are offset in the source.

## Duender

[Sergei Irbenek (Irbis3D)](https://github.com/Irbis3D/Duender/tree/18d238559c5dcad91d79ddb36cc096e786cceddb) · [GPL version 2](COPYING). [MGN9H chassis](m9/) uses Frame, XY Axis MGN9H and Z Axis MGN9H. [MGN12H axes](m12/) use XY Axis MGN12H and Z Axis MGN12H in their own assembly position. These are mechanical subassemblies with no extruder, print head or electronics. The [official kits](https://github.com/Irbis3D/Duender/tree/18d238559c5dcad91d79ddb36cc096e786cceddb/STEP%20KITS) supply the solids. The [assembly reference](https://github.com/Irbis3D/Duender/blob/18d238559c5dcad91d79ddb36cc096e786cceddb/STEP%20KITS/README.md) supplies the placement datums. The source kits use different local coordinate systems for some components. The straight belt sections follow the carriage as a visual approximation.

[Editable sources and conversion](source/) include the five original compressed STEP kits, assembly matrices, motion groups and Python conversion scripts under GPL version 2. File stems fr, x9, z9, x12 and z12 correspond to the frame and respective XY and Z kits. The upstream files are unchanged. The scripts triangulate the bodies and reconstruct missing conical screw-tip facets from their two source rings. Degenerate facets from coordinate rounding are retained. Some meshes use face shading.

## Display conventions

All four conversions use indexed triangles, computed shading where available, body colors and metres for display. Some per-face appearances are simplified. Controls move selected assembly groups from their initial transforms. Preview offsets do not establish safe machine travel, firmware settings or freedom from interference.
