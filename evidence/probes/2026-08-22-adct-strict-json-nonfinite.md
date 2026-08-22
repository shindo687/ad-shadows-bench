# ADCT strict JSON non-finite constant control

**Date:** 2026-08-22  
**Boundary:** shared public task-template loaders only

An independent public Vina task review showed that duplicate-key rejection did
not make the JSON loaders strict: Python's standard decoder accepted `NaN`,
`Infinity`, and `-Infinity` in the legacy scope, route-open scope, route-policy/
declaration, and task-author bundle paths.

RED controls called the three shared loaders directly with all three tokens.
The unchanged template accepted them. The narrow repair supplies
`parse_constant` rejection in the legacy scope, v0.4 scope, and v0.4 route
loaders; their self-tests and the repository test suite now cover the tokens.
The author skill/reference state the same requirement so instantiated task
validators must reject non-finite constants before schema or semantic checks.

This changes no JSON schema, task science, route, candidate, examiner,
tolerance, result, or second-order contract. Ordinary finite JSON numbers and
all prior duplicate-key controls remain accepted/green as appropriate.
