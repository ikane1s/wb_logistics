class RecommendationsPanel {
  constructor() {
    this.panel = document.getElementById("recommendationsList");
    this.countSpan = document.getElementById("recommendationsCount");
    document.body.addEventListener("click", (e) => {
      const cell = e.target.closest(".stock-cell, .return-cell");
      if (cell && cell.dataset.recommendations) {
        const recs = JSON.parse(cell.dataset.recommendations);
        this.show(cell.dataset.alertMessage, recs);
      }
    });
  }

  show(problem, recs) {
    if (!recs || recs.length === 0) return;
    this.countSpan.innerText = recs.length;
    let html = `<div class="mb-2"><strong>⚠️ Проблема:</strong> ${problem}</div><ul class="mb-0">`;
    recs.forEach((r) => (html += `<li>${r}</li>`));
    html += `</ul>`;
    this.panel.innerHTML = html;
  }
}

const recPanel = new RecommendationsPanel();
