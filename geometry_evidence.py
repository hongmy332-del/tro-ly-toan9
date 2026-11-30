"""Structured, non-identifying evidence from the B17 interactive geometry model.

Only an explicit checked prediction becomes evidence. The correct relation is
calculated independently; a correct prediction does NOT certify understanding.
"""
from __future__ import annotations

from math_tools import classify_two_circles


_CHOICES = ("0", "1", "2", "Vô số")


def check_circle_prediction(R: int, r: int, d: int, prediction: str) -> dict:
    """Return an independently verified result for a student-selected answer."""
    if prediction not in _CHOICES:
        raise ValueError("Dự đoán phải là 0, 1, 2 hoặc Vô số.")
    if any(type(x) is not int for x in (R, r, d)):
        raise ValueError("Các giá trị mô phỏng phải là số nguyên.")
    if not (1 <= R <= 7 and 1 <= r <= 7 and 0 <= d <= 14):
        raise ValueError("Thông số mô phỏng nằm ngoài phạm vi cho phép.")
    relation, count_label = classify_two_circles(R, r, d)
    expected = "Vô số" if count_label.startswith("Vô số") else count_label.split()[0]
    correct = prediction == expected
    if correct:
        feedback = f"Em đã dự đoán đúng: {relation.lower()}, {count_label.lower()}."
    else:
        feedback = (
            f"Dự đoán {prediction} điểm chung chưa khớp với mô hình. "
            f"Với R = {R}, r = {r}, d = {d}, kết quả kiểm chứng là "
            f"{relation.lower()}: {count_label.lower()}."
        )
    return {
        "model": "circle_circle",
        "lesson_id": "b17",
        "R": R, "r": r, "d": d,
        "predicted": prediction,
        "expected": expected,
        "correct": correct,
        "relation": relation,
        "count_label": count_label,
        "feedback": feedback,
    }


def geometry_insight(observations: object) -> dict:
    """Read only checked records and re-evaluate them; never trust client flags."""
    if not isinstance(observations, list):
        return {}
    valid = []
    for raw in observations[-30:]:
        if not isinstance(raw, dict) or raw.get("model") != "circle_circle":
            continue
        try:
            item = check_circle_prediction(
                raw.get("R"), raw.get("r"), raw.get("d"), raw.get("predicted")
            )
        except (TypeError, ValueError):
            continue
        # Recompute correctness, ignoring any untrusted flag.
        valid.append({
            "R": item["R"], "r": item["r"], "d": item["d"],
            "predicted": item["predicted"],
            "expected": item["expected"],
            "correct": item["correct"],
            "relation": item["relation"],
        })
    if not valid:
        return {}
    wrong_streak = 0
    for item in reversed(valid):
        if item["correct"]:
            break
        wrong_streak += 1
    latest = valid[-1]
    return {
        "checked_predictions": len(valid),
        "incorrect_predictions": sum(not e["correct"] for e in valid),
        "wrong_streak": wrong_streak,
        "last": latest,
        "support_floor": 3 if wrong_streak >= 2 else 2 if wrong_streak else 1,
        "interpretation": (
            "Dự đoán sai; cần đối chiếu hình với hai mốc tổng và hiệu bán kính"
            if not latest["correct"]
            else "Dự đoán đã khớp; cần học sinh tự lý giải, chưa xác nhận đã hiểu"
        ),
    }


def geometry_next_prompt(insight: dict) -> str:
    """Single Socratic prompt; no automatic grading of the written solution."""
    if not insight:
        return ""
    last = insight["last"]
    if last["correct"]:
        return (
            "Em đã dự đoán đúng số điểm chung trên mô hình. "
            "Em thử giải thích vì sao bằng cách so sánh d với |R-r| và R+r?"
        )
    if insight["wrong_streak"] >= 2:
        return (
            "Mình đổi cách quan sát nhé: giữ hai bán kính, kéo d từ mốc "
            "|R-r| đến R+r và xem số giao điểm thay đổi. "
            "Em thấy khác biệt gì khi d ở giữa hai mốc?"
        )
    return (
        "Dự đoán trong mô hình chưa khớp. Em hãy quan sát lại hai đường tròn, "
        "sau đó so sánh khoảng cách d với |R-r| và R+r. "
        "d đang ở giữa hay trùng một trong hai mốc?"
    )
