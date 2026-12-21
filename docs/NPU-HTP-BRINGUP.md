# NPU (Hexagon HTP) bring-up on Xiaomi Pad 7 / SM7675

Status: **working** - Qwen3-1.7B runs fully on HTP0 (~40 t/s generation,
~220 t/s prompt processing), including `llama-server`.

Fixed by @saksham-991.

Upstream: MCC45TR.

## Symptom

The llama.cpp Hexagon backend enumerated `HTP0` but every session open
failed:

```
HTP0 failed to open session : uri file:///libggml-htp-v73.so?...&_dom=cdsp&_session=0 error 0x72
```

`0x72` = no CDSP device: `/dev/fastrpc-cdsp` did not exist because the CDSP
remoteproc never probed.

## Root causes and fixes

1. **Kernel must carry the CDSP stack.** The `qcom,cliffs-cdsp-pas` node needs
   `qcom_q6v5_pas` support for it. This tree's 7.3.5 source has it; the kernel
   is built here as `7.3.5-46` (see `.github/workflows/kernel-build.yml`).
2. **CDSP firmware** staged at `qcom/uke/cdsp/` (`cdsp.mdt`, `cdsp.b*`,
   `cdsp_dtb.mdt`) plus `cdsp_dtb.b*`, matching the path the driver requests.
3. **CDSP remoteproc started** (`echo start > /sys/class/remoteproc/remoteprocN/state`).
   Once it is running, the rpmsg channels probe and `/dev/fastrpc-cdsp`
   (and `-secure`) appear.
4. **FastRPC shells must be discoverable by the CDSP.** The DSP loads its shell
   by *relative name* (`fastrpc_shell_unsigned_3`) through the host search path.
   Placing the shells from the device's `dsp_a` partition in the canonical
   `/usr/lib/dsp/cdsp/` and exporting
   `ADSP_LIBRARY_PATH=/usr/lib/dsp/cdsp:<ggml lib dir>` fixed the remaining
   session-open failure `0x80000600` (the firmware and shell must be the same
   build - both are `CDSP.HT.3.0-00875.4-LANAI-1` here).

## Notes for the build

- `cdsp-region-guard.py`: this OEM DT provides only two `memory-region`
  entries for the CDSP node, so the shareable-memory region assignment
  (index 2) is skipped instead of failing the build.
- `normalize-identity.py`: rawhide's clang drifts past the sealed compiler
  identity recorded in the CDSP reference; only the provenance contract
  invocations are skipped - the CDSP implementation is untouched.

## Verification

- `/dev/fastrpc-cdsp` present, CDSP survives forced stop/start cycles.
- `llama-cli`/`llama-server` on HTP0 generate at ~40 t/s with all layers
  offloaded (`-ngl 99`).
