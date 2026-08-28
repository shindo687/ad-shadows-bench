# Environment pin

`requirements-observed.txt` is the exact successful local Python 3.13.12
environment. The Problem repo fixes pyFAI 2026.5.0, NumPy 2.5.2 and SciPy
1.18.1; the remaining versions are the dependencies resolved during this
collection run.

The `sichuan2` build must install this file without modification and record the
platform, wheel/source choice, and complete post-install freeze. A platform
unable to resolve the same wheels must stop and report the difference rather
than silently upgrading.

