# Vehicles and traffic

Notes on the first drivable vehicle, later traffic, and local vehicle types including rickshaws and CNGs live in this directory. The Vehicle & Traffic Engineer owns it.

Design notes. They follow Godot 4.7.x (ADR-001, pending spike S-0) and road-graph schema `dow-road-graph/1.1`. Architect rulings on the two vehicle contracts, `DowVehicle` / `DowSandboxVehicle`, the seated camera, tick rates, and the schema file are in `06`. They are marked to land in the next `feature/architecture` docs commit (SHA to follow). These notes are not that commit. ADR-0002 on this branch's base still says no engine is selected; see `00-README.md`.

- [00-README.md](00-README.md) — pack index, evidence labels, and the repository facts these notes follow
- [01-vehicle-catalog.md](01-vehicle-catalog.md) — real-world baselines and per-vehicle notes
- [02-vehicle-architecture.md](02-vehicle-architecture.md) — physics model, handling, damage, and data schema
- [03-driving-mechanics-m2-cng.md](03-driving-mechanics-m2-cng.md) — Milestone 2 driving spec for the CNG auto-rickshaw
- [04-traffic-ai-design.md](04-traffic-ai-design.md) — traffic AI (plan of record: Milestone 3)
- [05-vehicle-asset-specs.md](05-vehicle-asset-specs.md) — dimensions, budgets, and rigs
- [06-interface-needs-and-open-questions.md](06-interface-needs-and-open-questions.md) — requests to the Chief Architect, World Gen, and GTA-1
- [07-sources.md](07-sources.md) — numbered sources for the `[S#]` tags
