/**
 * SHAKTIKAVACH Admin Dashboard Script
 * - Tab switching (All Complaints vs Escalated Complaints)
 * - Live search & filtering (Category, Status, Escalated)
 * - Complaint detail modal drawer
 * - Chart.js visual breakdowns
 */

(function () {
  "use strict";

  document.addEventListener("DOMContentLoaded", function () {
    // 1. Dashboard Tabs
    const tabBtns = document.querySelectorAll("[data-tab-target]");
    const tabPanels = document.querySelectorAll("[data-tab-panel]");

    tabBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        const target = btn.getAttribute("data-tab-target");
        tabBtns.forEach(function (b) {
          b.classList.toggle("active", b === btn);
        });
        tabPanels.forEach(function (panel) {
          panel.classList.toggle("hidden", panel.getAttribute("data-tab-panel") !== target);
        });
      });
    });

    // 2. Search & Filter Table Rows
    const searchInput = document.getElementById("complaint-search");
    const catFilter = document.getElementById("filter-category");
    const statusFilter = document.getElementById("filter-status");
    const escFilter = document.getElementById("filter-escalated");
    const rows = document.querySelectorAll(".complaint-row");
    const filterEmpty = document.getElementById("filter-empty-state");

    function applyFilters() {
      const q = (searchInput ? searchInput.value : "").trim().toLowerCase();
      const cat = catFilter ? catFilter.value : "all";
      const st = statusFilter ? statusFilter.value : "all";
      const esc = escFilter ? escFilter.value : "all";

      let visibleCount = 0;
      rows.forEach(function (row) {
        const haystack = (row.getAttribute("data-search") || "").toLowerCase();
        const rowCat = row.getAttribute("data-category") || "";
        const rowStatus = row.getAttribute("data-status") || "";
        const rowEsc = row.getAttribute("data-escalated") || "false";

        const matchSearch = !q || haystack.indexOf(q) !== -1;
        const matchCat = cat === "all" || rowCat === cat;
        const matchStatus = st === "all" || rowStatus === st;
        const matchEsc = esc === "all" || rowEsc === esc;

        const show = matchSearch && matchCat && matchStatus && matchEsc;
        row.classList.toggle("hidden", !show);
        if (show) visibleCount += 1;
      });

      if (filterEmpty) {
        filterEmpty.classList.toggle("hidden", rows.length === 0 || visibleCount > 0);
      }
    }

    [searchInput, catFilter, statusFilter, escFilter].forEach(function (el) {
      if (el) {
        el.addEventListener("input", applyFilters);
        el.addEventListener("change", applyFilters);
      }
    });

    // 3. Complaint Detail Modal
    const modal = document.getElementById("detail-modal");
    const modalClose = document.getElementById("modal-close-btn");

    function openDetailModal(btn) {
      if (!modal) return;
      document.getElementById("modal-report-id").textContent = "#" + (btn.dataset.reportId || "");
      document.getElementById("modal-reporter").textContent = btn.dataset.reporter || "";
      document.getElementById("modal-category").textContent = btn.dataset.category || "";
      document.getElementById("modal-incident-date").textContent = btn.dataset.incidentDate || "";
      document.getElementById("modal-submitted-date").textContent = btn.dataset.submittedDate || "";
      document.getElementById("modal-location").textContent = btn.dataset.location || "";
      document.getElementById("modal-status").textContent = btn.dataset.status || "";
      document.getElementById("modal-escalated").textContent = btn.dataset.escalated === "true" ? "Yes" : "No";
      document.getElementById("modal-description").textContent = btn.dataset.description || "";
      document.getElementById("modal-evidence").textContent = btn.dataset.evidence || "None";

      const dlLink = document.getElementById("modal-evidence-link");
      if (dlLink) {
        if (btn.dataset.evidenceUrl) {
          dlLink.href = btn.dataset.evidenceUrl;
          dlLink.classList.remove("hidden");
        } else {
          dlLink.classList.add("hidden");
        }
      }
      modal.classList.remove("hidden");
    }

    document.querySelectorAll("[data-open-detail]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        openDetailModal(btn);
      });
    });

    if (modalClose && modal) {
      modalClose.addEventListener("click", function () {
        modal.classList.add("hidden");
      });
      modal.addEventListener("click", function (e) {
        if (e.target === modal) {
          modal.classList.add("hidden");
        }
      });
    }

    // 4. Chart.js Analytics Rendering
    const chartDataEl = document.getElementById("admin-chart-data");
    if (chartDataEl && typeof window.Chart !== "undefined") {
      try {
        const stats = JSON.parse(chartDataEl.textContent || "{}");

        const catCanvas = document.getElementById("categoryChart");
        if (catCanvas && Array.isArray(stats.category_labels)) {
          new window.Chart(catCanvas, {
            type: "bar",
            data: {
              labels: stats.category_labels,
              datasets: [
                {
                  label: "Complaints",
                  data: stats.category_values,
                  backgroundColor: ["#27345a", "#0d9488", "#be123c", "#6366f1", "#64748b"],
                  borderRadius: 6,
                },
              ],
            },
            options: {
              responsive: true,
              maintainAspectRatio: false,
              plugins: { legend: { display: false } },
              scales: {
                y: {
                  beginAtZero: true,
                  ticks: { precision: 0 },
                },
              },
            },
          });
        }

        const statusCanvas = document.getElementById("statusChart");
        if (statusCanvas && Array.isArray(stats.status_labels)) {
          new window.Chart(statusCanvas, {
            type: "doughnut",
            data: {
              labels: stats.status_labels,
              datasets: [
                {
                  data: stats.status_values,
                  backgroundColor: ["#d97706", "#0284c7", "#16a34a", "#dc2626", "#7c3aed"],
                  borderWidth: 2,
                  borderColor: "#ffffff",
                },
              ],
            },
            options: {
              responsive: true,
              maintainAspectRatio: false,
              plugins: {
                legend: { position: "bottom" },
              },
            },
          });
        }
      } catch (_err) {
        // Fallback quietly if Chart.js JSON parse fails
      }
    }
  });
})();
