# Where tests live

This is the Chief Architect's ruling for test ownership. QA does not create a root `CMakeLists.txt`. That file, when it exists, is owned by the Architect.

| Owner | Path | How it runs |
| --- | --- | --- |
| Each library | `libs/<lib>/tests` and `libs/<lib>/mocks` | CTest, from that library's build. Not from a QA-owned root CMake. |
| QA & Performance | `/tests/**` | Cross-module tests and harnesses. Today that is `tests/qa` (pytest), `tests/spikes/s0` (Godot spike), and `tests/engine_free/placeholder_test.c` (the MSVC compile check until any `libs/` tree exists). |
| Architect | Root `CMakeLists.txt` | Not in this branch. T5 prints a skip when it is absent. That skip is not a failure. |

A library test does not move into `/tests` to become a QA test. A cross-module harness does not move into `libs/<lib>/tests`.
