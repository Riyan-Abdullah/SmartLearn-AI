/**
 * SmartLearn AI — Frontend Interactions (Vanilla JavaScript)
 *
 * Lightweight, accessible, dependency-free progressive enhancements:
 * 1. Accessible mobile navigation drawer toggle
 * 2. Subtle sticky navbar scroll polish
 * 3. Reduced-motion-safe scroll-reveal animations
 * 4. Accessible password visibility toggles
 * 5. Responsive dashboard slide-over sidebar drawer
 * 6. Submit-lock spinner for AI / ML / OCR forms (prevents double-POSTs)
 * 7. Live accessible character counters for textareas
 * 8. Client-side image preview & drag-and-drop polish for uploads
 * 9. One-click copy-to-clipboard buttons for recognized text & AI outputs
 */

document.addEventListener("DOMContentLoaded", () => {
  initMobileMenu();
  initNavbarScrollState();
  initScrollReveal();
  initPasswordToggles();
  initDashboardSidebar();
  initSubmitLocks();
  initCharCounters();
  initImageUploadPreviews();
  initCopyButtons();
  initCard3DTilt();
});

function initMobileMenu() {
  const toggleButton = document.getElementById("mobile-menu-button");
  const mobileMenu = document.getElementById("mobile-menu");
  const backdrop = document.getElementById("mobile-menu-backdrop");
  const openIcon = document.getElementById("menu-icon-open");
  const closeIcon = document.getElementById("menu-icon-close");

  if (!toggleButton || !mobileMenu) return;

  const setMenuOpen = (isOpen) => {
    toggleButton.setAttribute("aria-expanded", String(isOpen));
    toggleButton.setAttribute(
      "aria-label",
      isOpen ? "Close navigation menu" : "Open navigation menu"
    );

    if (openIcon && closeIcon) {
      openIcon.classList.toggle("hidden", isOpen);
      closeIcon.classList.toggle("hidden", !isOpen);
    }

    mobileMenu.classList.toggle("is-open", isOpen);
    if (backdrop) {
      backdrop.classList.toggle("is-open", isOpen);
    }
    document.body.classList.toggle("overflow-hidden", isOpen);
  };

  toggleButton.addEventListener("click", () => {
    const currentlyExpanded = toggleButton.getAttribute("aria-expanded") === "true";
    setMenuOpen(!currentlyExpanded);
  });

  if (backdrop) {
    backdrop.addEventListener("click", () => setMenuOpen(false));
  }

  mobileMenu.querySelectorAll("a").forEach((link) => {
    link.addEventListener("click", () => setMenuOpen(false));
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && toggleButton.getAttribute("aria-expanded") === "true") {
      setMenuOpen(false);
      toggleButton.focus();
    }
  });
}

function initNavbarScrollState() {
  const navbarWrapper = document.getElementById("site-navbar");
  if (!navbarWrapper) return;
  const bar = navbarWrapper.firstElementChild || navbarWrapper;

  const updateNavbar = () => {
    if (window.scrollY > 12) {
      bar.classList.add("shadow-elevated", "border-violet-primary/35");
      bar.classList.remove("border-border-subtle/80");
    } else {
      bar.classList.remove("shadow-elevated", "border-violet-primary/35");
      bar.classList.add("border-border-subtle/80");
    }
  };

  updateNavbar();
  window.addEventListener("scroll", updateNavbar, { passive: true });
}

function initScrollReveal() {
  const elements = document.querySelectorAll(".reveal");
  if (!elements.length) return;

  const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (prefersReducedMotion || !("IntersectionObserver" in window)) {
    elements.forEach((el) => el.classList.add("is-visible"));
    return;
  }

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.1, rootMargin: "0px 0px -32px 0px" }
  );

  elements.forEach((el) => observer.observe(el));
}

function initPasswordToggles() {
  const buttons = document.querySelectorAll("[data-toggle-password]");
  if (!buttons.length) return;

  buttons.forEach((button) => {
    button.addEventListener("click", () => {
      const targetId = button.getAttribute("data-toggle-password");
      const input = targetId ? document.getElementById(targetId) : null;
      if (!input) return;

      const showing = input.type === "text";
      input.type = showing ? "password" : "text";
      button.setAttribute("aria-pressed", String(!showing));
      button.setAttribute("aria-label", showing ? "Show password" : "Hide password");

      const showIcon = button.querySelector("[data-eye-open]");
      const hideIcon = button.querySelector("[data-eye-closed]");
      if (showIcon && hideIcon) {
        showIcon.classList.toggle("hidden", !showing);
        hideIcon.classList.toggle("hidden", showing);
      }
    });
  });
}

function initDashboardSidebar() {
  const sidebar = document.getElementById("dashboard-sidebar");
  const backdrop = document.getElementById("sidebar-backdrop");
  const openBtn = document.getElementById("sidebar-open-btn");
  const closeBtn = document.getElementById("sidebar-close-btn");

  if (!sidebar || !backdrop || !openBtn) return;

  const openSidebar = () => {
    sidebar.classList.remove("-translate-x-full");
    backdrop.classList.remove("hidden");
    openBtn.setAttribute("aria-expanded", "true");
    document.body.classList.add("overflow-hidden", "lg:overflow-auto");
  };

  const closeSidebar = () => {
    sidebar.classList.add("-translate-x-full");
    backdrop.classList.add("hidden");
    openBtn.setAttribute("aria-expanded", "false");
    document.body.classList.remove("overflow-hidden", "lg:overflow-auto");
  };

  openBtn.addEventListener("click", openSidebar);
  if (closeBtn) closeBtn.addEventListener("click", closeSidebar);
  backdrop.addEventListener("click", closeSidebar);

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !backdrop.classList.contains("hidden")) {
      closeSidebar();
      openBtn.focus();
    }
  });
}

/**
 * Prevent double-submit on AI, Agentic Planner, and OCR upload forms.
 * Opt in via data-loading-label="Generating..." on the form or submit button.
 */
function initSubmitLocks() {
  const forms = document.querySelectorAll("form[data-submit-lock]");
  forms.forEach((form) => {
    form.addEventListener("submit", () => {
      if (typeof form.checkValidity === "function" && !form.checkValidity()) return;
      const btn = form.querySelector('button[type="submit"]');
      if (!btn || btn.disabled) return;
      const label = btn.getAttribute("data-loading-label") || form.getAttribute("data-loading-label") || "Processing...";
      btn.disabled = true;
      btn.setAttribute("aria-busy", "true");
      btn.innerHTML = `<span class="ui-spinner" aria-hidden="true"></span><span>${label}</span>`;
    });
  });
}

/**
 * Live character counters for textareas with data-char-counter="<counter-element-id>".
 */
function initCharCounters() {
  const fields = document.querySelectorAll("[data-char-counter]");
  fields.forEach((field) => {
    const counterId = field.getAttribute("data-char-counter");
    const counter = counterId ? document.getElementById(counterId) : null;
    if (!counter) return;

    const max = field.getAttribute("maxlength");
    const update = () => {
      const len = field.value.length;
      counter.textContent = max ? `${len.toLocaleString()} / ${Number(max).toLocaleString()} chars` : `${len.toLocaleString()} chars`;
    };
    update();
    field.addEventListener("input", update);
  });
}

/**
 * Client-side preview & drag-and-drop highlight for file upload inputs.
 * Attach data-preview-target="<img-id>" and optional data-dropzone="<zone-id>".
 */
function initImageUploadPreviews() {
  const inputs = document.querySelectorAll('input[type="file"][data-preview-target]');
  inputs.forEach((input) => {
    const previewImg = document.getElementById(input.getAttribute("data-preview-target"));
    const wrap = input.getAttribute("data-preview-wrap")
      ? document.getElementById(input.getAttribute("data-preview-wrap"))
      : null;
    const nameEl = input.getAttribute("data-filename-target")
      ? document.getElementById(input.getAttribute("data-filename-target"))
      : null;
    const zone = input.getAttribute("data-dropzone")
      ? document.getElementById(input.getAttribute("data-dropzone"))
      : null;

    const showFile = (file) => {
      if (!file) return;
      if (nameEl) {
        const mb = (file.size / (1024 * 1024)).toFixed(2);
        nameEl.textContent = `${file.name} (${mb} MB)`;
      }
      if (previewImg && file.type.startsWith("image/")) {
        const reader = new FileReader();
        reader.onload = (e) => {
          previewImg.src = e.target.result;
          if (wrap) wrap.classList.remove("hidden");
        };
        reader.readAsDataURL(file);
      }
    };

    input.addEventListener("change", () => showFile(input.files && input.files[0]));

    if (zone) {
      ["dragenter", "dragover"].forEach((evtName) => {
        zone.addEventListener(evtName, (e) => {
          e.preventDefault();
          zone.classList.add("border-brand-600", "bg-brand-50/60");
        });
      });
      ["dragleave", "drop"].forEach((evtName) => {
        zone.addEventListener(evtName, (e) => {
          e.preventDefault();
          zone.classList.remove("border-brand-600", "bg-brand-50/60");
        });
      });
      zone.addEventListener("drop", (e) => {
        if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length) {
          input.files = e.dataTransfer.files;
          showFile(e.dataTransfer.files[0]);
        }
      });
    }
  });
}

/**
 * Copy-to-clipboard button enhancement: data-copy-target="<element-id>".
 */
function initCopyButtons() {
  const buttons = document.querySelectorAll("[data-copy-target]");
  buttons.forEach((btn) => {
    btn.addEventListener("click", async () => {
      const targetId = btn.getAttribute("data-copy-target");
      const target = targetId ? document.getElementById(targetId) : null;
      if (!target) return;

      const text = (target.innerText || target.textContent || "").trim();
      if (!text || !navigator.clipboard) return;

      const labelEl = btn.querySelector("[data-copy-label]") || btn;
      const original = labelEl.textContent;
      try {
        await navigator.clipboard.writeText(text);
        labelEl.textContent = "Copied!";
        setTimeout(() => {
          labelEl.textContent = original;
        }, 1800);
      } catch {
        labelEl.textContent = "Select & Copy";
        setTimeout(() => {
          labelEl.textContent = original;
        }, 1800);
      }
    });
  });
}

/**
 * Subtle 3D perspective micro-tilt on interactive cards for desktop pointer hover.
 */
function initCard3DTilt() {
  if (
    window.matchMedia("(prefers-reduced-motion: reduce)").matches ||
    !window.matchMedia("(hover: hover) and (pointer: fine)").matches
  ) {
    return;
  }

  const cards = document.querySelectorAll(".ui-card-interactive");
  cards.forEach((card) => {
    card.style.transformStyle = "preserve-3d";
    card.style.willChange = "transform";

    card.addEventListener(
      "pointermove",
      (e) => {
        const rect = card.getBoundingClientRect();
        if (!rect.width || !rect.height) return;
        const px = (e.clientX - rect.left) / rect.width - 0.5;
        const py = (e.clientY - rect.top) / rect.height - 0.5;
        const rx = (-py * 4.5).toFixed(2);
        const ry = (px * 4.5).toFixed(2);
        card.style.transform = `perspective(900px) rotateX(${rx}deg) rotateY(${ry}deg) translateY(-2px)`;
      },
      { passive: true }
    );

    card.addEventListener("pointerleave", () => {
      card.style.transform = "";
    });
  });
}
