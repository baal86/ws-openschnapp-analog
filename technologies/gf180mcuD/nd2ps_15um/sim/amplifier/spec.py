from averif import Spec, lib, gt

spec = Spec("OpenSchnapp amplifier")

# Smoke check only. Set a noise budget once a baseline has been reviewed.
spec.check(
    id="N1",
    text="Unity-gain output RMS noise is positive (0.1 Hz to 500 kHz)",
    measure=lib.integrated_noise,
    limit=gt("0 V"),
    corners=["nom"],
    tags=["noise", "smoke"],
)
