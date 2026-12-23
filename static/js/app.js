/**
 * SHAKTIKAVACH Client-Side Safety & UX Helpers
 * - Quick Exit button & double-Esc shortcut
 * - Mobile menu toggle
 * - Password visibility toggles
 * - Complaint submission anonymity toggle, character counter & file dropzone
 * - Receipt copy & download helpers
 */

(function () {
  "use strict";

  const QUICK_EXIT_URL = "https://www.google.com";

  function triggerQuickExit() {
    try {
      window.history.replaceState(null, "", QUICK_EXIT_URL);
    } catch (_err) {
      // Cross-origin replaceState may throw in strict browsers; location.replace still replaces history.
    }
    window.location.replace(QUICK_EXIT_URL);
  }

  document.addEventListener("DOMContentLoaded", function () {
    // 1. Quick Exit Button & Double-Esc Shortcut
    const quickExitBtn = document.getElementById("quick-exit-btn");
    if (quickExitBtn) {
      quickExitBtn.addEventListener("click", triggerQuickExit);
    }

    let lastEscTime = 0;
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape") {
        const now = Date.now();
        if (now - lastEscTime <= 1000) {
          event.preventDefault();
          triggerQuickExit();
          return;
        }
        lastEscTime = now;
      }
    });

    // 2. Responsive Mobile Nav Toggle
    const navToggle = document.getElementById("nav-toggle");
    const navLinks = document.getElementById("nav-links");
    if (navToggle && navLinks) {
      navToggle.addEventListener("click", function () {
        const isOpen = navLinks.classList.toggle("open");
        navToggle.setAttribute("aria-expanded", String(isOpen));
      });
    }

    // 3. Password Visibility Toggle
    document.querySelectorAll("[data-toggle-password]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        const targetId = btn.getAttribute("data-toggle-password");
        const input = document.getElementById(targetId);
        if (!input) return;
        const showing = input.type === "text";
        input.type = showing ? "password" : "text";
        btn.textContent = showing ? "Show" : "Hide";
        btn.setAttribute("aria-label", showing ? "Show password" : "Hide password");
      });
    });

    // 4. Complaint Submission Anonymity Toggle
    const anonRadios = document.querySelectorAll('input[name="anonymous"]');
    const guestNameWrapper = document.getElementById("guest-name-wrapper");
    const guestNameInput = document.getElementById("reporter_name");
    const loggedInPreview = document.getElementById("logged-in-name-preview");

    function updateAnonymityUI() {
      const selected = document.querySelector('input[name="anonymous"]:checked');
      if (!selected) return;
      const isAnon = selected.value === "yes";

      document.querySelectorAll(".choice-card").forEach(function (card) {
        const radio = card.querySelector('input[name="anonymous"]');
        card.classList.toggle("selected", Boolean(radio && radio.checked));
      });

      if (guestNameWrapper && guestNameInput) {
        guestNameWrapper.classList.toggle("hidden", isAnon);
        guestNameInput.required = !isAnon;
      }
      if (loggedInPreview) {
        loggedInPreview.classList.toggle("hidden", isAnon);
      }
    }

    if (anonRadios.length > 0) {
      anonRadios.forEach(function (radio) {
        radio.addEventListener("change", updateAnonymityUI);
      });
      updateAnonymityUI();
    }

    // 5. Description Live Character Counter
    const descInput = document.getElementById("description");
    const descCounter = document.getElementById("description-counter");
    if (descInput && descCounter) {
      const updateCounter = function () {
        const len = descInput.value.length;
        descCounter.textContent = len + (len === 1 ? " character" : " characters");
      };
      descInput.addEventListener("input", updateCounter);
      updateCounter();
    }

    // 6. Evidence File Drag & Drop + Preview
    const uploadBox = document.getElementById("upload-box");
    const fileInput = document.getElementById("evidence_file");
    const fileNameLabel = document.getElementById("selected-file-name");
    if (uploadBox && fileInput && fileNameLabel) {
      const showFileName = function () {
        if (fileInput.files && fileInput.files.length > 0) {
          const f = fileInput.files[0];
          const sizeMB = (f.size / (1024 * 1024)).toFixed(2);
          fileNameLabel.textContent = "Selected: " + f.name + " (" + sizeMB + " MB)";
        } else {
          fileNameLabel.textContent = "Accepted: PNG, JPG, JPEG, PDF, DOC, DOCX, TXT (Max 10 MB)";
        }
      };

      fileInput.addEventListener("change", showFileName);
      uploadBox.addEventListener("dragover", function (e) {
        e.preventDefault();
        uploadBox.classList.add("dragover");
      });
      uploadBox.addEventListener("dragleave", function () {
        uploadBox.classList.remove("dragover");
      });
      uploadBox.addEventListener("drop", function (e) {
        e.preventDefault();
        uploadBox.classList.remove("dragover");
        if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length > 0) {
          fileInput.files = e.dataTransfer.files;
          showFileName();
        }
      });
    }

    // 7. Receipt One-Click Copy & Text Download
    const copyBtn = document.getElementById("copy-report-id-btn");
    const copyStatus = document.getElementById("copy-status");
    if (copyBtn) {
      copyBtn.addEventListener("click", function () {
        const reportId = copyBtn.getAttribute("data-report-id") || "";
        if (!reportId) return;
        const markCopied = function () {
          if (copyStatus) {
            copyStatus.textContent = "Copied to clipboard!";
            copyStatus.classList.remove("hidden");
            setTimeout(function () {
              copyStatus.classList.add("hidden");
            }, 2500);
          }
        };

        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(reportId).then(markCopied).catch(function () {
            fallbackCopy(reportId);
            markCopied();
          });
        } else {
          fallbackCopy(reportId);
          markCopied();
        }
      });
    }

    function fallbackCopy(text) {
      const temp = document.createElement("textarea");
      temp.value = text;
      temp.style.position = "fixed";
      temp.style.opacity = "0";
      document.body.appendChild(temp);
      temp.select();
      try {
        document.execCommand("copy");
      } catch (_e) {
        // Ignore fallback copy failure
      }
      document.body.removeChild(temp);
    }

    const downloadReceiptBtn = document.getElementById("download-receipt-btn");
    if (downloadReceiptBtn) {
      downloadReceiptBtn.addEventListener("click", function () {
        const reportId = downloadReceiptBtn.getAttribute("data-report-id") || "";
        const reporter = downloadReceiptBtn.getAttribute("data-reporter") || "";
        const category = downloadReceiptBtn.getAttribute("data-category") || "";
        const status = downloadReceiptBtn.getAttribute("data-status") || "";
        const submitted = downloadReceiptBtn.getAttribute("data-submitted") || "";
        const text = [
          "SHAKTIKAVACH - COMPLAINT SUBMISSION RECEIPT",
          "==========================================",
          "Report ID      : " + reportId,
          "Reporter       : " + reporter,
          "Category       : " + category,
          "Status         : " + status,
          "Submitted Date : " + submitted,
          "",
          "IMPORTANT: Save your Report ID! You will need it to track or escalate your complaint.",
        ].join("\n");

        const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = "SHAKTIKAVACH_Receipt_" + reportId + ".txt";
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        URL.revokeObjectURL(url);
      });
    }
  });
})();
