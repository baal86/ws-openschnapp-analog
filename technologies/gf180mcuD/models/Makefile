PDK ?= gf180mcuD
MODEL ?= $(PDK_ROOT)/$(PDK)/libs.tech/ngspice/sm141064.ngspice

CORNERS := nom mismatch process statistical ff ss
MODEL_FILES := $(addsuffix .cir,$(CORNERS))

.PHONY: all FORCE clean

all: $(MODEL_FILES)

nom.cir ff.cir ss.cir: GLOBAL = 0
nom.cir ff.cir ss.cir: MISMATCH = 0

# Deterministic, paired MOS/resistor corners for the current mirror.
ff.cir: SECTION = ff
ss.cir: SECTION = ss
SECTION = statistical

mismatch.cir: GLOBAL = 0
mismatch.cir: MISMATCH = 1

process.cir: GLOBAL = 1
process.cir: MISMATCH = 0

statistical.cir: GLOBAL = 1
statistical.cir: MISMATCH = 1

$(MODEL_FILES): models.cir.in FORCE
	@test -f "$(MODEL)" || { echo "Missing $(MODEL)"; exit 1; }
	@sed -e 's|@MODEL@|$(abspath $(MODEL))|g' \
	     -e 's|@SECTION@|$(SECTION)|g' \
	     -e 's|@GLOBAL@|$(GLOBAL)|g' \
	     -e 's|@MISMATCH@|$(MISMATCH)|g' \
	     $< > $@.tmp
	@if cmp -s $@.tmp $@; then rm $@.tmp; else mv $@.tmp $@; fi

clean:
	rm -f $(MODEL_FILES)
