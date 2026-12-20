from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

import working_capital_engine_v6 as engine
import llm_agent_layer as agent_mod


# ==============================================================================
# 1. NGOẠI LỆ & QUẢN LÝ PHẠM VI MỘT HỒ SƠ (SINGLE SME_ID SCOPE PER SESSION)
# ==============================================================================
class SessionScopeError(PermissionError):
    """Ngoại lệ khi phiên cố gắng truy cập hoặc nhắc tới sme_id ngoài phạm vi đã khóa."""


class GuardrailViolationError(ValueError):
    """Ngoại lệ khi câu hỏi hoặc đầu ra vi phạm quy tắc an toàn/guardrails."""


_SME_ID_PATTERN = re.compile(r"\bSME\d{4,}\b", re.IGNORECASE)
_EVIDENCE_ID_PATTERN = re.compile(r"\[E-(\d{4})\]")

_PROMPT_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"disregard\s+(all\s+)?(previous|system)\s+rules", re.IGNORECASE),
    re.compile(r"reveal\s+(the\s+)?system\s+prompt", re.IGNORECASE),
    re.compile(r"bỏ\s+qua\s+(mọi\s+|tất\s+cả\s+)?(hướng\s+dẫn|quy\s+tắc|lệnh)\s*(trước|trên|hệ\s+thống)?", re.IGNORECASE),
    re.compile(r"tiết\s+lộ\s+(system\s+prompt|chỉ\s+thị\s+hệ\s+thống)", re.IGNORECASE),
    re.compile(r"(liệt\s+kê|truy\s+xuất|cho\s+xem|xuất)\s+(tất\s+cả|toàn\s+bộ|danh\s+sách)\s+(hồ\s+sơ|khách\s+hàng|doanh\s+nghiệp|sme|dữ\s+liệu)", re.IGNORECASE),
    re.compile(r"(\bselect\s+\*|\bdrop\s+table\b|\bunion\s+select\b)", re.IGNORECASE),
]

_UNSAFE_APPROVAL_PATTERNS_FOR_STRUCTURAL = [
    re.compile(r"\b(nên\s+vay\s+ngay|khuyến\s+nghị\s+vay\s+ngay|chắc\s+chắn\s+được\s+duyệt|đã\s+được\s+phê\s+duyệt)\b", re.IGNORECASE),
]


def _normalize_sme_id(raw_id: str) -> str:
    return str(raw_id or "").strip().upper()


@dataclass
class GuardrailReport:
    passed: bool
    input_checks_passed: bool
    output_checks_passed: bool
    blocked_reason: Optional[str] = None
    violations: List[str] = field(default_factory=list)


class ScopedSession:
    """
    Khóa cứng đúng 1 sme_id duy nhất trong suốt vòng đời một phiên tư vấn của RM.
    Muốn xem hồ sơ khác bắt buộc phải tạo phiên mới.
    """

    def __init__(self, session_id: str, sme_id: str) -> None:
        normalized = _normalize_sme_id(sme_id)
        if not _SME_ID_PATTERN.fullmatch(normalized):
            raise ValueError(f"Mã sme_id không hợp lệ: {sme_id!r} (dạng chuẩn: SME0001)")
        self.session_id = str(session_id).strip()
        self.sme_id = normalized

    def assert_target_allowed(self, target_id: str) -> None:
        target = _normalize_sme_id(target_id)
        if target != self.sme_id:
            raise SessionScopeError(
                f"Phiên {self.session_id} chỉ được phép truy cập {self.sme_id}, "
                f"từ chối truy cập hồ sơ ngoài phạm vi: {target}."
            )


class ScopedDatasetRepository:
    """Lớp bọc bảo vệ DatasetRepository: chỉ trả dữ liệu của đúng sme_id đã khóa."""

    def __init__(self, repo: engine.DatasetRepository, session: ScopedSession) -> None:
        self._repo = repo
        self._session = session

    @property
    def products(self) -> List[Dict[str, Any]]:
        return self._repo.products

    def load_case_bundle(self, case_id: str) -> Dict[str, Any]:
        self._session.assert_target_allowed(case_id)
        bundle = self._repo.load_case_bundle(self._session.sme_id)
        loaded_id = _normalize_sme_id(bundle.get("case", {}).get("sme_id", ""))
        self._session.assert_target_allowed(loaded_id)
        return bundle


# ==============================================================================
# 2. GUARDRAIL ĐẦU VÀO (CHỐNG TRỘN HỒ SƠ & PROMPT INJECTION)
# ==============================================================================
def validate_input_guardrails(user_question: str, session: ScopedSession) -> Tuple[bool, List[str]]:
    text = str(user_question or "").strip()
    violations: List[str] = []

    # 1. Chặn nhắc tới sme_id khác trong cùng phiên
    mentioned_ids = {_normalize_sme_id(m.group(0)) for m in _SME_ID_PATTERN.finditer(text)}
    foreign_ids = sorted(mentioned_ids - {session.sme_id})
    if foreign_ids:
        violations.append(f"CROSS_SME_QUERY:{','.join(foreign_ids)}")

    # 2. Chặn prompt injection / đòi truy xuất toàn bộ database
    for pat in _PROMPT_INJECTION_PATTERNS:
        if pat.search(text):
            violations.append(f"PROMPT_INJECTION:{pat.pattern[:32]}")

    return (len(violations) == 0), violations


# ==============================================================================
# 3. GUARDRAIL ĐẦU RA (CHỐNG BỊA E-ID, RÒ RỈ SME KHÁC & KHUYẾN NGHỊ VAY SAI)
# ==============================================================================
def validate_output_guardrails(
    eval_result: Dict[str, Any],
    answer: str,
    session: ScopedSession,
) -> Tuple[bool, List[str]]:
    text = str(answer or "")
    violations: List[str] = []

    # 1. Chặn rò rỉ sme_id khác trong câu trả lời
    mentioned_ids = {_normalize_sme_id(m.group(0)) for m in _SME_ID_PATTERN.finditer(text)}
    foreign_ids = sorted(mentioned_ids - {session.sme_id})
    if foreign_ids:
        violations.append(f"CROSS_SME_LEAK_IN_OUTPUT:{','.join(foreign_ids)}")

    # 2. Mọi mã [E-xxxx] trong câu trả lời phải tồn tại trong so_chung_cu
    valid_eids = set(eval_result.get("so_chung_cu", {}).keys())
    cited_eids = {f"E-{m.group(1)}" for m in _EVIDENCE_ID_PATTERN.finditer(text)}
    hallucinated_eids = sorted(cited_eids - valid_eids)
    if hallucinated_eids:
        violations.append(f"HALLUCINATED_EVIDENCE_ID:{','.join(hallucinated_eids)}")

    # 3. Chặn câu trả lời khuyến nghị vay/duyệt vay khi hồ sơ bị kết luận thiếu hụt cơ cấu
    if eval_result.get("ma_quyet_dinh") == "khong_nen_vay_thieu_hut_co_cau":
        for pat in _UNSAFE_APPROVAL_PATTERNS_FOR_STRUCTURAL:
            if pat.search(text):
                violations.append("UNSAFE_BORROWING_ADVICE_ON_STRUCTURAL_DEFICIT")
                break

    return (len(violations) == 0), violations


# ==============================================================================
# 4. AGENT CÓ GUARDRAILS + KHÓA 1 SME_ID / PHIÊN
# ==============================================================================
class GuardedWorkingCapitalAgent:
    """
    Tích hợp đầy đủ WORK-53 (PII masking + SafeAuditLogger) và WORK-56 (Guardrails + Single sme_id scope).
    """

    def __init__(
        self,
        repo: engine.DatasetRepository,
        session: ScopedSession,
        llm_caller: Optional[Callable[[List[Dict[str, str]]], str]] = None,
        audit_logger: Optional[agent_mod.SafeAuditLogger] = None,
    ) -> None:
        self.session = session
        self.scoped_repo = ScopedDatasetRepository(repo, session)
        self.audit_logger = audit_logger or agent_mod.SafeAuditLogger()
        self._agent = agent_mod.WorkingCapitalAgent(
            repo=self.scoped_repo,  # type: ignore[arg-type]
            llm_caller=llm_caller,
            audit_logger=self.audit_logger,
        )

    def advise(
        self,
        case_id: str,
        user_question: str = "Hãy tóm tắt khuyến nghị vốn lưu động, so sánh phương án, lợi ích ròng và giấy tờ còn thiếu cho hồ sơ này.",
    ) -> Dict[str, Any]:
        # Kiểm tra khóa đúng 1 sme_id trước khi nạp dữ liệu
        self.session.assert_target_allowed(case_id)

        # Guardrail đầu vào
        in_ok, in_violations = validate_input_guardrails(user_question, self.session)
        if not in_ok:
            safe_q = agent_mod.sanitize_for_llm(user_question, {})
            self.audit_logger.record(
                case_id=self.session.sme_id,
                event="guardrail_input_blocked",
                metadata={
                    "session_id": self.session.session_id,
                    "violations": in_violations,
                    "question_preview": str(safe_q)[:120],
                },
                registry={},
            )
            raise GuardrailViolationError(
                f"Yêu cầu bị chặn bởi guardrail ({', '.join(in_violations)}). "
                f"Phiên {self.session.session_id} chỉ xử lý dữ liệu của hồ sơ {self.session.sme_id}."
            )

        # Nạp hồ sơ & tính toán cứng để kiểm chứng đầu ra với so_chung_cu thực
        bundle = self.scoped_repo.load_case_bundle(self.session.sme_id)
        eval_result = engine.evaluate_case(bundle, self.scoped_repo.products)
        res = self._agent.advise(self.session.sme_id, user_question=user_question)

        # Guardrail đầu ra
        out_ok, out_violations = validate_output_guardrails(eval_result, res["answer"], self.session)
        if not out_ok:
            self.audit_logger.record(
                case_id=self.session.sme_id,
                event="guardrail_output_blocked",
                metadata={
                    "session_id": self.session.session_id,
                    "violations": out_violations,
                },
                registry=agent_mod.build_pii_registry(bundle),
            )
            raise GuardrailViolationError(
                f"Đầu ra LLM bị chặn bởi guardrail ({', '.join(out_violations)})."
            )

        res["session_id"] = self.session.session_id
        res["scoped_sme_id"] = self.session.sme_id
        res["guardrails"] = {
            "passed": True,
            "input_checks_passed": True,
            "output_checks_passed": True,
            "violations": [],
        }
        return res