# Mouse and frame-time reports

With CS2 running, save a local Markdown snapshot:

```sh
./fix-cs2-wayland --report > cs2-report.md
```

Review the file and fill in the user-reported section before sharing. Leave
unknowns as-is. Describe mouse movement and frame-time spikes before and after
Alt+Tab. Average FPS alone cannot establish latency or frame pacing.

The command only prints Markdown. It does not upload data or edit game files.
Live evidence needs one accessible game process; a successful export does not
mean Wayland was verified. With CS2 closed, one unambiguous installation can
still supply its manifest build and packaging from the owning client root.
Use `STEAM_DIR=/path/to/Steam` to select that client, not an external library.
GPU IDs list visible PCI vendor and device models, not necessarily the GPU in use.

## Example (synthetic)

```markdown
# CS2 mouse and frame-time report

## Observed

- Installed CS2 build: 27215354
- Steam packaging: Snap
- GPU PCI IDs: 1002:73bf
- Session: wayland

## Live evidence

- Requested SDL driver: wayland
- Wayland compositor: connected
- Mapped SDL: bundled
- SDL SHA-256: 7445af86375cdfd80145e9a7914cea3db23b92e5ac0fdfee657fb9d3c6c7c61b
- Native Wayland verified: yes

## User-reported

- FPS: unknown
- Refresh rate: unknown
- VRR: unknown
- VSync: unknown
- Alt+Tab symptoms: unknown
```
