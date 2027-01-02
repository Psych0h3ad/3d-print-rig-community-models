# Duender conversion

These files and scripts are available under [GPL version 2](../COPYING). The original kits were created by Sergei Irbenek (Irbis3D). The assembly poses, preview groups and conversion scripts were prepared by 3D Print Rig on 2 January 2027.

Use a clean working directory containing this source directory named source. Use Python with NumPy and OCP 8. Run Python without optimization. For each kit in fr, x9, z9, x12, z12, substitute its stem for K in the steps below.

1. Run `python source/expand.py K` and `python source/split.py K` to expand the kit and index its solids.
2. Use a fresh constrained process for each batch. Run `python -X faulthandler -B source/export_native.py K N` with N starting at zero and ending at the displayed batch count minus one. Set RIG_NATIVE_JOBS=1. Run one process at a time with a 512 MiB memory limit and 120 second timeout. Stop on any error.
3. Run `python source/inventory.py K`, `python source/kit_fix.py K` and `python source/kit_glb.py K` in that order.
4. After processing all five inputs, run `python source/join_kits.py m9` and `python source/join_kits.py m12`. Output folders must be new. Keep the original kit order and mesh indexing when using the supplied motion maps. Other kernel versions can change tessellation and vertex order, especially on belts.

The JSON files include the kit occurrence number, assembly occurrence number and column-major placement matrix for every part. The preview groups target assembly occurrence numbers. The two axes kits use their original assembly placement. m9 includes the frame.
