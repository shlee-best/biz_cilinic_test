"""Pro 리포트 PDF 생성 (WeasyPrint).

- HTML 템플릿 (Jinja2) → 한글 폰트 임베드 (Pretendard) → WeasyPrint 로 PDF 렌더
- 반환: 저장된 PDF 절대 경로
- WeasyPrint 미설치 환경에서는 ImportError 를 호출 측에서 받아 degrade
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from ..core.config import AREA_KEY_TO_KR, PROJECT_ROOT
from ..core.schema import DiagnosisResult, SurveyInput


_TEMPLATE_DIR = PROJECT_ROOT / "app" / "services" / "pdf_templates"
_OUTPUT_DIR = PROJECT_ROOT / "output" / "reports"


def _env() -> Environment:
    return Environment(
        loader=FileSystemLoader(str(_TEMPLATE_DIR)),
        autoescape=select_autoescape(["html", "xml"]),
    )


def render_html(survey: SurveyInput, result: DiagnosisResult) -> str:
    env = _env()
    tmpl = env.get_template("pro_report.html")
    return tmpl.render(
        survey=survey,
        result=result,
        area_kr=AREA_KEY_TO_KR,
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
    )


def export_pdf(survey: SurveyInput, result: DiagnosisResult, *, diagnosis_id: int) -> Path:
    """Pro 리포트 PDF 파일 생성 후 경로 반환. WeasyPrint 필요."""
    try:
        from weasyprint import HTML  # type: ignore
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(
            "WeasyPrint 미설치 또는 시스템 의존성 누락. "
            "Ubuntu: `apt install libpango-1.0-0 libharfbuzz0b`"
        ) from e

    _OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    html_str = render_html(survey, result)
    out_path = _OUTPUT_DIR / f"pro_report_{diagnosis_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    HTML(string=html_str, base_url=str(PROJECT_ROOT)).write_pdf(target=str(out_path))
    return out_path
