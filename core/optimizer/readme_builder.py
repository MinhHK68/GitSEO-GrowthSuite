"""
core/optimizer/readme_builder.py
---------------------------------
Module 1 — README Builder

Chức năng:
  - Nhận kết quả từ AIEnricher và ScanReport
  - Xuất file README.md đã tối ưu ra đĩa
  - Tạo báo cáo diff đơn giản (trước/sau)
  - Lưu lịch sử tối ưu hóa vào database
"""

import shutil
from datetime import datetime
from pathlib import Path

from core.optimizer.ai_enricher import EnrichmentResult
from core.optimizer.scanner import ScanReport
from utils.logger import get_logger
from utils.text_utils import analyze_markdown_structure

logger = get_logger(__name__)


class ReadmeBuilder:
    """
    Xây dựng và xuất README đã tối ưu hóa.

    Quy trình:
      1. Nhận EnrichmentResult từ AIEnricher
      2. Tạo backup file gốc
      3. Ghi README mới ra đĩa
      4. In báo cáo so sánh trước/sau
    """

    def __init__(self, output_dir: str | Path = "."):
        """
        Args:
            output_dir: Thư mục xuất file README đã tối ưu.
                        Mặc định là thư mục hiện tại.
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def save(
        self,
        enrichment: EnrichmentResult,
        original_report: ScanReport,
        output_filename: str = "README.md",
        create_backup: bool = True,
    ) -> Path:
        """
        Lưu README đã tối ưu ra file.

        Args:
            enrichment: Kết quả từ AIEnricher
            original_report: Báo cáo quét ban đầu (dùng để so sánh)
            output_filename: Tên file xuất
            create_backup: Tạo backup file gốc trước khi ghi đè

        Returns:
            Path tới file README đã được lưu
        """
        output_path = self.output_dir / output_filename

        # Tạo backup nếu file đã tồn tại
        if create_backup and output_path.exists():
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = self.output_dir / f"README.backup_{timestamp}.md"
            shutil.copy2(output_path, backup_path)
            logger.info(f"Backup đã tạo: {backup_path}")

        # Ghi README mới
        output_path.write_text(enrichment.optimized_readme, encoding="utf-8")
        logger.info(f"README đã được lưu: {output_path}")

        # In báo cáo so sánh
        self._print_comparison_report(enrichment, original_report)

        return output_path

    def _print_comparison_report(
        self,
        enrichment: EnrichmentResult,
        original_report: ScanReport,
    ) -> None:
        """In báo cáo so sánh trước và sau khi tối ưu hóa."""
        new_structure = analyze_markdown_structure(enrichment.optimized_readme)
        old = original_report.structure

        def delta(new_val: int, old_val: int) -> str:
            diff = new_val - old_val
            if diff > 0:
                return f"+{diff} ↑"
            elif diff < 0:
                return f"{diff} ↓"
            return "="

        lines = [
            f"\n{'='*60}",
            f"  KẾT QUẢ TỐI ƯU HÓA README",
            f"{'='*60}",
            f"  Provider    : {enrichment.provider_used.upper()}",
            f"  {'':20} {'TRƯỚC':>10} {'SAU':>10} {'THAY ĐỔI':>10}",
            f"  {'-'*52}",
            f"  {'Tổng từ':20} {old.total_words:>10,} {new_structure.total_words:>10,} {delta(new_structure.total_words, old.total_words):>10}",
            f"  {'Ký tự':20} {old.total_chars:>10,} {new_structure.total_chars:>10,} {delta(new_structure.total_chars, old.total_chars):>10}",
            f"  {'H1 headings':20} {old.h1_count:>10} {new_structure.h1_count:>10} {delta(new_structure.h1_count, old.h1_count):>10}",
            f"  {'H2 headings':20} {old.h2_count:>10} {new_structure.h2_count:>10} {delta(new_structure.h2_count, old.h2_count):>10}",
            f"  {'H3 headings':20} {old.h3_count:>10} {new_structure.h3_count:>10} {delta(new_structure.h3_count, old.h3_count):>10}",
        ]

        if enrichment.suggested_topics:
            lines.append(f"\n  TOPICS GỢI Ý ({len(enrichment.suggested_topics)}):")
            # Hiển thị 2 cột
            topics = enrichment.suggested_topics
            for i in range(0, len(topics), 2):
                left = topics[i]
                right = topics[i + 1] if i + 1 < len(topics) else ""
                lines.append(f"    {left:<30} {right}")

        lines.append(f"{'='*60}\n")
        print("\n".join(lines))

    def preview(self, enrichment: EnrichmentResult, lines: int = 50) -> str:
        """
        Xem trước nội dung README đã tối ưu (không ghi file).

        Args:
            enrichment: Kết quả từ AIEnricher
            lines: Số dòng đầu tiên để xem trước

        Returns:
            Nội dung preview dạng string
        """
        content_lines = enrichment.optimized_readme.split("\n")
        preview_lines = content_lines[:lines]
        if len(content_lines) > lines:
            preview_lines.append(f"\n... (còn {len(content_lines) - lines} dòng nữa)")
        return "\n".join(preview_lines)
