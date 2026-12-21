#!/usr/bin/env python3
"""Guard the CDSP shareable memory-region assignment for the OEM DT.

The built driver's cliffs_cdsp_resource sets region_assign_idx = 2, but this
device's bootloader DT describes only two memory-region entries on the CDSP
node, so probe would fail with "unable to resolve shareable memory-region
index 0" before the remoteproc is even registered. The guard skips the
assignment (with a warning) when the index is absent, preserving the
maintainers' behavior on DTs that do provide it.
"""

import glob

PATCH = """--- a/drivers/remoteproc/qcom_q6v5_pas.c
+++ b/drivers/remoteproc/qcom_q6v5_pas.c
@@ -1096,6 +1096,13 @@
 \tif (!pas->region_assign_idx)
 \t\treturn 0;
 
+\tif (of_count_phandle_with_args(pas->dev->of_node, "memory-region", NULL) <=
+\t    pas->region_assign_idx) {
+\t\tdev_warn(pas->dev, "memory-region index %d absent; skipping shareable assignment\\n",
+\t\t\t pas->region_assign_idx);
+\t\treturn 0;
+\t}
+
 \tfor (offset = 0; offset < pas->region_assign_count; ++offset) {
 \t\tstruct resource res;
 
"""

patch_path = "/work/build/rpmbuild/SOURCES/zzz-cdsp-region-guard.patch"
open(patch_path, "w").write(PATCH)

spec = glob.glob("/work/build/rpmbuild/SPECS/*.spec")[0]
s = open(spec).read()
line = "git apply --whitespace=error %{_sourcedir}/zzz-cdsp-region-guard.patch"
assert line not in s
marker = "\n%build\n"
assert s.count(marker) >= 1
s = s.replace(marker, "\n" + line + "\n" + marker, 1)
open(spec, "w").write(s)
print("cdsp region guard injected into %prep")
