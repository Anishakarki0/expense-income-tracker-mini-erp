# Expense & Income Tracker — Mini ERP

### A full-stack financial management application built with Python and Frappe Framework

![Python](https://img.shields.io/badge/Python-3.14+-3776AB?logo=python&logoColor=white)
![Frappe](https://img.shields.io/badge/Frappe-v16-0089FF)
![MariaDB](https://img.shields.io/badge/MariaDB-Database-003545?logo=mariadb)
![JavaScript](https://img.shields.io/badge/JavaScript-Frontend-F7DF1E?logo=javascript&logoColor=black)
![Tests](https://img.shields.io/badge/Local%20Tests-70%20Passed-brightgreen)
![License](https://img.shields.io/badge/License-MIT-blue)
![Status](https://img.shields.io/badge/Status-Active%20Development-orange)

## Project Overview

Expense & Income Tracker is an independent financial management application designed to simplify income recording, expense management, transaction monitoring and cash flow analysis.

The project combines a custom responsive financial dashboard with a structured Python backend, permission-aware REST APIs, financial validation, transaction lifecycle controls and automated testing.

It demonstrates practical full-stack development, database modeling, backend architecture, financial data processing, access control and software quality assurance using the Frappe ecosystem.

## Project Highlights

| Engineering Metric | Current Implementation |
|---|---:|
| Financial DocTypes | 6 |
| REST API endpoints | 8 |
| API modules | 7 |
| Dedicated automated test methods | 70 |
| Successful manual validation checks | 585 |
| Application-specific user roles | 3 |
| Dashboard themes | 2 |
| GitHub Actions workflows | 2 |

The automated test results and manual validation checks reflect the latest recorded local development milestone. Manual checks are counted separately and are not represented as automated tests.

## Table of Contents

- [Business Objectives](#business-objectives)
- [Core Features](#core-features)
- [Application Interface](#application-interface)
- [System Architecture](#system-architecture)
- [Technology Stack](#technology-stack)
- [Database Design](#database-design)
- [Transaction Lifecycle](#transaction-lifecycle)
- [REST API Reference](#rest-api-reference)
- [Role-Based Access Control](#role-based-access-control)
- [Security and Data Integrity](#security-and-data-integrity)
- [Financial Reporting](#financial-reporting)
- [Project Structure](#project-structure)
- [Testing and Quality Assurance](#testing-and-quality-assurance)
- [Installation](#installation)
- [Development Roadmap](#development-roadmap)
- [Author](#author)
- [License](#license)

## Business Objectives

The application addresses common financial management requirements for individuals and small organizations:

- Maintain structured income and expense records.
- Organize transactions through configurable categories.
- Associate transactions with parties and payment methods.
- Monitor settled financial activity through a centralized dashboard.
- Prevent unauthorized transaction modifications.
- Maintain visibility into transaction changes.
- Provide a maintainable foundation for future financial modules.

## Core Features

| Module | Implemented Capabilities |
|---|---|
| Income Management | Creation, retrieval, draft updates, settlement and cancellation APIs |
| Expense Management | Creation, retrieval, draft updates, payment and cancellation APIs |
| Financial Categories | Separate income and expense classification |
| Payment Methods | Configurable transaction payment methods |
| Party Management | Customer, supplier, employee and other party classifications |
| Financial Dashboard | Income, expense and net cash flow indicators |
| Financial Analytics | Date filtering, category filtering and monthly aggregation |
| Transaction History | Permission-aware access to recorded document changes |
| Authorization | Role-based, document-level and field-level permission checks |
| Concurrency Protection | Revision validation and database row locking for supported updates |

The transaction backend is implemented. Dedicated custom transaction management screens remain under development.

## Application Interface

The application includes a custom financial dashboard available at `/finance` and a Frappe Desk financial dashboard.

The custom interface provides:

- Responsive application layout.
- Light and dark themes.
- Collapsible desktop navigation.
- Mobile navigation drawer.
- Financial summary cards.
- Date-range filtering.
- Monthly income and expense charts.
- Empty-state and API error handling.
- Loading and stale-response handling for dashboard requests.

The following screenshots were captured directly from the running application using synthetic financial records stored in the local Frappe database.

### Light Mode — Financial Overview

![Expense Tracker light mode financial overview](docs/screenshots/dashboard-light.png)

### Dark Mode — Financial Dashboard

![Expense Tracker dark mode financial dashboard](docs/screenshots/dashboard-dark.png)

### Demonstration Dataset

| Financial Metric | Verified Result |
| --- | ---: |
| Total Income | NPR 840,000.00 |
| Total Expenses | NPR 525,000.00 |
| Net Cash Flow | NPR 315,000.00 |
| Received Income Transactions | 18 |
| Paid Expense Transactions | 18 |
| Months with Financial Activity | 6 |

The demonstration contains 36 synthetic transactions dated between July and December 2026. Financial totals, monthly chart values and transaction counts are calculated from database records through the reporting API rather than hardcoded frontend values.

These screenshots represent the current financial overview implementation. Additional transaction and management interfaces remain under active development.

## System Architecture

```mermaid
flowchart TD
    A[Authenticated User] --> B[Custom Finance Dashboard]
    A --> C[Frappe Desk]

    B --> D[JavaScript API Client]
    D --> E[Reporting API]

    C --> F[Frappe Document Controllers]
    G[Authorized API Consumer] --> H[Transaction and Master Data APIs]

    E --> I[Permission and Field Access Checks]
    H --> I

    I --> J[Financial Reporting Engine]
    I --> K[Transaction Services]

    K --> F
    F --> L[Transaction Validation and Lifecycle Rules]

    J --> M[Frappe ORM and Data Access]
    L --> M
    I --> M

    M --> N[(MariaDB)]
```

### Architectural Responsibilities

| Layer | Responsibility |
|---|---|
| Presentation | Responsive dashboard, navigation, charts and user interactions |
| API | Authenticated access to financial operations and reporting |
| Authorization | Role policies, document permissions and field access |
| Business Logic | Transaction validation, lifecycle enforcement and financial aggregation |
| Persistence | Frappe DocTypes, ORM operations and MariaDB storage |
| Quality Assurance | Automated tests, manual validation and CI workflows |

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.14+ | Backend services and financial business logic |
| Frappe Framework v16 | Application framework, authentication, ORM and permissions |
| MariaDB | Relational database |
| JavaScript | Dashboard logic and API communication |
| HTML5 | Application interface structure |
| CSS3 | Responsive layouts and theme styling |
| Python Decimal | Precision-aware financial calculations |
| unittest | Automated backend testing |
| Git and GitHub | Version control and source management |
| GitHub Actions | Continuous integration and quality checks |
| Redis | Framework caching and background service infrastructure |
| Linux / WSL | Local development environment |

## Database Design

The application uses six financial DocTypes with linked master records.

```mermaid
erDiagram
    INCOME_CATEGORY ||--o{ INCOME_ENTRY : classifies
    EXPENSE_CATEGORY ||--o{ EXPENSE_ENTRY : classifies
    PAYMENT_METHOD o|--o{ INCOME_ENTRY : supports
    PAYMENT_METHOD o|--o{ EXPENSE_ENTRY : supports
    PARTY o|--o{ INCOME_ENTRY : associates
    PARTY o|--o{ EXPENSE_ENTRY : associates

    INCOME_CATEGORY {
        string category_name
        text description
    }

    EXPENSE_CATEGORY {
        string category_name
        text description
    }

    PAYMENT_METHOD {
        string payment_method_name
        text description
    }

    PARTY {
        string party_name
        string party_type
    }

    INCOME_ENTRY {
        string name PK
        date income_date
        string income_category FK
        string payment_method FK
        string party FK
        decimal amount
        string status
        string reference_no
        string created_by_user
    }

    EXPENSE_ENTRY {
        string name PK
        date expense_date
        string expense_category FK
        string payment_method FK
        string party FK
        decimal amount
        string status
        string reference_no
        string created_by_user
    }
```

This diagram represents the principal application relationships rather than every framework-managed database field.

## Transaction Lifecycle

### Income Transaction

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Draft: Authorized update
    Draft --> Received: Manager settlement
    Draft --> Cancelled: Manager cancellation
    Received --> [*]
    Cancelled --> [*]
```

### Expense Transaction

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Draft: Authorized update
    Draft --> Paid: Manager settlement
    Draft --> Cancelled: Manager cancellation
    Paid --> [*]
    Cancelled --> [*]
```

### Lifecycle Rules

- New transactions must begin in Draft status.
- Draft transactions may be updated by authorized users.
- Settlement requires a valid payment method.
- Settlement and cancellation require authorized managerial access.
- Finalized transactions cannot be reopened or edited through the implemented lifecycle.
- Deletion is restricted to permitted draft transactions.
- Original creator information is protected against modification.

These are application-level transaction statuses, not a complete accounting posting or reversal system.

## REST API Reference

All application endpoints use Frappe's authenticated method interface:

```text
/api/method/expense_tracker.<module>.<method>
```

### Available Endpoints

| HTTP | Module | Method |
|---|---|---|
| GET | reporting_api | get_financial_summary |
| GET | master_data_api | get_master_options |
| GET | transaction_api | get_transactions |
| GET | transaction_detail_api | get_transaction_details |
| GET | transaction_history_api | get_transaction_history |
| POST | transaction_write_api | create_transaction |
| POST | transaction_write_api | update_transaction |
| POST | transaction_action_api | change_transaction_status |

### Request Parameters

| Method | Required | Optional |
|---|---|---|
| get_financial_summary | from_date, to_date | income_category, expense_category |
| get_master_options | master_type | search, start, page_size |
| get_transactions | transaction_type | search, from_date, to_date, category, status, start, page_size |
| get_transaction_details | transaction_type, name | None |
| get_transaction_history | transaction_type, name | start, page_size |
| create_transaction | transaction_type, payload | None |
| update_transaction | transaction_type, name, expected_modified, payload | None |
| change_transaction_status | transaction_type, name, expected_modified, action | None |

### Financial Summary Request

```http
GET /api/method/expense_tracker.reporting_api.get_financial_summary?from_date=2026-12-01&to_date=2026-12-31
```

Example using an authorized Frappe API account:

```bash
curl --get \
  "$BASE_URL/api/method/expense_tracker.reporting_api.get_financial_summary" \
  --header "Authorization: token $API_KEY:$API_SECRET" \
  --data-urlencode "from_date=2026-12-01" \
  --data-urlencode "to_date=2026-12-31"
```

The variables represent credentials configured by the API consumer. Never commit real credentials to the repository.

### Illustrative Financial Summary

```json
{
  "message": {
    "from_date": "2026-12-01",
    "to_date": "2026-12-31",
    "total_income": "50000.00",
    "total_expense": "30000.00",
    "net_cash_flow": "20000.00",
    "income_count": 5,
    "expense_count": 8
  }
}
```

This is an abbreviated synthetic example, not an actual production response. The reporting API also provides monthly aggregation and additional response information.

### Pagination Defaults

| Endpoint | Starting Offset | Default Page Size |
|---|---:|---:|
| Transaction listing | 0 | 20 |
| Transaction history | 0 | 20 |
| Master data options | 0 | 50 |

## Role-Based Access Control

The application defines three dedicated financial roles.

| Operation | Manager | User | Viewer |
|---|:---:|:---:|:---:|
| View financial transactions | Yes | Yes | Yes |
| Access financial reports | Yes | Yes | Yes |
| View master records | Yes | Yes | Yes |
| Create draft transactions | Yes | Yes | No |
| Update permitted drafts | Yes | Yes | No |
| Settle transactions | Yes | No | No |
| Cancel draft transactions | Yes | No | No |
| Delete permitted drafts | Yes | No | No |
| Maintain master records | Yes | No | No |

Application roles:

- Expense Tracker Manager
- Expense Tracker User
- Expense Tracker Viewer

The existing System Manager role is also supported.

The matrix represents the configured application roles. Effective permissions remain subject to Frappe's authorization model and additional assigned roles.

## Security and Data Integrity

### Authentication and Authorization

- Authenticated access to protected financial endpoints.
- Explicit permission checks for supported operations.
- Field-level access filtering.
- Permission-aware document retrieval.
- Manager-only settlement and cancellation.
- Restricted access to transaction history.

### Financial Validation

- Required transaction dates and categories.
- Positive and finite monetary amounts.
- Supported transaction status validation.
- Payment method requirements for settlement.
- Protected transaction creator information.
- Controlled transaction state transitions.
- Restricted write payload fields.

### Concurrent Update Protection

Supported update and status-change endpoints require the expected document modification timestamp.

```mermaid
flowchart TD
    A[Receive Update Request] --> B[Check Permissions]
    B --> C[Acquire Database Row Lock]
    C --> D{Expected Revision Matches?}
    D -->|No| E[Reject Stale Request]
    D -->|Yes| F[Validate Transaction State and Payload]
    F --> G[Save Through Document Validation]
    G --> H[Return Updated Transaction]
```

This mechanism is designed to prevent stale requests from silently overwriting newer transaction changes through the supported APIs.

### Repository Security

Sensitive configuration files, credentials, database backups and private site data are excluded through repository ignore rules.

The repository is intended to contain application source code rather than live financial records.

These controls do not constitute a formal security certification or independent security audit.

## Financial Reporting

The reporting engine calculates financial activity using settled transactions.

| Metric | Calculation |
|---|---|
| Total Income | Sum of Received income transactions |
| Total Expenses | Sum of Paid expense transactions |
| Net Cash Flow | Total Income minus Total Expenses |
| Income Count | Number of included income transactions |
| Expense Count | Number of included expense transactions |
| Monthly Summary | Aggregated financial activity by calendar month |

Draft and cancelled transactions are excluded from settled financial summaries.

The reporting implementation supports inclusive date ranges, optional category filters and decimal-based financial calculations.

Net cash flow represents the difference between recorded settled income and expenses. It should not be interpreted as audited accounting profit.

## Project Structure

```text
expense-income-tracker-mini-erp/
├── .github/
│   └── workflows/
│       ├── ci.yml
│       └── linter.yml
├── expense_tracker/
│   ├── expense_tracker/
│   │   ├── doctype/
│   │   │   ├── income_entry/
│   │   │   ├── expense_entry/
│   │   │   ├── income_category/
│   │   │   ├── expense_category/
│   │   │   ├── payment_method/
│   │   │   └── party/
│   │   ├── page/
│   │   │   └── financial_dashboard/
│   │   └── workspace/
│   ├── fixtures/
│   │   └── role.json
│   ├── public/
│   │   └── finance/
│   │       ├── css/
│   │       └── js/
│   │           ├── components/
│   │           └── modules/
│   ├── www/
│   │   ├── finance.html
│   │   └── finance.py
│   ├── field_permissions.py
│   ├── master_data_api.py
│   ├── reporting_api.py
│   ├── reporting_engine.py
│   ├── role_policy.py
│   ├── role_setup.py
│   ├── transaction_api.py
│   ├── transaction_action_api.py
│   ├── transaction_detail_api.py
│   ├── transaction_history_api.py
│   ├── transaction_validation.py
│   ├── transaction_write_api.py
│   ├── test_reporting_api.py
│   ├── test_reporting_engine.py
│   ├── test_role_policy.py
│   ├── test_transaction_validation.py
│   └── hooks.py
├── .gitignore
├── .pre-commit-config.yaml
├── LICENSE
├── pyproject.toml
└── README.md
```

The structure highlights the principal application components. Framework-generated support files are omitted for readability.

## Testing and Quality Assurance

### Automated Testing

Latest recorded local development results:

| Test Suite | Passed Tests |
|---|---:|
| Financial Reporting API | 22 |
| Financial Reporting Engine | 18 |
| Transaction Validation | 18 |
| Role Authorization Policy | 12 |
| **Total** | **70** |

Test scenarios include:

- Financial calculation accuracy and decimal precision.
- Date range validation and inclusive boundaries.
- Monthly financial aggregation.
- Empty datasets and negative net cash flow.
- Unauthorized reporting access.
- Restricted financial field access.
- Invalid transaction amounts and statuses.
- Creator information protection.
- Finalized transaction modification restrictions.
- Role-based settlement and cancellation authorization.

### Manual Validation

A separate local development record contains 585 successful manual validation checks covering application behavior and backend validation.

These checks include real-user permission scenarios and transaction operations in a controlled development environment.

They are not presented as 585 unique automated test cases or as a code coverage percentage.

### Continuous Integration

GitHub Actions is configured to run server-side tests using Python, Frappe v16, MariaDB and Redis.

The repository also includes workflows for:

- Pre-commit linting.
- Semgrep static analysis.
- Dependency vulnerability checks.

The main-branch CI trigger has been verified. Cloud test execution results remain subject to verification in GitHub Actions.

[View GitHub Actions](https://github.com/Anishakarki0/expense-income-tracker-mini-erp/actions)

## Installation

### Prerequisites

- A compatible Frappe Framework v16 Bench environment.
- Python 3.14 or later, compatible with the selected framework version.
- MariaDB and Redis.
- Node.js and Yarn versions supported by Frappe v16.
- Git and a supported Linux development environment.

### Install the Application

From an existing compatible Frappe Bench:

```bash
cd ~/frappe-bench

bench get-app https://github.com/Anishakarki0/expense-income-tracker-mini-erp.git

bench new-site expense.localhost

bench --site expense.localhost install-app expense_tracker

bench --site expense.localhost migrate

bench build --app expense_tracker
```

Use a new development site rather than an existing production site.

### Start the Development Environment

```bash
bench start
```

After configuring local hostname resolution and authenticating, open:

```text
http://expense.localhost:8000/finance
```

Assign appropriate application roles to authorized users and configure the site's default currency before using financial reporting.

### Run Automated Tests

On a dedicated development or test site:

```bash
bench --site expense.localhost set-config allow_tests true

bench --site expense.localhost run-tests --app expense_tracker
```

Do not run development tests against a live financial database.

The installation instructions describe the intended setup process. A complete independent fresh-install verification is still pending.

## Development Roadmap

### Implemented

- [x] Financial DocTypes and master data models
- [x] Transaction validation and lifecycle rules
- [x] Financial reporting engine
- [x] Permission-aware REST APIs
- [x] Custom financial dashboard
- [x] Responsive light and dark themes
- [x] Role-based and field-level authorization
- [x] Transaction history retrieval
- [x] Concurrent update protection
- [x] Automated backend test suites
- [x] GitHub source publication
- [x] Main-branch CI configuration

### Planned and Under Development

- [ ] Custom income and expense transaction interfaces
- [ ] Custom master data management screens
- [ ] Expanded automated transaction API integration tests
- [ ] Complete browser and mobile workflow validation
- [ ] Independent fresh-install verification
- [ ] Budget management
- [ ] Additional financial analytics and export capabilities
- [ ] Production deployment and operational documentation

## Current Limitations

This project is under active development.

The application currently focuses on income and expense tracking rather than a complete double-entry accounting system.

Production readiness, independent security assessment, comprehensive browser testing and cloud CI success have not yet been established.

## Author

**Anisha Karki**

Software Developer | Python | Frappe Framework | ERPNext | Backend Engineering

This independent portfolio project demonstrates practical experience in full-stack application development, financial business logic, REST API design, database modeling, authorization and automated testing.

- GitHub: [Anishakarki0](https://github.com/Anishakarki0)
- LinkedIn: [Anisha Karki](https://www.linkedin.com/in/anisha-karki-5172ba3b4/)

## License

This project is distributed under the MIT License.

See [LICENSE](LICENSE) for details.

---

Developed and maintained by **Anisha Karki**.
