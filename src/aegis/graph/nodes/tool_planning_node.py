from aegis.llm.router import LLMRouter
from aegis.llm.schemas import TaskType


class ToolPlanningNode:

    def __init__(self, llm_router: LLMRouter):
        self.llm_router = llm_router

    async def execute(self, state):

        response = await self.llm_router.ainvoke(
            state["messages"],
            task=TaskType.TOOL_PLANNING,
            tools=state["available_tools"],
        )

        # tool_iteration is counted in ExecuteToolsNode only.
        return {
            "llm_response": response,
            "messages": [*state["messages"], response.raw_response],
        }