extends Node

## Headless smoke. CI requires S0_SMOKE_OK, C3_RATES_OK, and C7_FONT_OK.
## C3_RATES_OK only checks project settings. It is not a frame-time measurement.
## C7_FONT_OK checks the bundled OFL font has a glyph for the Bangla string.
## Looking at the glyphs on screen is still manual.


func _ready() -> void:
	var physics_hz := int(ProjectSettings.get_setting("physics/common/physics_ticks_per_second"))
	var max_steps := int(ProjectSettings.get_setting("physics/common/max_physics_steps_per_frame"))
	var ai_hz := int(ProjectSettings.get_setting("s0/ai_logic_hz"))
	if physics_hz == 60 and max_steps == 4 and ai_hz == 20:
		print("C3_RATES_OK")
	else:
		push_error("C3 rates expected 60 Hz, max steps 4, AI 20 Hz; got %s %s %s" % [physics_hz, max_steps, ai_hz])
		get_tree().quit(1)
		return
	if _bangla_font_ok():
		print("C7_FONT_OK")
	else:
		push_error("C7 bundled font did not resolve a Bangla glyph")
		get_tree().quit(1)
		return
	print("S0_SMOKE_OK")
	get_tree().quit(0)


func _bangla_font_ok() -> bool:
	var font := FontFile.new()
	var err := font.load_dynamic_font("res://fonts/NotoSansBengali-VF.ttf")
	if err != OK:
		return false
	var sample := "ঢাকা"
	var glyph := font.get_glyph_index(32, sample.unicode_at(0), 0)
	if glyph <= 0:
		return false
	var label := Label.new()
	label.text = sample
	label.add_theme_font_override("font", font)
	label.add_theme_font_size_override("font_size", 32)
	add_child(label)
	return true
