(function () {
    "use strict";

    var root = document.documentElement;
    var themeToggle = document.querySelector(".theme-toggle");
    function syncTheme() {
        themeToggle.setAttribute("aria-pressed", String(root.dataset.theme === "dark"));
    }
    syncTheme();
    themeToggle.addEventListener("click", function () {
        root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
        try { localStorage.setItem("foregrade-theme", root.dataset.theme); } catch (e) {}
        syncTheme();
    });

    var navToggle = document.querySelector(".nav-toggle");
    var nav = document.getElementById("primary-nav");
    function setMenu(open) {
        navToggle.setAttribute("aria-expanded", String(open));
        nav.classList.toggle("open", open);
    }
    navToggle.addEventListener("click", function () {
        setMenu(navToggle.getAttribute("aria-expanded") !== "true");
    });
    nav.addEventListener("click", function (event) {
        if (event.target.closest("a")) setMenu(false);
    });
    document.addEventListener("keydown", function (event) {
        if (event.key === "Escape" && nav.classList.contains("open")) {
            setMenu(false);
            navToggle.focus();
        }
    });

    var form = document.getElementById("prediction-form");
    if (!form) return;

    function $(id) { return document.getElementById(id); }
    var steps = Array.from(form.querySelectorAll(".step"));
    var progress = Array.from(document.querySelectorAll("[data-progress]"));
    var fields = Array.from(form.querySelectorAll("[data-field]"));
    var current = 0;
    var requestId = 0;
    var numericChoices = ["age", "Medu", "Fedu", "traveltime", "studytime", "failures",
        "famrel", "freetime", "goout", "Dalc", "Walc", "health", "absences"];
    var sample = {
        school: "GP", sex: "F", age: "17", address: "U", famsize: "GT3", Pstatus: "T",
        Medu: "4", Fedu: "4", Mjob: "other", Fjob: "teacher", reason: "course",
        guardian: "mother", traveltime: "1", studytime: "2", failures: "0", schoolsup: "no",
        famsup: "yes", paid: "no", activities: "yes", nursery: "yes", higher: "yes",
        internet: "yes", romantic: "no", famrel: "4", freetime: "3", goout: "3",
        Dalc: "1", Walc: "1", health: "3", absences: "4"
    };

    function value(name) {
        var control = form.elements.namedItem(name);
        return control ? control.value : "";
    }
    function problem(field) {
        var name = field.dataset.field;
        var input = field.querySelector("input");
        if (input.type === "number") {
            if (!input.checkValidity()) return "Enter a whole number from " + input.min + " to " + input.max + ".";
        } else if (!value(name)) {
            return "Choose one answer.";
        }
        return "";
    }
    function mark(field, message) {
        var error = field.querySelector(".error");
        error.textContent = message;
        error.hidden = !message;
        field.classList.toggle("invalid", Boolean(message));
    }
    function count() {
        var done = fields.filter(function (field) { return !problem(field); }).length;
        $("meter").value = done;
        $("answered").textContent = done + " of " + fields.length + " answered";
    }
    function validate(index) {
        var first = null;
        steps[index].querySelectorAll("[data-field]").forEach(function (field) {
            var message = problem(field);
            mark(field, message);
            if (message && !first) first = field;
        });
        if (first) first.querySelector("input").focus();
        return !first;
    }
    function buildReview() {
        var list = $("review-list");
        list.replaceChildren();
        fields.forEach(function (field) {
            var name = field.dataset.field;
            var chosen = field.querySelector("input:checked + span");
            var row = document.createElement("div");
            var term = document.createElement("dt");
            var detail = document.createElement("dd");
            term.textContent = field.querySelector(".question").textContent;
            detail.textContent = chosen ? chosen.textContent : value(name) || "Not answered";
            row.append(term, detail);
            list.appendChild(row);
        });
    }
    function show(index, moveFocus) {
        current = index;
        var last = current === steps.length - 1;
        steps.forEach(function (step, i) { step.hidden = i !== current; });
        progress.forEach(function (item, i) {
            item.classList.toggle("active", i === current);
            item.classList.toggle("complete", i < current);
            if (i === current) item.setAttribute("aria-current", "step");
            else item.removeAttribute("aria-current");
        });
        $("back").hidden = current === 0;
        $("next").hidden = last;
        $("send").hidden = !last;
        $("review").hidden = !last;
        $("form-error").hidden = true;
        if (last) buildReview();
        if (moveFocus) {
            $("workspace").scrollIntoView();
            steps[current].querySelector("h3").focus({ preventScroll: true });
        }
    }
    function clearResult() {
        requestId += 1;
        $("result").hidden = true;
    }
    function changed(event) {
        var field = event.target.closest("[data-field]");
        if (field && field.classList.contains("invalid")) mark(field, problem(field));
        clearResult();
        count();
        if (current === steps.length - 1) buildReview();
    }
    form.addEventListener("input", changed);
    form.addEventListener("change", changed);
    form.addEventListener("keydown", function (event) {
        if (event.key === "Enter" && event.target.tagName === "INPUT" && current < steps.length - 1) {
            event.preventDefault();
            $("next").click();
        }
    });

    $("next").addEventListener("click", function () {
        if (validate(current)) show(current + 1, true);
    });
    $("back").addEventListener("click", function () { show(current - 1, true); });
    $("clear-button").addEventListener("click", function () {
        form.reset();
        fields.forEach(function (field) { mark(field, ""); });
        clearResult();
        count();
        show(0, true);
    });
    $("sample").addEventListener("click", function () {
        Object.keys(sample).forEach(function (name) {
            form.elements.namedItem(name).value = sample[name];
        });
        fields.forEach(function (field) { mark(field, ""); });
        clearResult();
        count();
        show(steps.length - 1, true);
    });
    $("revise").addEventListener("click", function () {
        $("result").hidden = true;
        show(0, true);
    });
    $("print").addEventListener("click", function () { window.print(); });

    function showResult(grade) {
        var x = grade * 20 + 10;
        $("result-value").textContent = grade.toFixed(1);
        $("result-summary").textContent = "Give or take about 3 marks (roughly " + Math.max(0, grade - 3).toFixed(0) +
            " to " + Math.min(20, grade + 3).toFixed(0) + "), and some students land further off. The dataset average is 10.4 and a pass is 10.";
        $("result-line").setAttribute("x1", x);
        $("result-line").setAttribute("x2", x);
        var left = Math.max(0, x - 60);
        $("result-band").setAttribute("x", left);
        $("result-band").setAttribute("width", Math.min(420, x + 60) - left);
        $("result").hidden = false;
        $("result-heading").focus({ preventScroll: true });
        $("result").scrollIntoView();
    }

    form.addEventListener("submit", async function (event) {
        event.preventDefault();
        for (var i = 0; i < steps.length; i += 1) {
            if (steps[i].querySelector("[data-field]") &&
                Array.from(steps[i].querySelectorAll("[data-field]")).some(problem)) {
                show(i, true);
                validate(i);
                return;
            }
        }
        var payload = {};
        fields.forEach(function (field) {
            var name = field.dataset.field;
            payload[name] = numericChoices.indexOf(name) > -1 ? Number(value(name)) : value(name);
        });
        var button = $("send");
        var id = ++requestId;
        button.disabled = true;
        button.textContent = "Calculating…";
        $("form-error").hidden = true;
        try {
            var response = await fetch("/predict", {
                method: "POST",
                headers: { "Content-Type": "application/json", "Accept": "application/json" },
                body: JSON.stringify(payload)
            });
            var data = await response.json().catch(function () { return {}; });
            if (!response.ok) {
                throw new Error((data.error && data.error.message) || "The estimate could not be calculated. Please try again.");
            }
            if (typeof data.prediction !== "number" || !Number.isFinite(data.prediction)) {
                throw new Error("The server sent an unexpected reply. Please try again.");
            }
            if (id === requestId) showResult(data.prediction);
        } catch (error) {
            $("form-error").textContent = error instanceof TypeError
                ? "Could not reach the server. Check your connection and try again."
                : error.message;
            $("form-error").hidden = false;
        } finally {
            button.disabled = false;
            button.textContent = "Get estimate";
        }
    });

    count();
    show(0, false);
})();
