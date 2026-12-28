(function () {
    "use strict";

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
    try { savedTheme = localStorage.getItem("foregrade-theme"); } catch (e) {}
    applyTheme(savedTheme === "light" ? "light" : "dark");

    var themeToggle = document.querySelector(".theme-toggle");
    if (themeToggle) {
        themeToggle.addEventListener("click", function () {
            var nextTheme = root.dataset.theme === "dark" ? "light" : "dark";
            applyTheme(nextTheme);
            try { localStorage.setItem("foregrade-theme", nextTheme); } catch (e) {}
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
        nav.querySelectorAll("a").forEach(function (link) {
            link.addEventListener("click", function () {
                navToggle.setAttribute("aria-expanded", "false");
                nav.classList.remove("open");
            });
        });
    }

    var form = document.getElementById("prediction-form");
    if (!form) return;

    var steps = Array.from(form.querySelectorAll(".prediction-step"));
    var progressItems = Array.from(form.querySelectorAll("[data-progress]"));
    var backButton = document.getElementById("prediction-back");
    var nextButton = document.getElementById("prediction-next");
    var submitButton = document.getElementById("prediction-submit");
    var resetButton = form.querySelector(".prediction-reset");
    var stepCount = document.getElementById("step-count");
    var stepTitle = document.getElementById("step-title");
    var stepDescription = document.getElementById("step-description");
    var reviewPanel = document.getElementById("prediction-review");
    var reviewList = document.getElementById("review-list");
    var validation = document.getElementById("prediction-validation");
    var resultPanel = document.getElementById("prediction-result");
    var resultValue = document.getElementById("result-value");
    var reviseButton = document.getElementById("prediction-revise");
    var currentStep = 0;
    var titles = ["Student Information", "Family Background", "Education and Study Habits", "School Support and Lifestyle"];
    var descriptions = [
        "Start with the student's school and personal context.",
        "Add the household and family background details.",
        "Describe travel, study patterns and previous academic context.",
        "Complete the remaining support, wellbeing and lifestyle inputs."
    ];

    function showMessage(message) {
        validation.textContent = message;
        validation.hidden = false;
        validation.scrollIntoView({ behavior: "smooth", block: "center" });
    }
    function clearMessage() {
        validation.textContent = "";
        validation.hidden = true;
    }
    function renderStep() {
        steps.forEach(function (step, index) {
            step.hidden = index !== currentStep;
            step.classList.toggle("active", index === currentStep);
        });
        progressItems.forEach(function (item, index) {
            item.classList.toggle("active", index === currentStep);
            item.classList.toggle("complete", index < currentStep);
            if (index === currentStep) item.setAttribute("aria-current", "step");
            else item.removeAttribute("aria-current");
        });
        stepCount.textContent = "Step " + (currentStep + 1) + " of " + steps.length;
        stepTitle.textContent = titles[currentStep];
        stepDescription.textContent = descriptions[currentStep];
        backButton.hidden = currentStep === 0;
        nextButton.hidden = currentStep === steps.length - 1;
        submitButton.hidden = currentStep !== steps.length - 1;
        reviewPanel.hidden = true;
        clearMessage();
    }
    function validateCurrentStep() {
        var fields = Array.from(steps[currentStep].querySelectorAll("input, select"));
        for (var i = 0; i < fields.length; i += 1) {
            if (!fields[i].checkValidity()) {
                fields[i].reportValidity();
                fields[i].focus();
                return false;
            }
        }
        return true;
    }
    function getPayload() {
        var payload = {};
        Array.from(form.querySelectorAll("input[name], select[name]")).forEach(function (field) {
            payload[field.name] = field.type === "number" ? Number(field.value) : field.value;
        });
        return payload;
    }
    function buildReview() {
        reviewList.replaceChildren();
        Array.from(form.querySelectorAll(".prediction-step input, .prediction-step select")).forEach(function (field) {
            var label = form.querySelector('label[for="' + field.id + '"]');
            var selected = field.tagName === "SELECT" ? field.options[field.selectedIndex].text : field.value;
            var item = document.createElement("div");
            var term = document.createElement("dt");
            var detail = document.createElement("dd");
            term.textContent = label ? label.textContent : field.name;
            detail.textContent = selected;
            item.append(term, detail);
            reviewList.appendChild(item);
        });
        reviewPanel.hidden = false;
    }

    nextButton.addEventListener("click", function () {
        if (!validateCurrentStep()) return;
        if (currentStep < steps.length - 1) {
            currentStep += 1;
            renderStep();
            document.querySelector(".prediction-workspace").scrollIntoView({ behavior: "smooth", block: "start" });
        }
    });
    backButton.addEventListener("click", function () {
        if (currentStep > 0) {
            currentStep -= 1;
            renderStep();
        }
    });
    resetButton.addEventListener("click", function () {
        form.reset();
        currentStep = 0;
        resultPanel.hidden = true;
        resultValue.textContent = "—";
        clearMessage();
        renderStep();
    });
    reviseButton.addEventListener("click", function () {
        resultPanel.hidden = true;
        currentStep = 0;
        renderStep();
        document.getElementById("prediction").scrollIntoView({ behavior: "smooth" });
    });

    form.addEventListener("submit", async function (event) {
        event.preventDefault();
        if (!validateCurrentStep()) return;
        clearMessage();
        buildReview();
        reviewPanel.scrollIntoView({ behavior: "smooth", block: "center" });
        submitButton.disabled = true;
        submitButton.textContent = "Calculating…";
        try {
            var response = await fetch("/predict", {
                method: "POST",
                headers: { "Content-Type": "application/json", "Accept": "application/json" },
                body: JSON.stringify(getPayload())
            });
            var data = await response.json().catch(function () { return {}; });
            if (!response.ok) {
                var detail = data && data.error && data.error.message ? data.error.message : "The prediction could not be completed. Please try again.";
                throw new Error(detail);
            }
            if (!data || typeof data.prediction !== "number" || !Number.isFinite(data.prediction)) {
                throw new Error("The server returned an unexpected prediction response.");
            }
            resultValue.textContent = data.prediction.toFixed(2);
            resultPanel.hidden = false;
            resultPanel.scrollIntoView({ behavior: "smooth", block: "center" });
        } catch (error) {
            showMessage(error.message || "A network error occurred. Please check your connection and try again.");
        } finally {
            submitButton.disabled = false;
            submitButton.innerHTML = 'Submit prediction <span aria-hidden="true">→</span>';
        }
    });

    renderStep();
})();