# SecureOps dashboard

Local React and TypeScript workspace for the authenticated FastAPI incident API. Start the backend using the root README and create an admin, analyst or viewer with the CLI.

Requires Node.js 22.12+.

```sh
npm install
npm run dev
```

Open http://127.0.0.1:5173. Vite proxies /api to the local API on port 8000. The token stays in React memory and is discarded on sign-out or page reload. Backend authorization remains authoritative. Users can filter and paginate incidents, read audit history, and, where authorized, create, assign and transition incidents. Assignment currently uses a known numeric user ID.

```sh
npm run build
npm audit --audit-level=high
```

This is a local development/demo interface. Production same-origin serving, TLS, a committed dependency lockfile and browser end-to-end tests are follow-up work. Do not expose the Vite server publicly.
