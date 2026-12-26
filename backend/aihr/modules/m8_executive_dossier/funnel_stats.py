# TRACE: M8-FN-03 / M8-DES-03 / M8-IMPL-03 -> docs/modules/M8-executive-dossier/functional.md
"""M8 全局闭合招聘转化漏斗统计器（纯只读聚合 m0_envelopes，零直查业务私有表）。"""

from __future__ import annotations

import json
from typing import Any

from aihr.kernel.db_core import SQLiteKernel


def compute_funnel_overview(kernel: SQLiteKernel, *, job_slug: str | None = None) -> dict[str, Any]:
    """严格基于 M0 EnvelopeDepot 的最新信封聚合全链路人数漏斗与异常分支。"""
    with kernel.connect() as conn:
        rows = conn.execute(
            """
            SELECT e.envelope_type, e.subject_id, e.status_tag, e.payload_json
            FROM m0_envelopes e
            INNER JOIN (
                SELECT envelope_type, subject_id, MAX(version) AS max_v
                FROM m0_envelopes
                GROUP BY envelope_type, subject_id
            ) latest
            ON e.envelope_type = latest.envelope_type
               AND e.subject_id = latest.subject_id
               AND e.version = latest.max_v
            """
        ).fetchall()

    parsed_ok: set[str] = set()
    parsed_quarantine: set[str] = set()
    forensics_ok: set[str] = set()
    forensics_quarantine: set[str] = set()
    scored_exam: set[str] = set()
    scored_gray: set[str] = set()
    scored_hard_reject: set[str] = set()
    scored_low_fit: set[str] = set()
    scored_quarantine: set[str] = set()
    exam_graded: set[str] = set()
    exam_passed: set[str] = set()
    interview_done: set[str] = set()
    dossiers: set[str] = set()

    for r in rows:
        etype = str(r["envelope_type"])
        sid = str(r["subject_id"])
        status = str(r["status_tag"])
        try:
            payload = json.loads(str(r["payload_json"]))
        except Exception:
            payload = {}
        if job_slug and payload.get("job_slug") and payload.get("job_slug") != job_slug:
            continue

        if etype == "ParsedResumeEnvelope":
            if status == "OK":
                parsed_ok.add(sid)
            else:
                parsed_quarantine.add(sid)
        elif etype == "ForensicLedgerEnvelope":
            if status == "LLM_FULL_REVIEW":
                forensics_ok.add(sid)
            else:
                forensics_quarantine.add(sid)
        elif etype == "ScoringRouteEnvelope":
            if status == "EXAM_ELIGIBLE":
                scored_exam.add(sid)
            elif status == "PAUSED_GRAY_REVIEW":
                scored_gray.add(sid)
            elif status == "HARD_REJECTED":
                scored_hard_reject.add(sid)
            elif status == "ARCHIVED_LOW_FIT":
                scored_low_fit.add(sid)
            elif status == "QUARANTINE_RETRY":
                scored_quarantine.add(sid)
        elif etype == "ExamAssessmentEnvelope":
            exam_graded.add(sid)
            if payload.get("passed"):
                exam_passed.add(sid)
        elif etype == "InterviewAssessmentEnvelope":
            if status == "COMPLETED":
                interview_done.add(sid)
        elif etype == "ExecutiveDossierEnvelope":
            dossiers.add(sid)

    total_ingested = len(parsed_ok | parsed_quarantine)
    total_routed = len(scored_exam | scored_gray | scored_hard_reject | scored_low_fit | scored_quarantine)

    return {
        "job_slug": job_slug or "all",
        "stages": [
            {"stage": "M2_INGESTED", "label": "简历接收总量", "count": total_ingested},
            {"stage": "M2_OK", "label": "脱敏解析通过", "count": len(parsed_ok)},
            {"stage": "M3_REVIEWED", "label": "M3 深度审查完成", "count": len(forensics_ok)},
            {"stage": "M4_EXAM_ELIGIBLE", "label": "初筛过线待发信", "count": len(scored_exam)},
            {"stage": "M6_GRADED", "label": "18 分钟笔试完卷", "count": len(exam_graded)},
            {"stage": "M6_PASSED", "label": "笔试及格", "count": len(exam_passed)},
            {"stage": "M7_COMPLETED", "label": "七层追问面试完赛", "count": len(interview_done)},
            {"stage": "M8_DOSSIER", "label": "已生成终审报告", "count": len(dossiers)},
        ],
        "branches": {
            "m2_quarantine": len(parsed_quarantine),
            "m3_quarantine": len(forensics_quarantine),
            "m4_gray_review": len(scored_gray),
            "m4_hard_rejected": len(scored_hard_reject),
            "m4_low_fit": len(scored_low_fit),
            "m4_quarantine": len(scored_quarantine),
        },
        "closure_check": {
            "m2_closed": total_ingested == len(parsed_ok) + len(parsed_quarantine),
            "m4_total_routed": total_routed,
        },
    }
