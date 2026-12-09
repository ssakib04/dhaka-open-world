extends Node
## Local stand-in for DowSave.register_section. Not the Gameplay save module.

var providers: Dictionary = {}


func register_section(section: StringName, provider: Object) -> void:
	providers[String(section)] = provider
