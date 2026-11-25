# Frontend starter notes

Recommended stack: React + TypeScript + Vite + Tailwind CSS.

Suggested screens:

```text
src/
├── app/                 # router, providers
├── components/          # shared UI components
├── features/
│   ├── overview/
│   ├── exceptions/
│   ├── investigations/
│   ├── actions/
│   └── audit/
├── lib/                 # typed API client
└── types/               # API response types
```

Build the screens in this order: Overview → Exceptions → Investigation/Evidence → Action Approval → Audit Trail. Keep all API calls in a typed client module; do not place business calculations or approval rules in the browser.
