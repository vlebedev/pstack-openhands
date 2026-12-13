"""Local OpenHands SDK 1.69 support for pstack."""

from openhands.sdk import LLM, Agent, AgentContext, LLMProfileStore, Tool
from openhands.tools.file_editor import FileEditorTool
from openhands.tools.task import TaskToolSet
from openhands.tools.task_tracker import TaskTrackerTool
from openhands.tools.terminal import TerminalTool


class StreamingLLM(LLM):
    """Keep mandatory streaming when SDK 1.69's task manager copies the parent."""

    def model_copy(self, *, update=None, deep=False):
        if self.requires_streaming and update and update.get("stream") is False:
            update = {**update, "stream": True}
        return super().model_copy(update=update, deep=deep)


def load_model(profile: str) -> LLM:
    llm = LLMProfileStore().load(profile)
    if llm.requires_streaming:
        llm = StreamingLLM.model_validate(llm.model_dump())
        if not llm.requires_streaming or not llm.stream:
            raise RuntimeError("Profile must retain required streaming")
    return llm


def make_agent(
    profile: str, *, delegate: bool = False, context: str | None = None
) -> Agent:
    """Build a standalone agent with explicit plugin loading by the caller."""
    llm = load_model(profile)
    tools = [TerminalTool, FileEditorTool, TaskTrackerTool]
    if delegate:
        tools.append(TaskToolSet)
    return Agent(
        llm=llm,
        tools=[Tool(name=t.name) for t in tools],
        agent_context=AgentContext(
            system_message_suffix=context,
            load_user_skills=False,
            load_project_skills=False,
            load_public_skills=False,
        ),
    )
