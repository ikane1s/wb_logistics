class AlertManager {
  static applyRowAlert(rowEl, alertLevel) {
    if (!rowEl) return;
    rowEl.classList.remove("table-danger", "table-warning");
    if (alertLevel === "critical") rowEl.classList.add("table-danger");
    else if (alertLevel === "warning") rowEl.classList.add("table-warning");
  }
}

