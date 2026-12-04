extends Node

## Headless smoke marker. CI treats a missing S0_SMOKE_OK line as a failure.


func _ready() -> void:
	print("S0_SMOKE_OK")
	get_tree().quit(0)
