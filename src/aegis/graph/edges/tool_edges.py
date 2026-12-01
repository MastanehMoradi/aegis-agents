def route_after_tool_planning(state):

    response = state["llm_response"]

    if not response.tool_calls:
        return "continue"

    if (
        state.get("tool_iteration", 0)
        >= state.get("max_tool_iterations", 5)
    ):
        return "max_iterations_reached"

    return "execute_tools"