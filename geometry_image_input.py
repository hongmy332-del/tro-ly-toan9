"""Normalize only empty-diagram reports from the verified image workflow.

Do not discard a description with a mathematical relation or ambiguous
content. The source vocabulary is deliberately restricted to image/text
provenance; matching an absence keyword alone is never sufficient.
"""
import re
import unicodedata

# Source phrases are compositional, not a list of complete Gemini sentences.
_SOURCE_WORD = (
    r"ảnh|hình ảnh|hình chụp|văn bản|đề bài|nội dung|vùng|phần|"
    r"khu vực|phạm vi|khung|trang|tệp|file|đoạn|bản|"
    r"nhìn thấy|quan sát được|hiển thị|có thể quan sát|có thể nhìn thấy|"
    r"được|đã|cung cấp|gửi|tải lên|chụp|cắt|ra|trích|xuất|"
    r"nhận dạng|nhận diện|chép|lại|từ|của|trong|trên|ở|này|đó|"
    r"gốc|hiện tại|đầu vào|kèm theo|đính kèm|liên quan"
)
_SOURCE = rf"(?:{_SOURCE_WORD})(?: (?:{_SOURCE_WORD}))*"
_ABSENCE = (
    r"(?:(?:không có|không thấy|không tìm thấy|không xuất hiện|"
    r"không phát hiện|không nhận thấy|không quan sát thấy|không nhìn thấy|"
    r"không chứa|không kèm theo) (?:bất kỳ |bất kì |một )?"
    r"hình (?:vẽ minh họa|minh họa|vẽ)(?: nào| đi kèm| kèm theo)?"
    r"|(?:hình vẽ minh họa|hình minh họa|hình vẽ) không (?:có|xuất hiện))"
)
_EMPTY_REPORT = re.compile(
    rf"(?:{_ABSENCE}(?: (?:trong|ở|trên|từ) {_SOURCE})?|"
    rf"{_SOURCE} (?:này )?{_ABSENCE})"
)
# A second common report format: only text, explicitly no diagram. It must
# contain no punctuation other than the clause separator and no math tokens.
_TEXT_ONLY = re.compile(
    rf"{_SOURCE} chỉ (?:có|chứa|hiển thị|bao gồm) "
    rf"(?:phần |nội dung )?(?:văn bản|chữ|đề bài|nội dung văn bản)"
    rf"(?: (?:của|trong) {_SOURCE})?[,;.]? {_ABSENCE}"
    rf"(?: (?:trong|ở|trên) {_SOURCE})?"
)


def normalize_diagram_description(description: str) -> str:
    """Return empty only for an explicit, wholly non-mathematical absence report."""
    if not isinstance(description, str):
        return description
    original = description.strip()
    note = unicodedata.normalize("NFC", original).casefold()
    note = re.sub(r"\s+", " ", note).strip(" .!?")
    if not note or _EMPTY_REPORT.fullmatch(note) or _TEXT_ONLY.fullmatch(note):
        return ""
    return original


_VERIFIED_SUFFIX = re.compile(
    r"\s+\[(?:Mô tả hình vẽ đã được học sinh đối chiếu|"
    r"Mô tả hình đã được đối chiếu):\s*([^\[\]]*)\]\s*$",
    re.I,
)


def strip_empty_image_description(problem):
    """Compatibility for stored sessions and both verified-image entry paths."""
    if not isinstance(problem, str):
        return problem
    match = _VERIFIED_SUFFIX.search(problem)
    if match and not normalize_diagram_description(match[1]) and problem[:match.start()].strip():
        return problem[:match.start()].rstrip()
    return problem
