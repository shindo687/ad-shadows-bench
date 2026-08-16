"""Record-level implementations behind the AD-BENCH pilot problems.

`docs/problems/<id>.md` is the authority; this package only executes what those
specs froze. Modules here are the HOST side (the shared model every arm sees) and
the measurement plumbing. The candidate side is reached only through `adapters/`.
"""
