# Run from the repository root. CASE_PATH is the family directory or detector YAML.
SHELL := /bin/bash
.ONESHELL:
.SHELLFLAGS := -eu -o pipefail -c
CI_VIEW ?= both
export CI_VIEW

.PHONY: coverage verify calibrate detector
coverage:
	@test -n "$${CASE_PATH:?Set CASE_PATH to a family directory or detector YAML}"
	python tests/ci.py coverage

verify: coverage
	$(MAKE) -C "$$CASE_PATH" verify VIEW="$$CI_VIEW"
	python tests/ci.py measurements "$$CASE_PATH" "$$CI_VIEW"

calibrate: coverage
	@file="$$CASE_PATH/rnm.yaml"
	tmp=$$(mktemp -d)
	trap 'rm -rf "$$tmp"' EXIT
	git show "HEAD:$$file" > "$$tmp/committed"
	cp -p "$$file" "$$tmp/original"
	trap 'cp -p "$$tmp/original" "$$file" || exit 1; rm -rf "$$tmp"' EXIT
	before=$$(stat -c %i "$$file")
	$(MAKE) -C "$$CASE_PATH" rnm-calibrate
	# The fitter replaces the file atomically even when the result is identical.
	[[ -s "$$file" && "$$(stat -c %i "$$file")" != "$$before" ]] || {
		echo 'Calibration was not regenerated' >&2
		exit 1
	}
	PYTHONPATH="$$PWD:$${PYTHONPATH:-}" python tests/ci.py compare "$$tmp/committed" "$$file"

detector: coverage
	@build=$$(mktemp -d)
	cleanup() {
		local status=$$?
		if [[ -n "$${CI_REPORT_DIR:-}" ]]; then
			for report in "$$build"/mag/*.lvs.report "$$build"/gds/*.lyrdb; do
				[[ -f "$$report" ]] || continue
				cp "$$report" "$$CI_REPORT_DIR/" || status=1
			done
		fi
		rm -rf "$$build"
		exit "$$status"
	}
	trap cleanup EXIT
	$(MAKE) CONFIG="$$CASE_PATH" BUILD_DIR="$$build" test-rnm lvs drc
	$(MAKE) CONFIG="$$CASE_PATH" BUILD_DIR="$$build" klayout_drc 2>&1 | tee "$$build/klayout.log"
	python tests/ci.py klayout "$$build"
