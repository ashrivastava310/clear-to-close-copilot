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


def _llm(settings: Settings) -> JsonLlm | None:
    if settings.llm_is_local:  # ADR-0012: a model served on this machine
        return LocalJsonLlm(
            settings.llm_local_url, settings.llm_model, settings.llm_timeout_seconds
        )
    if not settings.llm_is_external or settings.llm_api_key is None:
        return None
    key = settings.llm_api_key.get_secret_value()
    if settings.llm_provider is LlmProvider.ANTHROPIC:
        return AnthropicJsonLlm(key, settings.llm_model, settings.llm_timeout_seconds)
    return AzureOpenAiJsonLlm(
        key,
        settings.llm_endpoint or "",
        settings.llm_model or "",
        settings.llm_timeout_seconds,
    )


def build_assistant(settings: Settings, llm: JsonLlm | None = None) -> Assistant:
    """Offline engines, or LLM engines with the offline ones as fallback."""
    reader, drafter, copilot = OfflineTitleReader(), OfflineEmailDrafter(), OfflineCopilot()
    llm = llm or _llm(settings)
    if llm is None:
        return Assistant(reader, drafter, copilot, engine=reader.engine)
    return Assistant(
        FallbackTitleReader(LlmTitleReader(llm), reader),
        FallbackEmailDrafter(LlmEmailDrafter(llm), drafter),
        FallbackCopilot(LlmCopilot(llm), copilot),
        engine=llm.name,
        explainer=FallbackRiskExplainer(LlmRiskExplainer(llm), OfflineRiskExplainer()),
    )
