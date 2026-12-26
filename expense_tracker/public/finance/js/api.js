/* Finance - Read-only API Client */

"use strict";

class FinanceAPIError extends Error {
    constructor(message, status = 0) {
        super(message);
        this.name = "FinanceAPIError";
        this.status = status;
    }
}

class FinanceAPI {
    static async get(method, params = {}) {
        if (!method.startsWith("expense_tracker.") ||
            !/^[a-zA-Z0-9_.]+$/.test(method)) {
            throw new FinanceAPIError(
                "Invalid application API method."
            );
        }

        const url = new URL(
            "/api/method/" + method,
            window.location.origin
        );

        for (const [key, value] of Object.entries(params)) {
            if (value !== null &&
                value !== undefined &&
                value !== "") {
                url.searchParams.set(key, String(value));
            }
        }

        const controller = new AbortController();

        const timeout = window.setTimeout(
            () => controller.abort(),
            20000
        );

        try {
            const response = await fetch(url, {
                method: "GET",
                credentials: "same-origin",
                cache: "no-store",
                redirect: "error",
                headers: {
                    "Accept": "application/json"
                },
                signal: controller.signal
            });

            if (response.status === 401) {
                throw new FinanceAPIError(
                    "Your session has expired. Please sign in again.",
                    401
                );
            }

            if (response.status === 403) {
                throw new FinanceAPIError(
                    "You do not have permission to access this data.",
                    403
                );
            }

            if (response.status === 429) {
                throw new FinanceAPIError(
                    "Too many requests. Please try again shortly.",
                    429
                );
            }

            if (!response.ok) {
                throw new FinanceAPIError(
                    "Unable to load the requested data.",
                    response.status
                );
            }

            const payload = await response.json();

            if (!payload ||
                typeof payload !== "object" ||
                !Object.prototype.hasOwnProperty.call(
                    payload, "message"
                )) {
                throw new FinanceAPIError(
                    "Unexpected server response."
                );
            }

            return payload.message;

        } catch (error) {
            if (error instanceof FinanceAPIError) {
                throw error;
            }

            if (error.name === "AbortError") {
                throw new FinanceAPIError(
                    "The request timed out. Please try again."
                );
            }

            throw new FinanceAPIError(
                "Unable to communicate with the server."
            );

        } finally {
            window.clearTimeout(timeout);
        }
    }

    static getFinancialSummary(filters) {
        return this.get(
            "expense_tracker.reporting_api.get_financial_summary",
            {
                from_date: filters.from_date,
                to_date: filters.to_date,
                income_category: filters.income_category,
                expense_category: filters.expense_category
            }
        );
    }
}
