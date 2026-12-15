# Evidence tar lite

Deterministic ustar of a ChronoForge **run directory** (fixed mtime/uid/gid + `manifest.json` hashes).

```bash
chronoforge evidence-pack runs/fail --out runs/fail/evidence.tar
chronoforge evidence-verify runs/fail/evidence.tar
```

**Is:** portable evidence of observed bytes for sharing / CI artifacts.  
**Is not:** binary distribution ship, attestation, trusted timestamp, PASS.

Gap `unix_portable_tar` = **lite** (evidence only). Binary portable tar remains LATER.
