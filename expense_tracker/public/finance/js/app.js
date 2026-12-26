/* Finance - Application Controller */

"use strict";

class FinanceApplication {
    constructor() {
        this.root = document.documentElement;
        this.shell = document.getElementById("finance-app");
        this.sidebar = document.getElementById("app-sidebar");
        this.workspace = document.querySelector(".app-workspace");
        this.sidebarToggle = document.getElementById("sidebar-toggle");
        this.themeToggle = document.getElementById("theme-toggle");

        this.mobile = window.matchMedia("(max-width: 767px)");

        this.storagePrefix = "expense-tracker.finance.";

        this.collapsed = (
            this.readPreference("sidebar") === "collapsed"
        );

        this.mobileOpen = false;

        this.drawerClose = document.getElementById("drawer-close");

        this.createOverlay();
        this.initializeTheme();
        this.bindEvents();

        this.shell.classList.add("is-interactive");

        this.sidebarToggle.disabled = false;
        this.themeToggle.disabled = false;

        this.syncLayout();
    }

    readPreference(key) {
        try {
            return localStorage.getItem(
                this.storagePrefix + key
            );
        } catch {
            return null;
        }
    }

    savePreference(key, value) {
        try {
            localStorage.setItem(
                this.storagePrefix + key,
                value
            );
        } catch {
            // Preferences are optional.
        }
    }

    createOverlay() {
        this.overlay = document.createElement("div");

        this.overlay.className = "sidebar-overlay";
        this.overlay.hidden = true;

        this.overlay.setAttribute("aria-hidden", "true");

        this.shell.insertBefore(
            this.overlay,
            this.workspace
        );
    }

    initializeTheme() {
        const saved = this.readPreference("theme");

        const preferred = window.matchMedia(
            "(prefers-color-scheme: dark)"
        ).matches ? "dark" : "light";

        const theme = ["light", "dark"].includes(saved)
            ? saved
            : preferred;

        this.applyTheme(theme);
    }

    applyTheme(theme) {
        const dark = theme === "dark";

        this.root.dataset.theme = dark ? "dark" : "light";

        this.themeToggle.setAttribute(
            "aria-label",
            dark ? "Switch to light mode" : "Switch to dark mode"
        );

        this.themeToggle.setAttribute(
            "aria-pressed",
            String(dark)
        );

        this.themeToggle.title = dark
            ? "Switch to light mode"
            : "Switch to dark mode";

        const svg = this.themeToggle.querySelector("svg");

        svg.innerHTML = dark
            ? '<circle cx="12" cy="12" r="4"/>'
              + '<path d="M12 2v2M12 20v2M2 12h2M20 12h2'
              + 'M5 5l1.5 1.5M17.5 17.5 19 19'
              + 'M5 19l1.5-1.5M17.5 6.5 19 5"/>'
            : '<path d="M20.9 13.4A9 9 0 0 1'
              + '10.6 3.1 9 9 0 1 0 20.9 13.4Z"/>';

        svg.setAttribute("aria-hidden", "true");
    }

    toggleTheme() {
        const next = this.root.dataset.theme === "dark"
            ? "light"
            : "dark";

        this.applyTheme(next);
        this.savePreference("theme", next);
    }

    syncLayout() {
        const mobile = this.mobile.matches;
        const open = mobile && this.mobileOpen;

        this.shell.classList.toggle(
            "is-collapsed",
            !mobile && this.collapsed
        );

        this.shell.classList.toggle(
            "is-mobile-open",
            open
        );

        document.body.classList.toggle(
            "is-drawer-open",
            open
        );

        this.overlay.hidden = !open;

        if (open) {
            this.sidebar.setAttribute("role", "dialog");
            this.sidebar.setAttribute("aria-modal", "true");
        } else {
            this.sidebar.removeAttribute("role");
            this.sidebar.removeAttribute("aria-modal");
        }


        this.sidebar.inert = mobile && !open;
        this.workspace.inert = open;

        const expanded = mobile
            ? open
            : !this.collapsed;

        this.sidebarToggle.setAttribute(
            "aria-expanded",
            String(expanded)
        );

        this.sidebarToggle.setAttribute(
            "aria-label",
            expanded ? "Close sidebar" : "Open sidebar"
        );

        this.sidebarToggle.title = expanded
            ? "Close sidebar"
            : "Open sidebar";
    }

    toggleSidebar() {
        if (this.mobile.matches) {
            this.mobileOpen
                ? this.closeDrawer()
                : this.openDrawer();

            return;
        }

        this.collapsed = !this.collapsed;

        this.savePreference(
            "sidebar",
            this.collapsed ? "collapsed" : "expanded"
        );

        this.syncLayout();
    }

    openDrawer() {
        this.mobileOpen = true;
        this.syncLayout();

        const first = this.sidebar.querySelector(
            "a[href], button:not([disabled])"
        );

        first?.focus();
    }

    closeDrawer() {
        this.mobileOpen = false;
        this.syncLayout();

        this.sidebarToggle.focus();
    }

    handleKeyboard(event) {
        if (!this.mobile.matches || !this.mobileOpen) {
            return;
        }

        if (event.key === "Escape") {
            event.preventDefault();
            this.closeDrawer();
            return;
        }

        if (event.key !== "Tab") {
            return;
        }

        const elements = Array.from(
            this.sidebar.querySelectorAll(
                "a[href], button:not([disabled]), "
                + '[tabindex="0"]'
            )
        ).filter(element => element.getClientRects().length);

        if (!elements.length) {
            event.preventDefault();
            return;
        }

        const first = elements[0];
        const last = elements[elements.length - 1];

        if (event.shiftKey && document.activeElement === first) {
            event.preventDefault();
            last.focus();
        } else if (
            !event.shiftKey && document.activeElement === last
        ) {
            event.preventDefault();
            first.focus();
        }
    }

    bindEvents() {
        this.sidebarToggle.addEventListener(
            "click",
            () => this.toggleSidebar()
        );

        this.themeToggle.addEventListener(
            "click",
            () => this.toggleTheme()
        );

        this.drawerClose.addEventListener(
            "click",
            () => this.closeDrawer()
        );

        this.overlay.addEventListener(
            "click",
            () => this.closeDrawer()
        );

        this.mobile.addEventListener("change", () => {
            const wasOpen = this.mobileOpen;

            this.mobileOpen = false;
            this.syncLayout();

            if (
                wasOpen ||
                (
                    this.mobile.matches &&
                    this.sidebar.contains(document.activeElement)
                )
            ) {
                this.sidebarToggle.focus();
            }
        });

        document.addEventListener(
            "keydown",
            event => this.handleKeyboard(event)
        );

        this.sidebar.querySelectorAll(".nav-item")
            .forEach(item => {
                const label = item.querySelector(".nav-text");

                if (label) {
                    item.title = label.textContent.trim();
                }
            });
    }
}

document.addEventListener("DOMContentLoaded", () => {
    new FinanceApplication();
});
