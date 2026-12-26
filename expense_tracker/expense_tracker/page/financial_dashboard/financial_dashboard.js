frappe.pages["financial-dashboard"].on_page_load = function (wrapper) {
    wrapper.financial_dashboard = new ExpenseFinancialDashboard(wrapper);
};

class ExpenseFinancialDashboard {
    constructor(wrapper) {
        this.wrapper = $(wrapper);

        this.page = frappe.ui.make_app_page({
            parent: wrapper,
            title: __("Financial Dashboard"),
            single_column: true
        });

        this.root = $('<section class="et-dashboard"></section>');
        this.root.appendTo(this.page.main);

        this.render_layout();
        this.request_id = 0;
        this.create_filters();
        this.bind_actions();

        this.page.set_secondary_action(
            __("Refresh"),
            () => this.load_summary()
        );

        this.reset_filters().then(
            () => this.load_summary()
        );
    }

    render_layout() {
        this.root.html(`
            <div class="et-header">
                <div>
                    <div class="et-eyebrow">FINANCIAL MANAGEMENT</div>
                    <h2>Financial Overview</h2>
                    <p>Monitor your income, expenses and cash flow.</p>
                </div>
                <div class="et-actions">
                    <button type="button"
                        class="btn btn-default et-add-expense">
                        + Add Expense
                    </button>
                    <button type="button"
                        class="btn btn-primary et-add-income">
                        + Add Income
                    </button>
                </div>
            </div>

            <section class="et-panel et-filter-panel">
                <div class="et-filter-heading">
                    <h4>Reporting Period</h4>
                    <p>Select the transactions you want to analyse.</p>
                </div>
                <div class="et-filters">
                    <div data-filter="from_date"></div>
                    <div data-filter="to_date"></div>
                    <div data-filter="income_category"></div>
                    <div data-filter="expense_category"></div>
                </div>
                <div class="et-filter-actions">
                    <button type="button"
                        class="btn btn-default et-reset">
                        Reset Filters
                    </button>
                    <button type="button"
                        class="btn btn-primary et-apply">
                        Apply Filters
                    </button>
                </div>
            </section>

            <div class="et-status"
                role="status" aria-live="polite">
                Financial data connection pending.
            </div>

            <div class="et-summary-grid">
                <article class="et-metric et-income">
                    <span class="et-metric-label">Total Income</span>
                    <strong data-metric="total_income">—</strong>
                    <span class="et-metric-note">Received income</span>
                </article>

                <article class="et-metric et-expense">
                    <span class="et-metric-label">Total Expenses</span>
                    <strong data-metric="total_expense">—</strong>
                    <span class="et-metric-note">Paid expenses</span>
                </article>

                <article class="et-metric et-balance">
                    <span class="et-metric-label">Net Cash Flow</span>
                    <strong data-metric="net_cash_flow">—</strong>
                    <span class="et-metric-note">Income minus expenses</span>
                </article>
            </div>

            <section class="et-panel et-chart-panel">
                <h4>Monthly Financial Performance</h4>
                <p>Compare received income and paid expenses.</p>
                <div class="et-chart"
                    aria-label="Monthly financial performance">
                    <div class="et-empty">
                        Financial data is not loaded yet.
                    </div>
                </div>
            </section>

            <section class="et-panel">
                <h4>Transaction Overview</h4>
                <div class="et-transaction-grid">
                    <div class="et-transaction">
                        <span>Received Income Entries</span>
                        <strong data-metric="income_count">—</strong>
                        <button type="button"
                            class="btn btn-default et-view-income">
                            View Income Entries
                        </button>
                    </div>

                    <div class="et-transaction">
                        <span>Paid Expense Entries</span>
                        <strong data-metric="expense_count">—</strong>
                        <button type="button"
                            class="btn btn-default et-view-expense">
                            View Expense Entries
                        </button>
                    </div>
                </div>
            </section>

            <div class="et-footer">
                Figures include received income and paid expenses
                based on their recorded transaction dates.
                Draft and cancelled entries are excluded.
            </div>
        `);
    }

    create_filters() {
        this.filters = {};

        const definitions = [
            {
                fieldname: "from_date",
                label: __("From Date"),
                fieldtype: "Date",
                reqd: 1
            },
            {
                fieldname: "to_date",
                label: __("To Date"),
                fieldtype: "Date",
                reqd: 1
            },
            {
                fieldname: "income_category",
                label: __("Income Category"),
                fieldtype: "Link",
                options: "Income Category"
            },
            {
                fieldname: "expense_category",
                label: __("Expense Category"),
                fieldtype: "Link",
                options: "Expense Category"
            }
        ];

        definitions.forEach(df => {
            this.filters[df.fieldname] =
                frappe.ui.form.make_control({
                    parent: this.root.find(
                        `[data-filter="${df.fieldname}"]`
                    ),
                    df: df,
                    render_input: true
                });

            this.filters[df.fieldname].refresh();
        });

    }

    async reset_filters() {
        const today = frappe.datetime.get_today();

        await Promise.all([
            this.filters.from_date.set_value(
                today.slice(0, 7) + "-01"
            ),
            this.filters.to_date.set_value(today),
            this.filters.income_category.set_value(""),
            this.filters.expense_category.set_value("")
        ]);
    }

    bind_actions() {
        this.root.on("click", ".et-add-income", () => {
            frappe.new_doc("Income Entry");
        });

        this.root.on("click", ".et-add-expense", () => {
            frappe.new_doc("Expense Entry");
        });

        this.root.on("click", ".et-view-income", () => {
            frappe.set_route("List", "Income Entry");
        });

        this.root.on("click", ".et-view-expense", () => {
            frappe.set_route("List", "Expense Entry");
        });

        this.root.on("click", ".et-reset", async () => {
            await this.reset_filters();
            this.load_summary();
        });

        this.root.on("click", ".et-apply", () => {
            this.load_summary();
        });
    }

    get_filter_values() {
        return {
            from_date: this.filters.from_date.get_value(),
            to_date: this.filters.to_date.get_value(),
            income_category:
                this.filters.income_category.get_value() || "",
            expense_category:
                this.filters.expense_category.get_value() || ""
        };
    }

    set_status(message) {
        this.root.find(".et-status").text(message);
    }

    clear_summary(message) {
        this.root.find("[data-metric]").text("—");
        this.root.find("[data-metric]").removeClass("et-negative");

        this.root.find(".et-chart").empty().append(
            $('<div class="et-empty"></div>').text(message)
        );
    }

    set_loading(loading) {
        this.root.attr("aria-busy", String(loading));

        this.root.find(".et-apply, .et-reset")
            .prop("disabled", loading);
    }

    format_amount(value, currency) {
        const raw = String(value);

        if (!/^-?\d+(\.\d+)?$/.test(raw)) {
            throw new Error("Invalid financial amount");
        }

        const parts = raw.split(".");
        const whole = parts[0].replace(
            /\B(?=(\d{3})+(?!\d))/g, ","
        );

        const fraction = (parts[1] || "").padEnd(2, "0");

        return `${currency} ${whole}.${fraction}`;
    }

    async load_summary() {
        const request_id = ++this.request_id;
        const filters = this.get_filter_values();

        this.clear_summary(__("Loading financial data..."));

        if (
            !filters.from_date ||
            !filters.to_date ||
            filters.from_date > filters.to_date
        ) {
            this.set_loading(false);
            this.set_status(__("Select a valid date range."));
            this.clear_summary(__("Invalid reporting period."));
            return;
        }

        this.set_loading(true);
        this.set_status(__("Loading financial summary..."));

        try {
            const response = await frappe.call({
                method:
                    "expense_tracker.reporting_api.get_financial_summary",
                type: "GET",
                args: filters
            });

            if (request_id !== this.request_id) {
                return;
            }

            const data = response.message;

            if (
                !data ||
                typeof data.currency !== "string" ||
                !/^[A-Z]{3}$/.test(data.currency) ||
                !Array.isArray(data.monthly_summary) ||
                !Number.isSafeInteger(data.income_count) ||
                !Number.isSafeInteger(data.expense_count) ||
                data.income_count < 0 ||
                data.expense_count < 0
            ) {
                throw new Error("Invalid financial summary");
            }

            this.render_summary(data);

            this.set_status(
                __("Reporting period: {0} to {1}", [
                    data.from_date,
                    data.to_date
                ])
            );

        } catch (error) {
            if (request_id !== this.request_id) {
                return;
            }

            this.clear_summary(
                __("Financial data could not be loaded.")
            );

            this.set_status(
                __("Unable to load summary. Check your filters and permissions, then retry.")
            );

        } finally {
            if (request_id === this.request_id) {
                this.set_loading(false);
            }
        }
    }

    render_summary(data) {
        const amounts = {};

        [
            "total_income",
            "total_expense",
            "net_cash_flow"
        ].forEach(field => {
            amounts[field] = this.format_amount(
                data[field], data.currency
            );
        });

        Object.entries(amounts).forEach(([field, value]) => {
            this.root.find(`[data-metric="${field}"]`).text(value);
        });

        this.root.find('[data-metric="net_cash_flow"]')
            .toggleClass(
                "et-negative",
                String(data.net_cash_flow).startsWith("-")
            );

        ["income_count", "expense_count"].forEach(field => {
            this.root.find(`[data-metric="${field}"]`)
                .text(data[field].toLocaleString());
        });

        this.render_monthly_chart(data);
    }

    render_monthly_chart(data) {
        const container = this.root.find(".et-chart");
        container.empty();

        if (!data.monthly_summary.length) {
            container.append(
                $('<div class="et-empty"></div>').text(
                    __("No received income or paid expenses in this period.")
                )
            );
            return;
        }

        const months = new Map();

        data.monthly_summary.forEach(row => {
            if (
                typeof row.month !== "string" ||
                !/^\d{4}-(0[1-9]|1[0-2])$/.test(row.month) ||
                months.has(row.month)
            ) {
                throw new Error("Invalid monthly summary");
            }

            this.format_amount(row.total_income, data.currency);
            this.format_amount(row.total_expense, data.currency);

            const income = Number(row.total_income);
            const expense = Number(row.total_expense);

            if (
                !Number.isFinite(income) ||
                !Number.isFinite(expense) ||
                income < 0 ||
                expense < 0 ||
                income > Number.MAX_SAFE_INTEGER ||
                expense > Number.MAX_SAFE_INTEGER
            ) {
                throw new Error("Invalid chart amount");
            }

            months.set(row.month, {
                income,
                expense
            });
        });

        const labels = [];
        const income_values = [];
        const expense_values = [];

        const start = data.from_date.slice(0, 7);
        const end = data.to_date.slice(0, 7);

        if (
            !/^\d{4}-(0[1-9]|1[0-2])$/.test(start) ||
            !/^\d{4}-(0[1-9]|1[0-2])$/.test(end) ||
            start > end
        ) {
            throw new Error("Invalid chart period");
        }

        let year = Number(start.slice(0, 4));
        let month = Number(start.slice(5, 7));

        for (const key of months.keys()) {
            if (key < start || key > end) {
                throw new Error("Month outside reporting period");
            }
        }

        for (let i = 0; i < 14; i++) {
            const key = `${year}-${String(month).padStart(2, "0")}`;

            if (key > end) {
                break;
            }

            const values = months.get(key) || {
                income: 0,
                expense: 0
            };

            labels.push(key);
            income_values.push(values.income);
            expense_values.push(values.expense);

            month += 1;

            if (month === 13) {
                month = 1;
                year += 1;
            }
        }

        if (labels[labels.length - 1] !== end) {
            throw new Error("Unsupported chart period");
        }

        const chart_target = $('<div class="et-chart-target"></div>');
        container.append(chart_target);

        try {
            new frappe.Chart(chart_target[0], {
                title: __("Monthly comparison ({0})", [
                    data.currency
                ]),
                data: {
                    labels: labels,
                    datasets: [
                        {
                            name: __("Received Income"),
                            values: income_values
                        },
                        {
                            name: __("Paid Expenses"),
                            values: expense_values
                        }
                    ]
                },
                type: "bar",
                height: 280,
                colors: ["#16a34a", "#dc2626"],
                barOptions: {
                    spaceRatio: 0.4
                },
                axisOptions: {
                    xAxisMode: "tick",
                    yAxisMode: "span"
                },
                valuesOverPoints: 0,
                animate: 0
            });
        } catch (error) {
            container.empty().append(
                $('<div class="et-empty"></div>').text(
                    __("Chart unavailable. Financial totals remain available.")
                )
            );
        }
    }
}
