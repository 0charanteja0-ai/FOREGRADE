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
    var mode = "quick";
    var lastPayload = null;
    var lastGrade = 0;
    var margin = 3;
    var timer = null;
    var quickNames = $("workspace").dataset.quick.split(" ");
    var studyLabels = ["Under 2 h", "2 to 5 h", "5 to 10 h", "Over 10 h"];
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
    function active() {
        return fields.filter(function (field) {
            return mode === "full" || quickNames.indexOf(field.dataset.field) > -1;
        });
    }
    function count() {
        var list = active();
        var done = list.filter(function (field) { return !problem(field); }).length;
        $("meter").max = list.length;
        $("meter").value = done;
        $("answered").textContent = done + " of " + list.length + " answered";
    }
    function validate(index) {
        var first = null;
        var list = mode === "quick" ? active() : Array.from(steps[index].querySelectorAll("[data-field]"));
        list.forEach(function (field) {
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
        if (mode === "quick") {
            steps.forEach(function (step) { step.hidden = false; });
            $("back").hidden = $("next").hidden = $("review").hidden = true;
            $("send").hidden = false;
        }
        if (moveFocus) {
            $("workspace").scrollIntoView();
            if (mode === "full") steps[current].querySelector("h3").focus({ preventScroll: true });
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
        if (mode === "full" && current === steps.length - 1) buildReview();
    }
    form.addEventListener("input", changed);
    form.addEventListener("change", changed);
    form.addEventListener("keydown", function (event) {
        if (event.key === "Enter" && event.target.tagName === "INPUT" && mode === "full" && current < steps.length - 1) {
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
        show(mode === "full" ? steps.length - 1 : 0, true);
    });
    function setMode(next) {
        mode = next;
        document.querySelectorAll("[data-mode]").forEach(function (button) {
            button.setAttribute("aria-pressed", String(button.dataset.mode === mode));
        });
        $("workspace").classList.toggle("quick", mode === "quick");
        fields.forEach(function (field) {
            mark(field, "");
            field.classList.toggle("skipped", mode === "quick" && quickNames.indexOf(field.dataset.field) < 0);
        });
        clearResult();
        count();
        show(0, false);
    }
    document.querySelectorAll("[data-mode]").forEach(function (button) {
        button.addEventListener("click", function () { setMode(button.dataset.mode); });
    });
    $("share").addEventListener("click", async function () {
        var url = location.origin + "/";
        try {
            if (navigator.share) {
                await navigator.share({ title: "FOREGRADE", url: url });
            } else {
                await navigator.clipboard.writeText(url);
                $("share").textContent = "Link copied";
            }
        } catch (e) { /* the visitor closed the share sheet */ }
    });
    $("revise").addEventListener("click", function () {
        $("result").hidden = true;
        show(0, true);
    });
    $("print").addEventListener("click", function () { window.print(); });

    function draw(grade) {
        var x = grade * 20 + 10;
        var left = Math.max(0, x - margin * 20);
        $("result-line").setAttribute("x1", x);
        $("result-line").setAttribute("x2", x);
        $("result-band").setAttribute("x", left);
        $("result-band").setAttribute("width", Math.min(420, x + margin * 20) - left);
    }
    function describe(name, amount) {
        if (name === "studytime") return studyLabels[amount - 1];
        return name === "failures" && amount === 3 ? "3+" : String(amount);
    }
    function showResult(grade) {
        lastGrade = grade;
        margin = mode === "quick" ? 3.2 : 3;
        $("result-value").textContent = grade.toFixed(1);
        $("result-summary").textContent = "Give or take about 3 marks (roughly " + Math.max(0, grade - margin).toFixed(0) +
            " to " + Math.min(20, grade + margin).toFixed(0) + "), and some students land further off. The dataset average is 10.4 and a pass is 10.";
        document.querySelectorAll("[data-what]").forEach(function (slider) {
            var name = slider.dataset.what;
            if (name === "absences") slider.max = Math.max(40, lastPayload.absences);
            slider.value = lastPayload[name];
            slider.nextElementSibling.textContent = describe(name, lastPayload[name]);
            slider.setAttribute("aria-valuetext", describe(name, lastPayload[name]));
        });
        $("whatif-out").textContent = "Move a slider to see how the estimate reacts.";
        draw(grade);
        $("result").hidden = false;
        $("result-heading").focus({ preventScroll: true });
        $("result").scrollIntoView();
    }

    async function ask(payload) {
        var response = await fetch(mode === "quick" ? "/predict/quick" : "/predict", {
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
        return data.prediction;
    }

    document.querySelectorAll("[data-what]").forEach(function (slider) {
        slider.addEventListener("input", function () {
            var name = slider.dataset.what;
            var label = describe(name, Number(slider.value));
            slider.nextElementSibling.textContent = label;
            slider.setAttribute("aria-valuetext", label);
            var id = ++requestId;
            clearTimeout(timer);
            timer = setTimeout(async function () {
                var payload = Object.assign({}, lastPayload);
                document.querySelectorAll("[data-what]").forEach(function (other) {
                    payload[other.dataset.what] = Number(other.value);
                });
                try {
                    var grade = await ask(payload);
                    if (id !== requestId) return;
                    var change = grade - lastGrade;
                    $("whatif-out").textContent = "New estimate " + grade.toFixed(1) + " (" +
                        (Math.abs(change) < 0.05 ? "no change" : (change > 0 ? "up " : "down ") + Math.abs(change).toFixed(1)) + ")";
                    draw(grade);
                } catch (error) {
                    if (id === requestId) $("whatif-out").textContent = "Could not update the estimate. Move the slider to try again.";
                }
            }, 350);
        });
    });

    form.addEventListener("submit", async function (event) {
        event.preventDefault();
        var bad = active().find(problem);
        if (bad) {
            var index = steps.indexOf(bad.closest(".step"));
            if (mode === "full") show(index, true);
            validate(index);
            return;
        }
        var payload = {};
        active().forEach(function (field) {
            var name = field.dataset.field;
            payload[name] = numericChoices.indexOf(name) > -1 ? Number(value(name)) : value(name);
        });
        var button = $("send");
        var id = ++requestId;
        button.disabled = true;
        button.textContent = "Calculating…";
        $("form-error").hidden = true;
        try {
            var grade = await ask(payload);
            if (id !== requestId) return;
            lastPayload = payload;
            showResult(grade);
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

    setMode("quick");
})();
