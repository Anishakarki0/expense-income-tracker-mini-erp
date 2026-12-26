/* Finance - Monthly Financial Chart */

"use strict";

class FinancialChart {
    constructor(container, formatAmount) {
        this.container = container;
        this.formatAmount = formatAmount;
    }

    element(tag, className, text) {
        const node = document.createElement(tag);

        if (className) {
            node.className = className;
        }

        if (text !== undefined) {
            node.textContent = text;
        }

        return node;
    }

    normalizeMonths(summary) {
        const months = new Map();

        const start = summary.from_date.slice(0, 7);
        const end = summary.to_date.slice(0, 7);

        for (const row of summary.monthly_summary) {
            if (
                !row ||
                typeof row.month !== "string" ||
                !/^\d{4}-(0[1-9]|1[0-2])$/.test(row.month) ||
                row.month < start ||
                row.month > end ||
                months.has(row.month)
            ) {
                throw new Error("Invalid monthly financial data.");
            }

            for (const field of [
                "total_income",
                "total_expense"
            ]) {
                const value = row[field];

                if (
                    typeof value !== "string" ||
                    !/^\d+(\.\d+)?$/.test(value) ||
                    !Number.isFinite(Number(value)) ||
                    Number(value) > Number.MAX_SAFE_INTEGER
                ) {
                    throw new Error("Invalid chart amount.");
                }
            }

            months.set(row.month, row);
        }

        let [year, month] = start.split("-").map(Number);

        const result = [];

        for (let i = 0; i < 14; i++) {
            const key = (
                `${year}-${String(month).padStart(2, "0")}`
            );

            if (key > end) {
                break;
            }

            result.push(
                months.get(key) || {
                    month: key,
                    total_income: "0",
                    total_expense: "0"
                }
            );

            if (key === end) {
                return result;
            }

            month++;

            if (month > 12) {
                month = 1;
                year++;
            }
        }

        throw new Error("Invalid chart date range.");
    }

    calculateScale(maximum) {
        const rawStep = Math.max(maximum, 1) / 4;
        const magnitude = 10 ** Math.floor(
            Math.log10(rawStep)
        );

        const normalized = rawStep / magnitude;

        const factor = [1, 2, 2.5, 5, 10].find(
            value => value >= normalized
        ) || 10;

        const step = factor * magnitude;

        return {
            step,
            maximum: step * 4
        };
    }

    monthLabel(month) {
        const date = new Date(`${month}-01T00:00:00Z`);

        return new Intl.DateTimeFormat("en", {
            month: "short",
            year: "2-digit",
            timeZone: "UTC"
        }).format(date);
    }

    renderEmpty() {
        const empty = this.element(
            "div",
            "chart-empty-state"
        );

        const icon = this.element(
            "div",
            "chart-empty-icon"
        );

        icon.setAttribute("aria-hidden", "true");

        icon.innerHTML = `
            <svg viewBox="0 0 24 24"
                 width="30" height="30"
                 fill="none"
                 stroke="currentColor"
                 stroke-width="1.6"
                 stroke-linecap="round">
                <path d="M3 3v18h18"/>
                <path d="M8 16v-5M13 16V7M18 16v-8"/>
            </svg>
        `;

        empty.append(
            icon,
            this.element(
                "strong",
                "chart-empty-title",
                "No financial activity yet"
            ),
            this.element(
                "p",
                "chart-empty-description",
                "Received income and paid expenses will appear here."
            )
        );

        this.container.replaceChildren(empty);
    }

    render(summary) {
        if (!summary.monthly_summary.length) {
            this.renderEmpty();
            return;
        }

        const months = this.normalizeMonths(summary);

        const max = Math.max(
            1,
            ...months.flatMap(row => [
                Number(row.total_income),
                Number(row.total_expense)
            ])
        );

        const scale = this.calculateScale(max);

        const wrapper = this.element(
            "div",
            "financial-chart"
        );

        const legend = this.element(
            "div",
            "chart-legend"
        );

        for (const [kind, label] of [
            ["income", "Received income"],
            ["expense", "Paid expenses"]
        ]) {
            const item = this.element(
                "span",
                "chart-legend-item"
            );

            item.append(
                this.element(
                    "span",
                    `chart-legend-dot chart-${kind}`
                ),
                this.element("span", "", label)
            );

            legend.append(item);
        }

        const plot = this.element(
            "div",
            "chart-plot"
        );

        plot.style.setProperty(
            "--chart-months",
            String(months.length)
        );

        const axis = this.element(
            "div",
            "chart-axis"
        );

        axis.setAttribute("aria-hidden", "true");

        const formatter = new Intl.NumberFormat("en", {
            notation: scale.maximum >= 1000000
                ? "compact"
                : "standard",
            maximumFractionDigits: 2
        });

        for (let i = 4; i >= 0; i--) {
            axis.append(
                this.element(
                    "span",
                    "chart-axis-label",
                    formatter.format(scale.step * i)
                )
            );
        }

        for (const row of months) {
            const group = this.element(
                "div",
                "chart-month"
            );

            const bars = this.element(
                "div",
                "chart-bar-group"
            );

            const label = this.monthLabel(row.month);

            for (const [kind, field, name] of [
                ["income", "total_income", "Income"],
                ["expense", "total_expense", "Expenses"]
            ]) {
                const bar = this.element(
                    "div",
                    `chart-bar chart-${kind}`
                );

                const height = (
                    Number(row[field]) / scale.maximum
                ) * 100;

                bar.style.height = `${height}%`;

                if (Number(row[field]) === 0) {
                    bar.classList.add("chart-zero");
                }

                const description = (
                    `${label} - ${name}: ` +
                    `${summary.currency} ` +
                    this.formatAmount(row[field])
                );

                bar.title = description;
                bar.setAttribute("aria-label", description);
                bar.setAttribute("role", "img");
                bar.tabIndex = 0;

                const tooltip = this.element(
                    "span",
                    "chart-tooltip",
                    description
                );

                tooltip.setAttribute("aria-hidden", "true");

                bar.append(tooltip);
                bars.append(bar);
            }

            group.append(
                bars,
                this.element(
                    "span",
                    "chart-month-label",
                    label
                )
            );

            plot.append(group);
        }

        const currency = this.element(
            "span",
            "chart-currency",
            `Currency: ${summary.currency}`
        );

        const frame = this.element(
            "div",
            "chart-frame"
        );

        frame.append(axis, plot);
        wrapper.append(legend, currency, frame);

        this.container.replaceChildren(wrapper);
    }
}
