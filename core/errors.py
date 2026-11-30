from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Severity = Literal["info", "warning", "error", "repairable", "critical"]


@dataclass(frozen=True)
class ErrorInfo:
    code: str
    stage: str
    severity: Severity
    user_message_ar: str
    technical_message: str
    suggested_action: str | None = None
    retryable: bool = False
    safe_to_resume: bool = False


class JamrigError(Exception):
    """Base exception carrying stable, UI-safe error metadata."""

    default_code = "JAMRIG_ERROR"
    default_stage = "application"
    default_severity: Severity = "error"
    default_user_message_ar = "حدث خطأ غير متوقع. راجع السجل أو أعد المحاولة."

    def __init__(
        self,
        technical_message: str,
        *,
        code: str | None = None,
        stage: str | None = None,
        severity: Severity | None = None,
        user_message_ar: str | None = None,
        suggested_action: str | None = None,
        retryable: bool = False,
        safe_to_resume: bool = False,
    ) -> None:
        super().__init__(technical_message)
        self.info = ErrorInfo(
            code=code or self.default_code,
            stage=stage or self.default_stage,
            severity=severity or self.default_severity,
            user_message_ar=user_message_ar or self.default_user_message_ar,
            technical_message=technical_message,
            suggested_action=suggested_action,
            retryable=retryable,
            safe_to_resume=safe_to_resume,
        )


class UserInputError(JamrigError):
    default_code = "INVALID_USER_INPUT"
    default_stage = "input"
    default_severity = "warning"
    default_user_message_ar = "تحقق من البيانات المدخلة ثم حاول مجددًا."


class CapabilityError(JamrigError):
    default_code = "CAPABILITY_UNAVAILABLE"
    default_stage = "capability"
    default_severity = "warning"
    default_user_message_ar = "هذه الميزة غير متاحة في البيئة الحالية."


class DownloadError(JamrigError):
    default_code = "DOWNLOAD_FAILED"
    default_stage = "download"
    default_severity = "repairable"
    default_user_message_ar = "تعذر تنزيل المكوّن. يمكن إعادة المحاولة مع الاحتفاظ بالتنزيل الجزئي."


class ModelError(JamrigError):
    default_code = "MODEL_FAILED"
    default_stage = "model"
    default_severity = "repairable"
    default_user_message_ar = "تعذر تشغيل النموذج المحلي. افحص النموذج أو أصلحه ثم أعد المحاولة."


class RenderError(JamrigError):
    default_code = "RENDER_FAILED"
    default_stage = "render"
    default_user_message_ar = "تعذر إنشاء ملف الإخراج؛ بقي الملف الأصلي دون تعديل."


class ValidationError(JamrigError):
    default_code = "VALIDATION_FAILED"
    default_stage = "validation"
    default_severity = "warning"
    default_user_message_ar = "لم تجتز البيانات أو الخطة التحقق المطلوب."


class RepairableError(JamrigError):
    default_code = "REPAIRABLE_FAILURE"
    default_severity = "repairable"
    default_user_message_ar = "تعطل مكوّن يمكن إصلاحه دون حذف بيانات المشروع."


def error_info(error: BaseException, *, stage: str = "application") -> ErrorInfo:
    """Return stable metadata even when wrapping a legacy exception."""
    if isinstance(error, JamrigError):
        return error.info
    return ErrorInfo(
        code="UNCLASSIFIED_ERROR",
        stage=stage,
        severity="error",
        user_message_ar="حدث خطأ غير متوقع. راجع التفاصيل التقنية قبل إعادة المحاولة.",
        technical_message=f"{type(error).__name__}: {error}",
    )
