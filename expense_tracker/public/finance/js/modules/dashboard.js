/* Finance - Financial Dashboard Controller */

"use strict";

class FinanceDashboard {
    constructor() {
        this.root = document.getElementById("financial-dashboard");
        this.form = document.getElementById("dashboard-filters");
        this.fromDate = document.getElementById("dashboard-from");
        this.toDate = document.getElementById("dashboard-to");
        this.applyButton = document.getElementById("dashboard-apply");
        this.status = document.getElementById("dashboard-status");
        this.chart = document.getElementById("dashboard-chart");

        this.financialChart = new FinancialChart(
            this.chart,
            value => this.formatAmount(value)
        );

        this.requestId = 0;
        this.summary = null;

        this.initializeDates();
        this.bindEvents();

        this.applyButton.disabled = false;

        this.loadSummary();
    }

    localDate(date) {
        const year = date.getFullYear();
        const month = String(date.getMonth() + 1).padStart(2, "0");
        const day = String(date.getDate()).padStart(2, "0");

        return `${year}-${month}-${day}`;
    }

    initializeDates() {
        const today = new Date();

        const firstDay = new Date(
            today.getFullYear(),
            today.getMonth(),
            1
        );

        this.fromDate.value = this.localDate(firstDay);
        this.toDate.value = this.localDate(today);
    }

    bindEvents() {
        this.form.addEventListener("submit", event => {
            event.preventDefault();
            this.loadSummary();
        });

        this.form.addEventListener("change", () => {
            if (this.root.getAttribute("aria-busy") !== "true") {
                this.setStatus(
                    "Filters changed. Apply filters to update the results."
                );
            }
        });
    }

    getFilters() {
        return {
            from_date: this.fromDate.value,
            to_date: this.toDate.value
        };
    }

    validateFilters(filters) {
        const start = filters.from_date;
        const end = filters.to_date;

        if (!start || !end) {
            throw new Error("Select both dates.");
        }

        if (start > end) {
            throw new Error(
                "From date cannot be after To date."
            );
        }

        const duration = (
            Date.parse(end) - Date.parse(start)
        ) / 86400000;

        if (!Number.isFinite(duration) || duration > 366) {
            throw new Error(
                "Select a date range of up to 367 days."
            );
        }
    }

    setStatus(message, error = false) {
        this.status.textContent = message;

        this.status.classList.toggle(
            "is-error",
            error
        );
    }

    setLoading(loading) {
        this.root.setAttribute(
            "aria-busy",
            String(loading)
        );

        this.applyButton.disabled = loading;
        this.fromDate.disabled = loading;
        this.toDate.disabled = loading;

        this.applyButton.textContent = loading
            ? "Loading..."
            : "Apply filters";
    }

    clearSummary() {
        this.summary = null;

        for (const id of [
            "metric-income",
            "metric-expense",
            "metric-cash-flow",
            "dashboard-income-count",
            "dashboard-expense-count"
        ]) {
            document.getElementById(id).textContent = "—";
        }

        this.root.querySelectorAll("[data-metric-currency]")
            .forEach(element => {
                element.textContent = "—";
            });

        this.root.querySelector(".metric-cash-flow")
            .classList.remove("is-negative");

        this.chart.textContent = "No financial activity to display.";
    }

    formatAmount(value) {
        if (
            typeof value !== "string" ||
            !/^-?\d+(\.\d+)?$/.test(value)
        ) {
            throw new Error("Invalid financial amount.");
        }

        const [whole, fraction = ""] = value.split(".");

        const grouped = whole.replace(
            /\B(?=(\d{3})+(?!\d))/g,
            ","
        );

        return `${grouped}.${fraction.padEnd(2, "0")}`;
    }

    validateSummary(data, filters) {
        if (
            !data ||
            typeof data !== "object" ||
            typeof data.currency !== "string" ||
            !/^[A-Z]{3}$/.test(data.currency) ||
            !Array.isArray(data.monthly_summary) ||
            data.from_date !== filters.from_date ||
            data.to_date !== filters.to_date
        ) {
            throw new Error("Invalid financial summary.");
        }

        for (const field of [
            "total_income",
            "total_expense",
            "net_cash_flow"
        ]) {
            this.formatAmount(data[field]);
        }

        if (
            data.total_income.startsWith("-") ||
            data.total_expense.startsWith("-")
        ) {
            throw new Error("Invalid transaction totals.");
        }

        for (const field of [
            "income_count",
            "expense_count"
        ]) {
            if (
                !Number.isSafeInteger(data[field]) ||
                data[field] < 0
            ) {
                throw new Error("Invalid transaction count.");
            }
        }
    }

    renderSummary(data) {
        const values = {
            "metric-income": data.total_income,
            "metric-expense": data.total_expense,
            "metric-cash-flow": data.net_cash_flow
        };

        for (const [id, amount] of Object.entries(values)) {
            document.getElementById(id).textContent =
                this.formatAmount(amount);
        }

        this.root.querySelectorAll("[data-metric-currency]")
            .forEach(element => {
                element.textContent = data.currency;
            });

        this.root.querySelector(".metric-cash-flow")
            .classList.toggle(
                "is-negative",
                data.net_cash_flow.startsWith("-")
            );

        document.getElementById(
            "dashboard-income-count"
        ).textContent = data.income_count.toLocaleString();

        document.getElementById(
            "dashboard-expense-count"
        ).textContent = data.expense_count.toLocaleString();

        try {
            this.financialChart.render(data);
        } catch (error) {
            this.chart.textContent =
                "Unable to display monthly financial activity.";
        }
    }

    async loadSummary() {
        const requestId = ++this.requestId;
        const filters = this.getFilters();

        this.clearSummary();

        try {
            this.validateFilters(filters);
        } catch (error) {
            this.setLoading(false);
            this.setStatus(error.message, true);
            return;
        }

        this.setLoading(true);
        this.setStatus("Loading financial performance...");

        try {
            const data = await FinanceAPI.getFinancialSummary(
                filters
            );

            if (requestId !== this.requestId) {
                return;
            }

            this.validateSummary(data, filters);
            this.renderSummary(data);

            this.summary = data;

            const period = (
                `${data.from_date} to ${data.to_date}`
            );

            if (
                data.income_count === 0 &&
                data.expense_count === 0
            ) {
                this.setStatus(
                    `No settled transactions for ${period}.`
                );
            } else {
                this.setStatus(
                    `Showing financial performance for ${period}.`
                );
            }

        } catch (error) {
            if (requestId !== this.requestId) {
                return;
            }

            this.clearSummary();

            const message = error instanceof FinanceAPIError
                ? error.message
                : "Unable to display financial data.";

            this.setStatus(message, true);

        } finally {
            if (requestId === this.requestId) {
                this.setLoading(false);
            }
        }
    }
}

document.addEventListener("DOMContentLoaded", () => {
    if (document.getElementById("financial-dashboard")) {
        new FinanceDashboard();
    }
});
