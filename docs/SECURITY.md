# RAINCAST — Security Practices & Audit Checklist

## Implemented Controls

1. **No Secrets in Frontend**: All API tokens, keys, and DB URLs exist exclusively in backend environment variables. Only public `VITE_*` URLs are exposed to Vite.
2. **Secret Scrubbing in Logs**: `SecretScrubbingFilter` in `backend/app/core/logging.py` redacts Bearer tokens, API keys, and token query strings before log emission.
3. **CORS Allowlist**: Explicit `CORS_ORIGINS` list (no wildcard `*` with credentials).
4. **Rate Limiting**: Per-client sliding-window rate limiter (`RateLimitMiddleware`, default `120 req/min`, returns HTTP 429 with `Retry-After: 60`).
5. **Defensive Security Headers**: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`.
6. **SQL Injection Prevention**: Strict SQLAlchemy 2.0 ORM parameterized queries throughout.
7. **Input Validation**: Pydantic v2 range validation on coordinates, weather variables, query lengths, pagination limits, and ML inputs.
8. **Safe Error Handling**: Unhandled exceptions return generic JSON messages without leaking tracebacks or environment values.
9. **Environment Hygiene**: `.env` is ignored in `.gitignore`; only `.env.example` with blank placeholders is tracked.
10. **Non-Commercial / Attribution Compliance**: Open-Meteo CC BY 4.0, RainViewer public tier (`z<=7`), CARTO/OSM tile usage policy, and IMD setup requirements are visibly documented.

## Security Checklist Before Public Deployment
- Replace default PostgreSQL password in `.env`.
- Restrict `CORS_ORIGINS` to your exact HTTPS domain.
- Put a TLS reverse proxy (Nginx/Caddy/Cloudflare) in front of the app and set `TRUST_PROXY_HEADERS=true` only behind a trusted proxy.
- Run `pip-audit` (Python) and `npm.cmd audit` (Node) periodically.
- Never enable `APP_DEBUG=true` in production.
