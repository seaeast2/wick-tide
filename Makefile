STUDIO ?= $(HOME)/works/dumlet-studio
GAME := wick
WICK_LINK_ZIP := dist/link.zip
run level-run: export STUDIO_ES=1
include $(STUDIO)/runtime/iso/content.mk
include $(STUDIO)/runtime/link/game.mk

.PHONY: test-pointer test-content test test-arm test-layers test-visibility test-saves
test: pc
	$(PREVIEW) STUDIO_ES=1 python3 tests/replay.py
test-arm: package
	python3 tests/replay.py --arm
test-layers: pc
	$(PREVIEW) ./build/wick --compare 2>build/layers.log
	cat build/layers.log
	python3 tests/layers.py
test-visibility: pc
	$(PREVIEW) STUDIO_ES=1 ./build/wick --visibility
	./build/wick --visibility
test-saves: pc
	python3 tests/saves.py

test-content:
	python3 tests/content.py

test-pointer: pc
	$(PREVIEW) python3 tests/pointer.py

.PHONY: test-localization
test-localization: pc
	$(PREVIEW) python3 tests/localization.py

.PHONY: test-weapons
test-weapons: pc
	python3 tests/weapons.py

.PHONY: test-motion
test-motion: pc
	$(PREVIEW) python3 tests/motion.py

.PHONY: test-rain
test-rain: pc
	$(PREVIEW) python3 tests/rain.py

.PHONY: test-title
test-title: pc
	$(PREVIEW) python3 tests/title.py

.PHONY: test-districts
test-districts: pc
	python3 tests/districts.py

.PHONY: test-ward
test-ward: pc
	$(PREVIEW) python3 tests/ward.py

.PHONY: test-classes
test-classes: pc
	$(PREVIEW) python3 tests/classes.py

.PHONY: test-weapon-fx test-bosses
test-weapon-fx: pc
	$(PREVIEW) python3 tests/weapon_fx.py
test-bosses: pc
	$(PREVIEW) python3 tests/bosses.py

.PHONY: test-people
test-people: pc
	$(PREVIEW) python3 tests/people.py

.PHONY: test-viewport
test-viewport: pc
	bash -ec 'project="$$PWD"; cd "$(STUDIO)"; source scripts/godot-env.sh; exec "$$bin" --audio-driver Dummy --path "$$project" --script res://tests/viewport.gd'

.PHONY: test-balance
test-balance: pc
	$(PREVIEW) python3 tests/balance.py
