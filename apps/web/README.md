# AgentDesk Web

Next.js + React + TypeScript console for AgentDesk. See the
[root README](../../README.md) for architecture, quickstart and deployment.

```bash
npm ci
npm run dev        # http://localhost:3000 (expects API on :8000)
npm run lint && npm run typecheck && npm test && npm run build
```

Set `NEXT_PUBLIC_API_URL` to point at a deployed API (see `.env.example`).
