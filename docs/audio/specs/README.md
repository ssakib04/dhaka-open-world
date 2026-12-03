# Audio spec tables

Engine-neutral data for events, buses, concurrency, and zones. These are design tables, not runtime assets, and they contain **no binary audio**.

When an engine is accepted (a later ADR), a programmer maps these names onto **engine-native** buses and emitters. Do not add a `/Content` tree or paid middleware to satisfy this folder.

| File | Contents |
| --- | --- |
| [event-catalog.md](event-catalog.md) | `evt.*` event stems and payloads |
| [buses-and-priority.md](buses-and-priority.md) | Bus tree, ducking, priority, voice caps |
| [zone-presets.md](zone-presets.md) | Zone IDs and starting gain offsets for the opening area and later expansion |
