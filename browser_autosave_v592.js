// Trusted Streamlit Component v2, same-origin browser storage.
// No remote API calls or external dependencies.
const KEY = "toan9.v592.autosave.chapterV";
let reported = null;
let lastSave = null;
let reportedError = false;
let reportedSizeError = false;
const MAX_SNAPSHOT_BYTES = 250000;
const bytes = (value) => new TextEncoder().encode(value).length;
export default function({ data, parentElement, setStateValue }) {
  const label = parentElement.querySelector("[data-autosave-status]");
  const reflect = (value) => { if (label) label.textContent = value; };
  const notify = (stored) => {
    if (reported !== stored) {
      reported = stored;
      setStateValue("recovery", stored);
    }
  };
  try {
    if (!window.localStorage) throw new Error("Browser storage unavailable");
    if (data?.clear_id && window.localStorage.getItem(KEY + ".clear") !== data.clear_id) {
      window.localStorage.removeItem(KEY);
      window.localStorage.setItem(KEY + ".clear", data.clear_id);
      lastSave = null;
      reflect("Đã xóa bản tự lưu trên thiết bị này.");
      notify(null);
      setStateValue("cleared_id", data.clear_id);
      return;
    }
    // Explicit replacement is atomic: do not clear an old recovery until
    // the new snapshot has been validated and written successfully.
    if (data?.replace_id && data?.enabled &&
        typeof data.snapshot === "string" && data.snapshot.length > 0 &&
        window.localStorage.getItem(KEY + ".replace") !== data.replace_id) {
      if (bytes(data.snapshot) > MAX_SNAPSHOT_BYTES) {
        throw new Error("Replacement snapshot exceeds 250 KB");
      }
      const replacement = JSON.parse(data.snapshot);
      if (replacement?.format !== "tro-ly-toan9-session" ||
          !replacement?.session?.id) {
        throw new Error("Invalid replacement session");
      }
      window.localStorage.setItem(KEY, data.snapshot);
      window.localStorage.setItem(KEY + ".replace", data.replace_id);
      lastSave = data.snapshot;
      reflect("Đã thay bản tự lưu bằng bài hiện tại.");
      notify(data.snapshot);
      setStateValue("replaced_id", data.replace_id);
      return;
    }
    if (data?.replace_id && window.localStorage.getItem(KEY + ".replace") === data.replace_id) {
      setStateValue("replaced_id", data.replace_id);
    }
    if (data?.enabled && typeof data.snapshot === "string" && data.snapshot.length > 0) {
      if (bytes(data.snapshot) > MAX_SNAPSHOT_BYTES) {
        reflect("Bản lưu vượt 250 KB. CHƯA tự lưu lượt mới; hãy tải JSON thủ công.");
        if (!reportedSizeError) {
          reportedSizeError = true;
          setStateValue("error", "Phiên học quá dài, vượt 250 KB.");
        }
      } else {
        const existing = window.localStorage.getItem(KEY);
        // Protect a prior lesson from another tab/session. Never replace its
        // backup merely because the user started a new task accidentally.
        let shouldSave = true;
        let conflictingLesson = false;
        try {
          const older = existing && JSON.parse(existing);
          const newer = JSON.parse(data.snapshot);
          if (older?.session?.id && newer?.session?.id &&
              older.session.id !== newer.session.id) {
            conflictingLesson = true;
            shouldSave = false;
          } else if (older?.session?.id === newer?.session?.id &&
                     Number(older.session.turns) > Number(newer.session.turns)) {
            shouldSave = false;
          }
        } catch (_) { /* invalid prior data will be overwritten */ }
        if (shouldSave && existing !== data.snapshot) {
          window.localStorage.setItem(KEY, data.snapshot);
          lastSave = data.snapshot;
        }
        reflect(conflictingLesson
          ? "Có bản lưu của bài học khác. Bài hiện tại CHƯA được tự lưu. Hãy chọn thay bản lưu hoặc tải JSON."
          : "Đã bật tự lưu cục bộ sau mỗi lượt trao đổi.");
      }
    } else {
      reflect(data?.enabled ? "Chưa có lượt học để tự lưu." : "Tự lưu chưa bật.");
    }
    const current = window.localStorage.getItem(KEY);
    notify(current);
  } catch (_) {
    reflect("Không lưu được trên trình duyệt này. Hãy tải tệp JSON thủ công.");
    if (!reportedError) {
      reportedError = true;
      setStateValue("error", "Browser storage blocked or full");
    }
  }
}
