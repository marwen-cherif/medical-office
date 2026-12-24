# Project Rules

## Git & Version Control (Public Repository Security)

- **Zero Sensitive Data Exposure**: Because this repository is **public**, absolutely NO sensitive data (private keys, certificates, credentials, personal data, local settings) must ever be committed.
- **Proactive Gitignore Analysis**: For any new file generated or introduced during a build, task, or integration, the agent must proactively analyze if it contains local configuration, build-specific outputs, or potentially sensitive credentials, and add it to `.gitignore` if necessary.
- **Ignore Tauri Sidecar Executables (`apps/web/src-tauri/binaries/crm-*`)**: Ensure target-specific built binaries/sidecars copied by build scripts (like `crm-server-*` and `crm-tray-*`) are ignored in `.gitignore`, as they are dynamic compiled artifacts.

## Design & UI/UX Standards (Commandes Empreintes Style Standard)

- **Layout & Header Standard**: Every major screen must use a consistent container layout (`max-w-7xl mx-auto p-6 space-y-6`), a prominent page title (`text-2xl font-bold tracking-tight text-ink`), a descriptive subtitle (`text-sm text-muted`), and top-right primary call-to-action buttons (`bg-navy hover:bg-navy/90 text-white`).
- **Tabbed System Navigation (`Tabs`)**: Use Radix `Tabs` (`TabsList`, `TabsTrigger` with Lucide icons) to logically partition complex views (e.g. main list/table in tab 1, statistics/evaluation/analytics in tab 2).
- **Side Drawers (`Sheet`) over Modals**: Forms for creation, editing, retouches, or details MUST use right-sliding Drawers (`Sheet`, `SheetContent`, `SheetHeader`, `SheetBody`, `SheetFooter`) instead of centered modal dialogs.
- **KPI Summary Grid**: Key metrics must be highlighted at the top using 4-column card grids (`Card`, `CardContent`) with large numbers, clear labels, and subtle color-coded icon badges (`bg-*-50 text-*-600`).
- **Filter & Search Bar**: Lists and tables must feature an integrated filter bar with search inputs (`Search` icon), dropdown Select filters, date range filters, and a reset button.
- **Data Tables & Status Badges**: Tables must use clean uppercase headers (`bg-bg/60 text-xs text-muted uppercase`), semantic status badges with HSL/tailored colors, and contextual dropdown action menus (`DropdownMenu`).
- **Design System DatePicker Standard**: All date input fields across drawers, forms, and dialogs MUST use the project's design system `DatePicker` component (`@/components/common/DatePicker`) instead of native `<input type="date">` elements.


## Naming Conventions & Code Style

- **Strict English for Code & Implementation**: All implemented code (source files, functions, variables, TypeScript properties, React components, FastAPI endpoints, database schemas/columns, unit tests, code comments) MUST be written strictly in English (e.g. `contact_firstname`, `appointment_status`, `invoice_amount`). Opportunistic refactoring of legacy French variable/column names should be performed when extending features, preserving existing DB data.
- **French for Specifications & Communication**: All OpenSpec artifacts (`proposal.md`, `design.md`, `specs/*.md`, `tasks.md`, `walkthrough.md`), general markdown documentation, and discussions with the user MUST be conducted strictly in **French** (retaining standard OpenSpec normative keywords like SHALL, WHEN, THEN in English).

## Business Rules & Prosthetic Workflow Standards (Commandes Empreintes)

- **Laboratoire Link Navigation**: Across all prosthetic order tables and patient files (e.g. `EmpreintesTab`), the laboratory / provider name MUST be rendered as an active clickable link navigating to the provider detail screen (`/prestataires/:id`).
- **Complete Order Advancement History Tracking**: Prosthetic orders history MUST track and visually display all progress steps and state transitions of the order lifecycle (impression date, intermediate try-in stages like armature/biscuit, retouch/lab resubmission dates and reasons, actual lab delivery date, and final patient fitting date).



