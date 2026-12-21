"""V7.6.1 safe handoff: do not mistake browser backup for database acknowledgement."""
from research_sync_v76 import scope_valid
from research_data_v59 import events_csv
from session_resume_v591 import save_session, load_session, ResumeError


def handoff_mode(ss, cfg):
    """The only basis for reporting a central save is acknowledged exact turns."""
    turns = ss.get("turns", 0)
    state = ss.get("v76_sync")
    if state:
        if (not scope_valid(cfg, state.get("scope")) or state.get("invalid")
                or state.get("pending") or (turns and
                (state.get("status") != "saved" or state.get("acked_turn") != turns))):
            return "blocked"
        return "central" if turns else "empty"
    return "backup" if turns else "empty"


def fallback_backup(ss):
    """Prefer complete, consented metrics; never invent absent research events."""
    rows = ss.get("research_events", [])
    turns = ss.get("turns", 0)
    if (ss.get("research_enabled") and not ss.get("research_error")
            and isinstance(rows, list) and len(rows) == turns and turns > 0):
        try:
            if (sorted(int(r["turn"]) for r in rows) == list(range(1, turns + 1))
                    and all(r["study_code"] == ss["student_code"]
                            and r["session_key"] == ss["research_session_key"] for r in rows)
                    and str(max(rows, key=lambda r: int(r["turn"]))["completed"]) == str(int(bool(ss.get("lesson_completed"))))
                    and str(max(rows, key=lambda r: int(r["turn"]))["closed"]) == str(int(bool(ss.get("session_closed"))))):
                data = events_csv(rows)
                return data, f"chi_so_du_phong_{ss['student_code']}_{ss['id'][:8]}.csv", "text/csv"
        except (ValueError, TypeError, KeyError, OverflowError):
            pass
    # A portable session is only a private recovery copy, not a research CSV.
    data = save_session(ss)
    load_session(data)  # Verify the recovery file is actually readable before allowing departure.
    return data, f"phien_hoc_du_phong_{ss['student_code']}_{ss['id'][:8]}.json", "application/json"


def backup_confirmed(expected_token, download_requested, confirmed):
    return bool(isinstance(expected_token, str) and expected_token and download_requested == expected_token and confirmed is True)
