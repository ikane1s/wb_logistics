async function loadProducts() {
  const resp = await fetch("/api/reports/full-status-with-alerts");
  const products = await resp.json();
  const tbody = document.getElementById("productsTableBody");
  tbody.innerHTML = "";
  for (const p of products) {
    const row = tbody.insertRow();
    row.innerHTML = `
      <td>${p["Артикул WB"]}</td>
      <td>${p["Товар"]}</td>
      <td>${p["Категория"]}</td>
      <td>${p["Цена"] || 0} ₽</td>
      <td class="stock-cell" data-alert-message="${p.alert_message || ""}" data-recommendations='${JSON.stringify(p.recommendations || [])}'>${p["Доступно к продаже"]}</td>
      <td class="return-cell" data-alert-message="${p.alert_message || ""}" data-recommendations='${JSON.stringify(p.recommendations || [])}'>${p["Процент возвратов %"]}%</td>
      <td><a class="btn btn-sm btn-outline-primary" href="/products/sizes?nm_id=${p["Артикул WB"]}">Размеры</a></td>
    `;
    if (p.alert_level === "critical") row.classList.add("table-danger");
    else if (p.alert_level === "warning") row.classList.add("table-warning");
  }
}

loadProducts();
