"""Named launcher presets. Values are local SDK profile names, never credentials."""

from .roles import Roles

ASTRA = "gpt-6.3-astra"
SOL = "gpt-6.2-sol"
NEON = "gemini-4-neon-xhigh"
OPUS = "claude-opus-5-5-xhigh"

MAXIMUM_RIGOR = Roles(
    primary=f"{ASTRA}-medium",
    worker=f"{SOL}-high",
    reviewers=(f"{ASTRA}-xhigh", OPUS, NEON),
    routes={
        "architecture": f"{ASTRA}-xhigh",
        "feature": f"{SOL}-high",
        "bug-fix": f"{SOL}-xhigh",
        "refactor": f"{ASTRA}-high",
        "performance": f"{SOL}-high",
        "research": f"{ASTRA}-medium",
        "mechanical": f"{SOL}-medium",
        "writing": NEON,
        "verify": NEON,
    },
)

PRESETS = {"maximum-rigor": MAXIMUM_RIGOR}


def check_profile(name, llm):
    """Reject a misleading preset alias before using the workspace selection."""
    model, effort = name.rsplit("-", 1)
    provider = {"gpt": "openai", "gemini": "gemini", "claude": "anthropic"}[
        model.split("-")[0]
    ]
    if llm.model != f"{provider}/{model}" or llm.reasoning_effort != effort:
        raise ValueError(
            f"{name} requires {provider}/{model} at {effort}, found {llm.model} at {llm.reasoning_effort}"
        )
