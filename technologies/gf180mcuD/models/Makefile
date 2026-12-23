PDK ?= gf180mcuD
MODEL ?= $(PDK_ROOT)/$(PDK)/libs.tech/ngspice/sm141064.ngspice

# Re-evaluate the path even if a different installation has older timestamps.
.PHONY: FORCE
nom.cir: nom.cir.in FORCE
	@test -f "$(MODEL)" || { echo "Missing $(MODEL). Set PDK_ROOT or MODEL." >&2; exit 1; }
	@awk -v model="$(abspath $(MODEL))" '{sub(/@MODEL@/, model); print}' $< > $@.tmp
	@if cmp -s $@.tmp $@; then rm $@.tmp; else mv $@.tmp $@; fi
