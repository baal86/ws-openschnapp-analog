from averif import measure


@measure(unit="A")
def sink_current(ctx, branch: str, voltage: float):
    run = ctx.sim("dc", save=["VIA:p", "VIB:p"])
    return run.wave(branch).value_at(t=voltage)


@measure(unit="ohm")
def output_impedance(ctx, frequency: float):
    run = ctx.sim("ac", save=["vmir", "VVMIR:p"])
    return abs(run.wave("vmir") / run.wave("VVMIR:p")).value_at(f=frequency)
