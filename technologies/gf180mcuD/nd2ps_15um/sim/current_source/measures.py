from averif import invalid, measure


@measure(unit="A")
def sink_current(ctx, branch: str, voltage: float):
    run = ctx.sim("dc", save=["VIA:p", "VIB:p"])
    return run.wave(branch).value_at(t=voltage)


@measure(unit="ohm")
def output_impedance(ctx, frequency: float):
    run = ctx.sim("ac", save=["vmir", "VVMIR:p"])
    return abs(run.wave("vmir") / run.wave("VVMIR:p")).value_at(f=frequency)


@measure(unit="%")
def current_mismatch(ctx):
    """Signed branch mismatch in percent, both outputs biased by V3."""
    run = ctx.sim("dcop", save=["VIA:p", "VIB:p"])
    ia = run.wave("VIA:p").value_at(t=0.0)
    ib = run.wave("VIB:p").value_at(t=0.0)
    if ia <= 0 or ib <= 0:
        return invalid("Both branches must sink positive current")
    return 200 * (ia - ib) / (ia + ib)
