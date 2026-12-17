"""V7.1 cohort workbook: explicitly scoped, teacher-entered, descriptive only.

No external storage or AI. Labels are teacher-declared provenance, not proof
of consent or evidence that the work was produced independently.
"""
import csv
import io
import re
from statistics import mean, median

from research_data_v59 import RUBRIC_KEYS, new_rubric_row, paired_rubric_summary

SCHEMA = "khkt_v71_cohort_v1"
COLUMNS = ("schema", "dataset_kind", "batch", "planned_n", "revision",
           "study_code", "phase", "form", *RUBRIC_KEYS)
KINDS = ("synthetic", "study")
MAX_N = 100


def validate_plan(kind, batch, n, revision):
    if kind not in KINDS or not isinstance(batch, str) or not re.fullmatch(r"[A-Z][A-Z0-9-]{2,19}", batch):
        raise ValueError("Loại dữ liệu hoặc mã đợt không hợp lệ (VD: DOT01).")
    if type(n) is not int or not 1 <= n <= MAX_N:
        raise ValueError("Số mã dự kiến phải từ 1 đến 100.")
    if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{7,40}", revision):
        raise ValueError("Cần mã bản triển khai cố định, không dùng unknown.")
    return kind, batch, n, revision


def planned_rows(kind, batch, n, revision):
    validate_plan(kind, batch, n, revision)
    return [
        dict(schema=SCHEMA, dataset_kind=kind, batch=batch, planned_n=str(n),
             revision=revision, study_code=f"HS{i:02d}", phase=phase,
             form=("A" if (i % 2 == 1) == (phase == "Trước") else "B"),
             **dict.fromkeys(RUBRIC_KEYS, ""))
        for i in range(1, n+1) for phase in ("Trước", "Sau")
    ]


def _csv(columns, rows):
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue().encode("utf-8-sig")


def cohort_template(kind, batch, n, revision):
    return _csv(COLUMNS, planned_rows(kind, batch, n, revision))


def inspect_cohort(data, kind, batch, n, revision):
    """Reject altered plan, old schemas, missing/duplicate rows and partial scores."""
    expected = {(r["study_code"], r["phase"]): r for r in planned_rows(kind, batch, n, revision)}
    if not isinstance(data, bytes) or len(data) > 1024 * 1024:
        raise ValueError("Tệp không hợp lệ hoặc vượt 1 MB.")
    try:
        reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
        if tuple(reader.fieldnames or ()) != COLUMNS:
            raise ValueError("Chỉ dùng mẫu V7.1 của đúng đợt; không nhập CSV V7.0.")
        seen, scored = set(), []
        for r in reader:
            key = (r.get("study_code"), r.get("phase"))
            if key not in expected or key in seen or set(r) != set(COLUMNS):
                raise ValueError("Có mã ngoài kế hoạch, dòng trùng hoặc sai cột.")
            seen.add(key)
            plan = expected[key]
            if any(r.get(k) != plan[k] for k in COLUMNS if k not in RUBRIC_KEYS):
                raise ValueError("Sai đợt, loại dữ liệu, mã phiên bản hoặc mẫu đề phân công.")
            scores = [r[k] for k in RUBRIC_KEYS]
            if all(v == "" for v in scores):
                continue
            if any(v not in ("0", "1", "2", "3") for v in scores):
                raise ValueError("Mỗi phiếu phải để trống cả 5 mục hoặc nhập đủ 5 điểm nguyên 0–3.")
            scored.append(new_rubric_row(key[0], key[1], r["form"], dict(zip(RUBRIC_KEYS, scores))))
        if seen != set(expected):
            raise ValueError("Thiếu dòng kế hoạch. Giữ các dòng chưa chấm ở trạng thái trống.")
    except (UnicodeError, csv.Error) as exc:
        raise ValueError("CSV phải đúng định dạng UTF-8.") from exc

    summary = paired_rubric_summary(scored)
    pre = {r["study_code"]: sum(int(r[k]) for k in RUBRIC_KEYS) for r in scored if r["phase"] == "Trước"}
    post = {r["study_code"]: sum(int(r[k]) for k in RUBRIC_KEYS) for r in scored if r["phase"] == "Sau"}
    paired = sorted(pre.keys() & post.keys())
    diffs = [post[c] - pre[c] for c in paired]
    return dict(kind=kind, batch=batch, planned_n=n, revision=revision,
                before_n=len(pre), after_n=len(post), paired_n=len(paired),
                before_only=len(pre.keys() - post.keys()), after_only=len(post.keys() - pre.keys()),
                neither=n-len(pre.keys() | post.keys()),
                paired_mean_before=mean(pre[c] for c in paired) if paired else None,
                paired_mean_after=mean(post[c] for c in paired) if paired else None,
                paired_mean_delta=mean(diffs) if diffs else None,
                median_delta=median(diffs) if diffs else None,
                improved=sum(d > 0 for d in diffs), unchanged=sum(d == 0 for d in diffs),
                declined=sum(d < 0 for d in diffs), rubric=summary["metrics"])


def summary_csv(report):
    """Cohort descriptive values only; keep dataset scope visible in every row."""
    meta = {k: report[k] for k in ("kind", "batch", "planned_n", "revision", "before_n",
            "after_n", "paired_n", "before_only", "after_only", "neither",
            "improved", "unchanged", "declined", "median_delta")}
    columns = (*meta, "criterion", "mean_before", "mean_after", "observed_delta")
    rows = [dict(meta, criterion="total_0_15",
                 mean_before=report["paired_mean_before"], mean_after=report["paired_mean_after"],
                 observed_delta=report["paired_mean_delta"])]
    for k in RUBRIC_KEYS:
        if k in report["rubric"]:
            row = report["rubric"][k]
            rows.append(dict(meta, criterion=k, mean_before=row["Trước"],
                             mean_after=row["Sau"], observed_delta=row["Chênh lệch"]))
    return _csv(columns, rows)
