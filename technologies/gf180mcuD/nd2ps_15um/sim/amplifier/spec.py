from averif import Spec, lib, in_range

spec = Spec("OpenSchnapp amplifier")

for tb in ("follower", "inverter"):
    ll = "30uV" if tb == "follower" else "300uV"
    ul = "45uV" if tb == "follower" else "450uV"
    spec.check(
        id=f"NOISE_{tb.upper()}",
        text=f"Integrated output noise ({tb})",
        measure=lib.integrated_noise,
        args={"analysis": f"noise_{tb}"},
        limit=in_range(ll,ul),
        corners=["nom"],
    )
