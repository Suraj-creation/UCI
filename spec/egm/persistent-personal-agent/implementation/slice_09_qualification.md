# N9 capability qualification and handoff

Scenario C remains open. The release boundary is the pinned, sealed Windows worksheet on a synthetic level-8 store. Live browser egress, native desktop, interactive terminal, persistent profile handback, hostile workload execution and deployment require additional evidence. [Design](slice_09_design.md) · [Runtime research](slice_09_runtime_research.md) · [Verification results](slice_09_results.md)

## Capability matrix

| Capability | Implementation | Evidence and qualification | Remaining requirement |
| --- | --- | --- | --- |
| Runtime selection | Native scoped inventory, readiness, exact qualification precondition and missing-capability denial. | In the Windows worksheet native suite. | Add another backend only after real, capability-specific qualification and canonical identity binding. |
| Semantic browser, scoped file and artifact | Closed worksheet, origin-private storage, exact verified report and owner withdrawal. | Qualified on Windows 11 Home x64 build 26200, Chromium Headless Shell 143.0.7499.4, image SHA-256 `d1c7405e677df7d81139d70b05c7bed19828e4beeb1f16db73426cb7fc598d15`. | Broader navigation, browser downloads and arbitrary workspace access require a separately qualified capability. |
| Owner takeover, stop and restart | Native control command, fenced step, mandatory Windows Job witness, scratch/profile cleanup and fresh job for owner input. | Same-host and closed fixture. Canonical receipt and reservation recover by original ID. | No live display session or retained holder handback. The owner may end the run and start a new run from a blank checkpoint. |
| Live HTTPS and network enforcement | Fixed anonymous host GET operator probe with inert text readback in the no-network browser. | Operator-only. Scoped local AppContainer denial and browser harness egress evidence apply to the sealed evaluation. | Actual running isolated browser and terminal with trusted egress and exact allowed-origin enforcement. |
| Desktop observation and input | Unavailable on the worksheet. | Blocked by infrastructure. | Private isolated display, separate input lease, trusted observer and fresh-state control transfer. |
| Terminal | Fixed AppContainer Node read in the stopped-profile probe. | Operator probe only. | A real scoped workload in a qualified guest, with process-tree, output, cancellation and network limits. |
| Persistent profile and handback | Controlled profile retained across three stop-confirmed probe identities. | Probe evidence only. | Product integration with a restart-persistent lease, exact bytes, exclusive custody, revocation and fresh holder observations. |
| Resource and filesystem accounting | Shared allowance, bounded browser operations/output, process count, wall-clock deadline and Job memory. | Scoped limits. Scratch cleanup and file integrity are checked independently of publication. | Write-time workspace/profile bytes and file quotas, NTFS alternate streams, metadata and capacity supervision. |
| N4 and N7 | Consequential dispatch remains on N4. N7 exact approval remains required. N8 reports are outside the closed memory source catalogue. | Existing native and browser regressions. | External side effects and production memory policy require their own qualification. |
| KVM, host loss, restore and rollout | Read-only host/image preflight and optional running-domain inventory. | XML and digest contract tests. Live KVM preflight refused the current Windows host. | Actual guest, separately witnessed stop and filesystem custody, writable restore, deployment monitoring and physical-device coverage. |

## Reproducible gates

Run from the repository root with a 64-bit CPython linked to SQLite 3.51.3 or newer and the existing repo dependencies. On the evaluation host use the existing qualified interpreter. The N8 harness phases are intentionally reused for this extension.

```powershell
$q = 'C:/tmp/aven-n3/venv/Scripts/python.exe'
& $q scripts/verify_responsibility_slice.py --phase n8-native
& $q scripts/verify_responsibility_slice.py --phase n8-browser
& $q scripts/verify_responsibility_slice.py --phase effects
& $q scripts/verify_responsibility_slice.py --phase contracts --check
& $q -m scripts.n8_readonly_probe --synthetic
& $q -m scripts.n8_profile_probe
```

The exact anonymous live GET is a separate operator test. It needs the existing authorization for `https://example.com`, a fresh sandbox and working public DNS and TLS. Run `& $q -m scripts.n8_readonly_probe` once. Report the actual byte count and hash. Public content can change.

On an approved, dedicated Linux qualification host, first run the host and image check. Run it again against the actual disconnected bring-up domain when the operator has it running.

```bash
python -m scripts.n8_kvm_preflight /srv/aven/guest.raw --sha256 "$GUEST_IMAGE_SHA256"
python -m scripts.n8_kvm_preflight /srv/aven/guest.raw --sha256 "$GUEST_IMAGE_SHA256" --domain "$AVEN_DOMAIN_UUID"
```

The second command checks the named active x86-64 KVM guest, dynamic sVirt declarations, configured vCPU and memory bounds, exactly one read-only raw boot disk path and the initial disconnected device policy. It reads local libvirt in read-only mode. A pass returns `scenario_c_qualified: false`. The operator must separately observe QEMU's open image/volume identity and security label, actual host and guest interfaces, and successful stop and cleanup. XML and a current file hash cannot establish those observations.

## Full Scenario C continuation

1. **Assignment and execution.** Provision a bounded private desktop guest with a scoped work volume. Freeze the image, policy, runtime identity and required capabilities before changing AVEN selection. Confirm an ineligible request leaves the original ledger and payer untouched. Run the worksheet from AVEN, test exactly the approved anonymous HTTPS retrieval through the enforced narrow broker, and verify a permitted terminal operation and the browser-generated file.
2. **Takeover and continuity.** Independently witness the old process/display controller stopped and the volume detached. Observe desktop and browser through the qualified relay. Continue as the owner, transfer to a fresh agent only after the same witnesses and fresh authority and state. Otherwise end the run and start a new qualified job. Record the last confirmed logical state and new holder identity.
3. **Governance and loss.** Verify exact report hash, second-account refusal, withdrawal, and separate N4/N7 decisions. Inject a dropped response, timeout, owner/agent/supervisor loss, provider/host loss and cleanup failures. Recover the original IDs, hold the original reservation until confirmed, and check no stale operation can publish. Exercise profile expiry, quota and writable coordinated restore against real retained state.
4. **Cleanup.** Verify original domains and process trees are stopped, scoped resources and retained copies follow policy, network receipts agree with the allowed request, and billing has stopped. Run the native desktop and actual device journeys before any release claim.

The next milestone is a single private KVM assignment starting with the disconnected preflight, actual stop and exclusive-volume witnesses, then a controlled desktop and file exchange. The owner needs to identify the approved host and fixture image and authorize any provisioning or spend separately.
