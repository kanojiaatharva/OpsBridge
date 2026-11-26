# OpsBridge frontend

React, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query, Recharts and Lucide build the operations dashboard.

## Run locally

Start the backend first (see the root [README](../README.md)), then:

```powershell
cd frontend
npm install
npm run dev
```

Open the Vite URL printed in the terminal. The default API base is `http://127.0.0.1:8000/api/v1`; set `VITE_API_BASE_URL` to override it.

Demo sign-in: `operator` / `operator`. The `viewer` / `viewer` account can inspect data but is not authorised for operator decisions.

## Validate

```powershell
npm test
npm run build
```

All business calculations and action authorization remain on the backend. The browser only submits investigation and action requests, renders returned evidence and displays server-recorded state.
