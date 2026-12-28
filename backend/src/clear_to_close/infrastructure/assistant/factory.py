"""Builds the assistant engines from settings (composition helper for the API layer)."""

from __future__ import annotations

from dataclasses import dataclass, field

from clear_to_close.application.ports import (
    CopilotAnswerer,
    EmailDrafter,
    RiskExplainer,
    TitleCommitmentReader,
)
from clear_to_close.infrastructure.assistant.explanation import (
    FallbackRiskExplainer,
    LlmRiskExplainer,
    OfflineRiskExplainer,
)
from clear_to_close.infrastructure.assistant.fallback import (
    FallbackCopilot,
    FallbackEmailDrafter,
    FallbackTitleReader,
)
from clear_to_close.infrastructure.assistant.llm import LlmCopilot, LlmEmailDrafter, LlmTitleReader
from clear_to_close.infrastructure.assistant.llm_client import (
    AnthropicJsonLlm,
    AzureOpenAiJsonLlm,
    JsonLlm,
)
from clear_to_close.infrastructure.assistant.local_llm import LocalJsonLlm
from clear_to_close.infrastructure.assistant.offline import (
    OfflineCopilot,
    OfflineEmailDrafter,
    OfflineTitleReader,
)
from clear_to_close.infrastructure.config import Settings
from clear_to_close.infrastructure.config.settings import LlmProvider


@dataclass(frozen=True, slots=True)
class Assistant:
    """The AI capabilities, ready to use."""

    title_reader: TitleCommitmentReader
    drafter: EmailDrafter
    copilot: CopilotAnswerer
    engine: str
    explainer: RiskExplainer = field(default_factory=OfflineRiskExplainer)  # ADR-0012
    # Instant template drafts, for when the person would rather not wait for the model.
    quick_drafter: EmailDrafter = field(default_factory=OfflineEmailDrafter)


def _llm(settings: Settings, timeout: float | None = None) -> JsonLlm | None:
    timeout = timeout or settings.llm_timeout_seconds
    if settings.llm_is_local:  # ADR-0012: a model served on this machine
        return LocalJsonLlm(settings.llm_local_url, settings.llm_model, timeout)
    if not settings.llm_is_external or settings.llm_api_key is None:
        return None
    key = settings.llm_api_key.get_secret_value()
    if settings.llm_provider is LlmProvider.ANTHROPIC:
        return AnthropicJsonLlm(key, settings.llm_model, timeout)
    return AzureOpenAiJsonLlm(
        key,
        settings.llm_endpoint or "",
        settings.llm_model or "",
        timeout,
    )


def build_assistant(settings: Settings, llm: JsonLlm | None = None) -> Assistant:
    """Offline engines, or LLM engines with the offline ones as fallback."""
    reader, drafter, copilot = OfflineTitleReader(), OfflineEmailDrafter(), OfflineCopilot()
    injected = llm is not None
    llm = llm or _llm(settings)
    if llm is None:
        return Assistant(reader, drafter, copilot, engine=reader.engine)
    # The title reader runs inside an upload the page waits on, so it gets a shorter limit
    # and hands over to the offline rules in time (it never takes longer than the others).
    title_timeout = min(settings.llm_title_timeout_seconds, settings.llm_timeout_seconds)
    title_llm = llm if injected else (_llm(settings, title_timeout) or llm)
    return Assistant(
        FallbackTitleReader(LlmTitleReader(title_llm), reader),
        FallbackEmailDrafter(LlmEmailDrafter(llm), drafter),
        FallbackCopilot(LlmCopilot(llm), copilot),
        engine=llm.name,
        explainer=FallbackRiskExplainer(LlmRiskExplainer(llm), OfflineRiskExplainer()),
    )
