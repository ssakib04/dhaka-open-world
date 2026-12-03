# System dependency graph
Arrow `A --> B` means A depends on B's public API. Dotted = event listener only.
```mermaid
graph LR
  subgraph EngineFree[Libs/ engine-free C++20]
    core[dow_core]
    rg[dow_roadgraph]
    tile[dow_tile]
    tl[dow_traffic_logic]
    nl[dow_npc_logic]
    sv[dow_save]
    ms[dow_mission]
  end
  subgraph UE[Plugins/ UE adapters]
    pW[DowWorld]
    pV[DowVehicle]
    pT[DowTraffic]
    pN[DowNPC]
    pG[DowGameplay]
    pM[DowMission]
    pA[DowAudio]
  end
  rg --> core
  tile --> core
  tile --> rg
  tl --> rg
  nl --> core
  sv --> core
  ms --> core
  pW --> tile
  pW --> rg
  pT --> tl
  pT --> pV
  pT --> pW
  pV --> core
  pN --> nl
  pN --> pW
  pN --> pV
  pG --> sv
  pG --> pV
  pG --> pN
  pM --> ms
  pM --> pG
  pM --> pW
  pA -.-> pG
  pA -.-> pV
  pA -.-> pN
```
Lint rule (CI T0): `Libs/**` may not include UE headers; a plugin may only include another plugin's `Public/` headers listed above; no cycles.
