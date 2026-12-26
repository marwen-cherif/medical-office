# Project Rules

## Git & Version Control (Public Repository Security)

- **Zero Sensitive Data Exposure**: Because this repository is **public**, absolutely NO sensitive data (private keys, certificates, credentials, personal data, local settings) must ever be committed.
- **Proactive Gitignore Analysis**: For any new file generated or introduced during a build, task, or integration, the agent must proactively analyze if it contains local configuration, build-specific outputs, or potentially sensitive credentials, and add it to `.gitignore` if necessary.
- **Ignore Tauri Sidecar Executables (`apps/web/src-tauri/binaries/crm-*`)**: Ensure target-specific built binaries/sidecars copied by build scripts (like `crm-server-*` and `crm-tray-*`) are ignored in `.gitignore`, as they are dynamic compiled artifacts.

## Versioning & Releases

- **Single Source of Truth**: The app version is the `version` field of `apps/web/package.json`, strictly `MAJOR.MINOR.PATCH` (e.g. `1.4.6`). Never add a suffix: the build appends the commit count itself (`1.4.6-70`).
- **Never Edit Other Version Fields**: `apps/web/src-tauri/tauri.conf.json` and `apps/api/crm/_build_info.py` are rewritten by `scripts/generate-build-info.js`. The `1.0.0` in `apps/api/crm/version.py`, `apps/api/package.json`, `apps/web/package-lock.json` and `Cargo.toml` is a placeholder and must stay as is.
- **When to Bump**: Once per release, not once per change. Bump in the branch that brings an app change to `main`, and only if the current version is already published (`gh release list`). If it is not published yet, keep it. Do not bump for changes limited to docs, specs, tests or CI.
- **Which Number**: `PATCH` for fixes, `MINOR` for new features (reset `PATCH` to 0). `MAJOR` only when the user asks for it. The version must always increase, otherwise installed apps ignore the update. State the old and new version in your summary.
- **Pending Draft**: If the current version exists as a draft release, merging again makes the release workflow fail. Ask the user whether to delete the draft or bump. Drafts are only visible to accounts with write access: if you cannot tell, ask.
- **Releases Belong to the User**: Merging into `main` builds a draft, and publishing it creates the `v<version>` tag. Agents must never push a `v*` tag, nor publish or delete a release or draft, unless the user explicitly asks. Full procedure: `README.md`, "Publishing a Version".

## Design & UI/UX Standards (Commandes Empreintes Style Standard)

- **Layout & Header Standard**: Every major screen must use a consistent container layout (`max-w-7xl mx-auto p-6 space-y-6`), a prominent page title (`text-2xl font-bold tracking-tight text-ink`), a descriptive subtitle (`text-sm text-muted`), and top-right primary call-to-action buttons (`bg-navy hover:bg-navy/90 text-white`).
- **Tabbed System Navigation (`Tabs`)**: Use Radix `Tabs` (`TabsList`, `TabsTrigger` with Lucide icons) to logically partition complex views (e.g. main list/table in tab 1, statistics/evaluation/analytics in tab 2).
- **Side Drawers (`Sheet`) over Modals**: Forms for creation, editing, retouches, or details MUST use right-sliding Drawers (`Sheet`, `SheetContent`, `SheetHeader`, `SheetBody`, `SheetFooter`) instead of centered modal dialogs.
- **KPI Summary Grid**: Key metrics must be highlighted at the top using 4-column card grids (`Card`, `CardContent`) with large numbers, clear labels, and subtle color-coded icon badges (`bg-*-50 text-*-600`).
- **Filter & Search Bar**: Lists and tables must feature an integrated filter bar with search inputs (`Search` icon), dropdown Select filters, date range filters, and a reset button.
- **Data Tables & Status Badges**: Tables must use clean uppercase headers (`bg-bg/60 text-xs text-muted uppercase`), semantic status badges with HSL/tailored colors, and contextual dropdown action menus (`DropdownMenu`).
- **Design System DatePicker Standard**: All date input fields across drawers, forms, and dialogs MUST use the project's design system `DatePicker` component (`@/components/common/DatePicker`) instead of native `<input type="date">` elements.


## Naming Conventions & Code Style

- **Strict English for Code & Implementation**: All implemented code (source files, functions, variables, TypeScript properties, React components, FastAPI endpoints, database schemas/columns, unit tests, code comments) MUST be written strictly in English (e.g. `contact_firstname`, `appointment_status`, `invoice_amount`). Opportunistic refactoring of legacy French variable names should be performed when extending features. Never rename or drop an existing database table or column: it holds the client's data (see `CLAUDE.md`, "Data preservation across releases").
- **French for Specifications & Communication**: All OpenSpec artifacts (`proposal.md`, `design.md`, `specs/*.md`, `tasks.md`, `walkthrough.md`), general markdown documentation, and discussions with the user MUST be conducted strictly in **French** (retaining standard OpenSpec normative keywords like SHALL, WHEN, THEN in English).

## Business Rules & Prosthetic Workflow Standards (Commandes Empreintes)

- **Laboratoire Link Navigation**: Across all prosthetic order tables and patient files (e.g. `EmpreintesTab`), the laboratory / provider name MUST be rendered as an active clickable link navigating to the provider detail screen (`/prestataires/:id`).
- **Complete Order Advancement History Tracking**: Prosthetic orders history MUST track and visually display all progress steps and state transitions of the order lifecycle (impression date, intermediate try-in stages like armature/biscuit, retouch/lab resubmission dates and reasons, actual lab delivery date, and final patient fitting date).



