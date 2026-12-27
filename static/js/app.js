(function () {
    var root = document.documentElement;

    function applyTheme(theme) {
        root.dataset.theme = theme;
        var toggle = document.querySelector(".theme-toggle");
        if (toggle) {
            var dark = theme === "dark";
            toggle.setAttribute("aria-label", dark ? "Switch to light mode" : "Switch to dark mode");
            toggle.setAttribute("aria-pressed", String(dark));
            toggle.title = dark ? "Switch to light mode" : "Switch to dark mode";
        }
    }

    var savedTheme = null;
    try {
        savedTheme = localStorage.getItem("foregrade-theme");
    } catch (e) {}
    applyTheme(savedTheme === "dark" ? "dark" : "light");

    var themeToggle = document.querySelector(".theme-toggle");
    if (themeToggle) {
        themeToggle.addEventListener("click", function () {
            var nextTheme = root.dataset.theme === "dark" ? "light" : "dark";
            applyTheme(nextTheme);
            try {
                localStorage.setItem("foregrade-theme", nextTheme);
            } catch (e) {}
        });
    }

    var navToggle = document.querySelector(".nav-toggle");
    var nav = document.querySelector(".primary-nav");
    if (navToggle && nav) {
        navToggle.addEventListener("click", function () {
            var expanded = this.getAttribute("aria-expanded") === "true";
            this.setAttribute("aria-expanded", String(!expanded));
            nav.classList.toggle("open", !expanded);
        });
    }
})();