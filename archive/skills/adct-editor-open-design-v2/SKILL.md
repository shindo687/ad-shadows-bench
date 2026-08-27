---
name: adct-editor
description: Use when a closed registration decision is ready for an independent registry append.
---

# ADCT Editor

Consume only the exact closed Registration Reviewer receipt, its independently
handed-off digest, and current registry state. Verify byte identity,
independence, target key, duplicate/supersession rules, and that the proposed
record is exactly the one authorized by the receipt.

On success, append the record atomically and return the new registry identity.
Otherwise return `integrity-reject` without modifying registry state. The
Editor does not inspect Candidate source, reopen the Problem, rerun tests,
reinterpret scientific evidence, broaden claims, or repair an upstream receipt.
