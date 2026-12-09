# System dependency graph (rev 2 — Godot + engine-free libs)
Arrow `A --> B` means A depends on B's public API. Dotted = event listener only.
```mermaid
graph LR
  subgraph EngineFree[libs/ engine-free C++20]
    core[dow_core]
    rg[dow_roadgraph]
    tile[dow_tile]
    va[dow_vehicle_api]
    tl[dow_traffic_logic]
    nl[dow_npc_logic]
    sv[dow_save]
    ms[dow_mission]
  end
  subgraph Engine[game/modules + extensions/ Godot adapters]
    mW[world]
    mV[vehicle]
    mT[traffic]
    mN[npc]
    mG[gameplay]
    mM[mission]
    mA[audio]
  end
  rg --> core
  tile --> core
  tile --> rg
  va --> core
  tl --> rg
  tl --> va
  nl --> core
  nl --> va
  sv --> core
  ms --> core
  mW --> tile
  mW --> rg
  mT --> tl
  mT --> mV
  mT --> mW
  mV --> va
  mN --> nl
  mN --> mW
  mN --> mV
  mG --> sv
  mG --> mV
  mG --> mN
  mM --> ms
  mM --> mG
  mM --> mW
  mA -.-> mG
  mA -.-> mV
  mA -.-> mN
```
Lint rule (CI T0): `libs/**` may not include engine headers (`godot_cpp`, `godot/`); a module may only use another module's public interface listed above; no cycles.
