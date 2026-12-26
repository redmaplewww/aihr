# TRACE: M0-FN-05 / M0-DES-05 -> docs/modules/M0-kernel-studio/functional.md
"""AIHR 业务模块注册入口：严格按有向无环拓扑顺序挂载 M1..M10。"""

from __future__ import annotations

from aihr.kernel.registry import AIHRModuleDescriptor

from . import (
    m1_blueprint_gates,
    m2_ingestion_redaction,
    m3_static_forensics,
    m4_scoring_router,
    m5_outbox_gate,
    m6_adversarial_exam,
    m7_redblue_interview,
    m8_executive_dossier,
    m9_knowledge_hub,
    m10_evolution_observer,
)


def load_all_business_descriptors() -> list[AIHRModuleDescriptor]:
    return [
        m1_blueprint_gates.get_descriptor(),
        m2_ingestion_redaction.get_descriptor(),
        m9_knowledge_hub.get_descriptor(),
        m3_static_forensics.get_descriptor(),
        m4_scoring_router.get_descriptor(),
        m5_outbox_gate.get_descriptor(),
        m6_adversarial_exam.get_descriptor(),
        m7_redblue_interview.get_descriptor(),
        m8_executive_dossier.get_descriptor(),
        m10_evolution_observer.get_descriptor(),
    ]
