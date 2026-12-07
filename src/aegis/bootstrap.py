"""Composition root: wires every component of the architecture together."""

from dataclasses import dataclass

from langgraph.checkpoint.base import BaseCheckpointSaver

from aegis.agents.diagnosis import LLMDiagnosisAgent, RuleBasedDiagnosisAgent
from aegis.agents.investigation import InvestigationAgent
from aegis.agents.planning import LLMPlanningAgent, RuleBasedPlanningAgent
from aegis.agents.retrieval import LLMRetrievalAgent, RuleBasedRetrievalAgent
from aegis.approvals.service import ApprovalService
from aegis.config import load_mcp_servers_config, load_models_config, load_tool_security_config
from aegis.llm.registry import PROVIDER_FACTORIES, AdapterFactory, ProviderRegistry
from aegis.llm.router import ModelRouter
from aegis.llm.schemas import TaskType
from aegis.memory.store import IncidentMemoryStore
from aegis.observability.telemetry import Telemetry
from aegis.prompts.registry import PromptRegistry, render_prompt
from aegis.reliability.budgets import TenantQuotaService
from aegis.retrieval.knowledge import (
    DEMO_TENANT,
    demo_runbook_index,
    demo_service_graph,
    seed_demo_memory,
)
from aegis.retrieval.sources import IncidentHistorySource
from aegis.retrieval.system import RetrievalSystem
from aegis.security.policy import ToolSecurityPolicy
from aegis.settings import API_KEY_ENV_VARS, Settings
from aegis.tools.builtin import DEMO_INCIDENTS, IncidentRepository, create_builtin_registry
from aegis.tools.executor import SecureToolExecutor
from aegis.tools.mcp import MCPToolProvider
from aegis.tools.registry import ToolRegistry
from aegis.workflow.graph import IncidentWorkflow, WorkflowLimits


class ConfigurationError(RuntimeError):
    pass


@dataclass
class Container:
    settings: Settings
    telemetry: Telemetry
    incidents: IncidentRepository
    memory: IncidentMemoryStore
    tools: ToolRegistry
    tool_executor: SecureToolExecutor
    approvals: ApprovalService
    router: ModelRouter | None
    retrieval: RetrievalSystem
    workflow: IncidentWorkflow
    mcp: MCPToolProvider

    async def connect_mcp(self) -> None:
        config = load_mcp_servers_config(self.settings.config_dir / "mcp_servers.yaml")
        await self.mcp.connect_all(config.servers)

    async def aclose(self) -> None:
        await self.mcp.aclose()
        self.memory.close()


def build_container(
    settings: Settings,
    *,
    checkpointer: BaseCheckpointSaver | None = None,
    provider_factories: dict[str, AdapterFactory] = PROVIDER_FACTORIES,
) -> Container:
    telemetry = Telemetry()

    # Tools: registry -> security policy -> approvals -> secure executor
    incidents = IncidentRepository()
    tools = create_builtin_registry(incidents)
    policy = ToolSecurityPolicy(
        load_tool_security_config(settings.config_dir / "tool_security.yaml")
    )
    approvals = ApprovalService(policy.approver_roles)
    tool_executor = SecureToolExecutor(tools, policy, approvals, telemetry=telemetry)

    # Retrieval system over vector / graph / structured sources
    memory = IncidentMemoryStore(settings.memory_db_path)
    if settings.seed_demo_data:
        for incident in DEMO_INCIDENTS:
            incidents.add(DEMO_TENANT, incident)
        seed_demo_memory(memory)

    retrieval = RetrievalSystem(
        [demo_runbook_index(), demo_service_graph(), IncidentHistorySource(memory)],
        telemetry=telemetry,
    )

    # Agents, backed by the model router unless running offline
    router = None
    if settings.offline:
        retrieval_agent = RuleBasedRetrievalAgent()
        diagnosis_agent = RuleBasedDiagnosisAgent()
        planning_agent = RuleBasedPlanningAgent()
    else:
        models = load_models_config(settings.config_dir / "models.yaml")
        providers = ProviderRegistry.from_config(models, settings.api_keys, provider_factories)
        if not len(providers):
            raise ConfigurationError(
                "No LLM provider is configured. Set one of "
                f"{sorted(API_KEY_ENV_VARS.values())} or run in offline mode."
            )

        router = ModelRouter(
            providers,
            models.tasks,
            telemetry=telemetry,
            quota_service=TenantQuotaService(),
        )
        prompts = PromptRegistry(settings.prompts_dir)

        def system_prompt(task: TaskType) -> str:
            policy = models.tasks[task]
            return render_prompt(prompts.load(policy.prompt_id, policy.prompt_version))

        retrieval_agent = LLMRetrievalAgent(router, system_prompt(TaskType.RETRIEVAL_PLANNING))
        diagnosis_agent = LLMDiagnosisAgent(router, system_prompt(TaskType.DIAGNOSIS))
        planning_agent = LLMPlanningAgent(
            router, system_prompt(TaskType.REMEDIATION_PLANNING), tools
        )

    workflow = IncidentWorkflow(
        investigation_agent=InvestigationAgent(tool_executor),
        retrieval_agent=retrieval_agent,
        diagnosis_agent=diagnosis_agent,
        planning_agent=planning_agent,
        retrieval_system=retrieval,
        tool_executor=tool_executor,
        approvals=approvals,
        telemetry=telemetry,
        limits=WorkflowLimits(
            max_tokens_per_run=settings.max_tokens_per_run,
            max_cost_per_run_usd=settings.max_cost_per_run_usd,
        ),
        checkpointer=checkpointer,
    )

    return Container(
        settings=settings,
        telemetry=telemetry,
        incidents=incidents,
        memory=memory,
        tools=tools,
        tool_executor=tool_executor,
        approvals=approvals,
        router=router,
        retrieval=retrieval,
        workflow=workflow,
        mcp=MCPToolProvider(tools),
    )


async def create_container(
    settings: Settings,
    *,
    checkpointer: BaseCheckpointSaver | None = None,
) -> Container:
    container = build_container(settings, checkpointer=checkpointer)
    if settings.enable_mcp:
        await container.connect_mcp()
    return container
