# openschnapp/librelane_plugin_openschnapp/__init__.py
from pathlib import Path
from typing import List, Tuple

from librelane.config import Variable
from librelane.state import State
from librelane.steps import Step
from librelane.steps.step import ViewsUpdate, MetricsUpdate

SUBMODULE_ROOT = Path(__file__).resolve().parent.parent


@Step.factory.register()
class PrepareMacros(Step):
    id = "Openschnapp.PrepareMacros"
    name = "Prepare Openschnapp Macros"

    inputs = []
    outputs = []

    config_vars = [
        Variable(
            "OPENSCHNAPP_CMD",
            List[str],
            "Command run inside the openschnapp submodule.",
            default=["make", "macros"],
        ),
    ]

    def run(self, state_in: State, **kwargs) -> Tuple[ViewsUpdate, MetricsUpdate]:
        # all work happens in the submodule; log goes to this step's run dir
        self.run_subproc
