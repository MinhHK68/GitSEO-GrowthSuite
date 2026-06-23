"""
core/optimizer/ai_enricher.py
------------------------------
Module 1 — AI Enricher

Chức năng:
  - Tích hợp Google Gemini API và OpenAI API
  - Tự động tái cấu trúc README.md chuẩn Markdown SEO
  - Mở rộng mô tả tính năng giàu từ khóa
  - Trích xuất và gợi ý danh sách Topics cho GitHub repo
"""

from dataclasses import dataclass, field
from typing import Protocol

from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class EnrichmentResult:
    """
    Kết quả sau khi AI xử lý README.
    """
    # Nội dung README đã được tối ưu
    optimized_readme: str
    # Danh sách Topics gợi ý (tối đa 20)
    suggested_topics: list[str] = field(default_factory=list)
    # Tóm tắt những thay đổi AI đã thực hiện
    change_summary: str = ""
    # Provider đã sử dụng: "gemini" | "openai"
    provider_used: str = ""


class LLMProvider(Protocol):
    """Interface chuẩn cho các AI provider."""

    def generate(self, prompt: str) -> str:
        """Gửi prompt và nhận về text response."""
        ...


class GeminiProvider:
    """
    Wrapper cho Google Gemini API.
    Sử dụng thư viện `google-generativeai`.
    """

    def __init__(self, api_key: str, model: str = "gemini-1.5-flash"):
        """
        Args:
            api_key: Google Gemini API Key
            model: Tên model, mặc định "gemini-1.5-flash" (nhanh và rẻ)
        """
        try:
            import google.generativeai as genai
            genai.configure(api_key=api_key)
            self._model = genai.GenerativeModel(model)
            self._model_name = model
            logger.info(f"Gemini provider khởi tạo thành công: {model}")
        except ImportError:
            raise ImportError(
                "Thiếu thư viện google-generativeai. "
                "Chạy: pip install google-generativeai"
            )

    def generate(self, prompt: str) -> str:
        """
        Gửi prompt tới Gemini và trả về text response.

        Args:
            prompt: Nội dung prompt đầy đủ

        Returns:
            Text response từ Gemini
        """
        logger.debug(f"Gửi prompt tới Gemini ({len(prompt)} ký tự)...")
        response = self._model.generate_content(prompt)
        result = response.text
        logger.debug(f"Gemini trả về {len(result)} ký tự.")
        return result


class OpenAIProvider:
    """
    Wrapper cho OpenAI API.
    Sử dụng thư viện `openai`.
    """

    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        """
        Args:
            api_key: OpenAI API Key
            model: Tên model, mặc định "gpt-4o-mini" (tiết kiệm chi phí)
        """
        try:
            from openai import OpenAI
            self._client = OpenAI(api_key=api_key)
            self._model = model
            logger.info(f"OpenAI provider khởi tạo thành công: {model}")
        except ImportError:
            raise ImportError(
                "Thiếu thư viện openai. Chạy: pip install openai"
            )

    def generate(self, prompt: str) -> str:
        """
        Gửi prompt tới OpenAI và trả về text response.

        Args:
            prompt: Nội dung prompt đầy đủ

        Returns:
            Text response từ OpenAI
        """
        logger.debug(f"Gửi prompt tới OpenAI ({len(prompt)} ký tự)...")
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
        )
        result = response.choices[0].message.content or ""
        logger.debug(f"OpenAI trả về {len(result)} ký tự.")
        return result


class AIEnricher:
    """
    Orchestrator chính cho việc làm giàu nội dung README bằng AI.

    Hỗ trợ 2 provider: Gemini (mặc định) và OpenAI (fallback).
    Tự động fallback sang OpenAI nếu Gemini thất bại.
    """

    # Prompt template để tối ưu hóa README
    _OPTIMIZE_PROMPT_TEMPLATE = """\
Bạn là một chuyên gia SEO kỹ thuật và viết nội dung cho các dự án mã nguồn mở.
Nhiệm vụ của bạn là tối ưu hóa file README.md sau đây để cải thiện SEO và khả năng đọc hiểu.

Từ khóa mục tiêu: {keywords}

Yêu cầu bắt buộc:
1. GIỮ NGUYÊN toàn bộ thông tin kỹ thuật, code examples, và links hiện có.
2. Cấu trúc lại các heading theo thứ tự: # (H1) → ## (H2) → ### (H3).
3. Mở rộng phần mô tả tính năng với ngôn ngữ kỹ thuật rõ ràng, tự nhiên.
4. Lồng ghép các từ khóa mục tiêu một cách tự nhiên (mật độ 1–3%).
5. Đảm bảo có ít nhất: 1 thẻ H1, 3+ thẻ H2, code block, và installation guide.
6. Thêm badge Markdown ở đầu nếu chưa có (Python version, License, v.v.).
7. Kết thúc bằng phần ## Contributing và ## License nếu chưa có.

Chỉ trả về nội dung README đã tối ưu (Markdown thuần túy), KHÔNG giải thích thêm.

--- NỘI DUNG README GỐC ---
{readme_content}
--- KẾT THÚC ---
"""

    # Prompt template để trích xuất Topics
    _TOPICS_PROMPT_TEMPLATE = """\
Dựa vào nội dung README sau, hãy gợi ý đúng 20 GitHub Topics phù hợp nhất.

Quy tắc:
- Mỗi topic là 1 từ hoặc cụm từ viết thường, nối bằng dấu gạch nối (ví dụ: machine-learning)
- Chỉ dùng ký tự a-z, 0-9 và dấu gạch nối
- Không quá 35 ký tự mỗi topic
- Ưu tiên các topics phổ biến trên GitHub

Chỉ trả về danh sách 20 topics, mỗi topic trên 1 dòng, KHÔNG đánh số hay giải thích.

--- NỘI DUNG README ---
{readme_content}
--- KẾT THÚC ---
"""

    def __init__(
        self,
        primary_provider: LLMProvider,
        fallback_provider: LLMProvider | None = None,
        provider_name: str = "unknown",
    ):
        """
        Args:
            primary_provider: Provider AI chính (Gemini hoặc OpenAI)
            fallback_provider: Provider dự phòng nếu primary thất bại
            provider_name: Tên provider để log
        """
        self._primary = primary_provider
        self._fallback = fallback_provider
        self._provider_name = provider_name

    @classmethod
    def from_settings(cls) -> "AIEnricher":
        """
        Factory method: Tự động tạo AIEnricher từ cấu hình .env.
        Ưu tiên Gemini, fallback sang OpenAI nếu có cả 2 key.
        """
        from config.settings import get_settings, get_yaml_config
        settings = get_settings()
        yaml_cfg = get_yaml_config()

        gemini_model = yaml_cfg.get("optimizer", "gemini_model", default="gemini-1.5-flash")
        openai_model = yaml_cfg.get("optimizer", "openai_model", default="gpt-4o-mini")

        primary: LLMProvider | None = None
        fallback: LLMProvider | None = None
        provider_name = ""

        if settings.ai_provider == "gemini" and settings.gemini_api_key:
            primary = GeminiProvider(settings.gemini_api_key, gemini_model)
            provider_name = "gemini"
            if settings.openai_api_key:
                fallback = OpenAIProvider(settings.openai_api_key, openai_model)
        elif settings.ai_provider == "openai" and settings.openai_api_key:
            primary = OpenAIProvider(settings.openai_api_key, openai_model)
            provider_name = "openai"
            if settings.gemini_api_key:
                fallback = GeminiProvider(settings.gemini_api_key, gemini_model)
        else:
            raise ValueError(
                "Không tìm thấy API key hợp lệ. "
                "Vui lòng điền GEMINI_API_KEY hoặc OPENAI_API_KEY trong file .env"
            )

        return cls(
            primary_provider=primary,
            fallback_provider=fallback,
            provider_name=provider_name,
        )

    def enrich_readme(self, readme_content: str, keywords: list[str]) -> EnrichmentResult:
        """
        Tối ưu hóa README bằng AI và trích xuất Topics.

        Args:
            readme_content: Nội dung README gốc
            keywords: Danh sách từ khóa mục tiêu

        Returns:
            EnrichmentResult với README đã tối ưu và danh sách Topics
        """
        keywords_str = ", ".join(keywords)
        logger.info(f"Bắt đầu làm giàu README với từ khóa: {keywords_str}")

        # Bước 1: Tối ưu hóa README
        optimize_prompt = self._OPTIMIZE_PROMPT_TEMPLATE.format(
            keywords=keywords_str,
            readme_content=readme_content,
        )
        optimized = self._call_with_fallback(optimize_prompt)

        # Bước 2: Trích xuất Topics từ README đã tối ưu
        topics_prompt = self._TOPICS_PROMPT_TEMPLATE.format(
            readme_content=optimized[:3000]  # Giới hạn để tiết kiệm token
        )
        topics_raw = self._call_with_fallback(topics_prompt)
        topics = self._parse_topics(topics_raw)

        logger.info(f"Hoàn thành: README {len(optimized)} ký tự, {len(topics)} topics.")

        return EnrichmentResult(
            optimized_readme=optimized,
            suggested_topics=topics,
            change_summary=(
                f"Tối ưu hóa bằng {self._provider_name.upper()} | "
                f"Từ khóa: {keywords_str} | "
                f"{len(topics)} topics gợi ý"
            ),
            provider_used=self._provider_name,
        )

    def _call_with_fallback(self, prompt: str) -> str:
        """
        Gọi AI provider chính, tự động fallback nếu thất bại.

        Args:
            prompt: Nội dung prompt

        Returns:
            Text response từ AI

        Raises:
            RuntimeError: Nếu cả primary và fallback đều thất bại
        """
        try:
            return self._primary.generate(prompt)
        except Exception as primary_err:
            logger.warning(f"Primary provider lỗi: {primary_err}")
            if self._fallback is not None:
                logger.info("Chuyển sang fallback provider...")
                try:
                    return self._fallback.generate(prompt)
                except Exception as fallback_err:
                    raise RuntimeError(
                        f"Cả 2 AI provider đều thất bại.\n"
                        f"Primary: {primary_err}\nFallback: {fallback_err}"
                    ) from fallback_err
            raise RuntimeError(
                f"AI provider thất bại và không có fallback: {primary_err}"
            ) from primary_err

    @staticmethod
    def _parse_topics(raw_response: str) -> list[str]:
        """
        Phân tích response của AI để lấy danh sách topics sạch.

        Args:
            raw_response: Text response từ AI

        Returns:
            Danh sách topics đã chuẩn hóa
        """
        import re
        topics = []
        for line in raw_response.strip().split("\n"):
            # Xóa số thứ tự, dấu gạch, dấu chấm ở đầu dòng
            topic = re.sub(r"^[\d.\-*\s]+", "", line).strip().lower()
            # Chỉ giữ ký tự hợp lệ cho GitHub Topics
            topic = re.sub(r"[^a-z0-9\-]", "-", topic).strip("-")
            # Loại bỏ topics quá ngắn hoặc quá dài
            if 2 <= len(topic) <= 35:
                topics.append(topic)

        # Loại trùng và giới hạn 20 topics
        seen = set()
        unique_topics = []
        for t in topics:
            if t not in seen:
                seen.add(t)
                unique_topics.append(t)
            if len(unique_topics) >= 20:
                break

        return unique_topics
