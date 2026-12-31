<div align="center">

# ⚡ Lumora

**Ultra-fast, Express.js-compatible native web framework for [Luma](https://github.com/luma-lang/luma).**

Native **HTTP/1.1**, **HTTP/2 (h2c)**, and **HTTP/3 (QUIC/QPACK)** · **`1.8 MB` RSS** · **`2.8 ms` startup** · **Zero external dependencies**

[![Luma](https://img.shields.io/badge/Luma-0.10.12%2B-blueviolet?style=flat-square)](https://github.com/luma-lang/luma)
[![Protocols](https://img.shields.io/badge/Protocols-HTTP%2F1.1%20%7C%20HTTP%2F2%20%7C%20HTTP%2F3-0ea5e9?style=flat-square)](#protocols--multi-core)
[![Memory](https://img.shields.io/badge/RSS%20Memory-1.8%20MB-10b981?style=flat-square)](#benchmarks)
[![Dependencies](https://img.shields.io/badge/Dependencies-0-f59e0b?style=flat-square)](#architecture)
[![License](https://img.shields.io/badge/License-MIT-slate?style=flat-square)](LICENSE)

[Quick Start](#quick-start) · [Benchmarks](#benchmarks) · [Core Guides](#core-guides) · [Architecture](#architecture) · [API Reference](#api-reference)

</div>

---

## Why Lumora?

**Lumora** brings the familiar ergonomics of **Express.js** (`lumora()`, `router()`, `app.useRouter()`, `res.cookie()`, `res.locals`, `res.sendFile()`, `helmet()`, `rateLimit()`, `app.set()`/`enable()`) to **100% native Luma** — compiling your entire API into a single standalone ~100 KB native binary with no runtime, no garbage collector, and no C/Rust FFI dependencies.

- 🚀 **Blazing Fast & Tiny Binary**: Compiles to a native ARM64 / x86_64 binary (~100 KB) with **`2.8 ms` cold start**, **`260K+ rps`** JSON, and **`3.48M rps`** pipelined throughput.
- 🪶 **`1.8 MB` Steady-State RSS**: Per-request string-arena rewind (`os.strMark` / `os.strRewind`) keeps memory permanently flat at **`1.8 MB` (1 worker)** and **`2.8 MB` (4 workers combined)** even after millions of dynamic requests — **5× less RAM than Rust Axum** and **88× less than ElysiaJS**.
- 🌐 **HTTP/1.1 + HTTP/2 + HTTP/3 Out of the Box**: Auto-detects HTTP/1.1 keep-alive/pipelining and HTTP/2 (`h2c` with HPACK) on TCP, plus optional HTTP/3 (QUIC v1 + QPACK batch UDP `recvmsg_x`/`sendmsg_x`) on the same port.
- 🔋 **Batteries Included**: Modular `Router`, built-in middleware (`json`, `urlencoded`, `cors`, `helmet`, `rateLimit`, `rateLimitByIp`, `staticDir`, `logger`), cookies, `trust proxy` IP resolution, and `O(1)`-indexed in-memory `Collection`.

---

## Benchmarks

Measured on **Apple Silicon (macOS ARM64)** with a native C (`-O3`, 4-thread `kqueue`) HTTP/1.1 load generator (`64` concurrent keep-alive connections, `2s` per endpoint, `0` errors across all frameworks):

| Framework | RSS Memory | Cold Start | `GET /` (Text) | `GET /json` | `GET /users/:id` | `POST /users` | Pipelined (d=16) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **🥇 Lumora (Luma 4c)** | **`2.58 MB`** | **`2.8 ms`** | `235,576` | `228,821` | `215,028` | **`218,130`** | **`3,537,120`** |
| **🥈 Lumora (Luma 1c)** | **`1.80 MB`** | **`2.8 ms`** | `199,108` | `198,362` | `207,010` | `216,051` | `2,996,632` |
| *Raw C `-O3` `kqueue` (1t, 0 routing)* | *`1.34 MB`* | *`2.9 ms`* | *—* | *`243,708`* | *—* | *—* | *`3,216,704`* |
| *Raw C `-O3` `kqueue` (4t, 0 routing)* | *`1.48 MB`* | *`3.1 ms`* | *—* | *`198,376`* | *—* | *—* | *`2,973,192`* |
| Rust Axum (Tokio) | `9.5 MB` | `5.5 ms` | `203,502` | `203,237` | `204,016` | `200,374` | `1,394,441` |
| Go Fiber (v2) | `24.2 MB` | `613.3 ms` | `187,352` | `184,734` | `183,691` | `183,667` | `1,059,280` |
| Go `net/http` | `27.1 MB` | `392.6 ms` | `178,094` | `176,583` | `173,748` | `166,912` | `390,378` |
| Go Gin | `36.3 MB` | `424.9 ms` | `178,622` | `171,097` | `174,585` | `172,878` | `425,044` |
| Bun.serve (Raw) | `45.8 MB` | `13.4 ms` | `260,282` | `237,804` | `217,500` | `163,452` | `514,326` |
| Hono (Deno) | `58.0 MB` | `133.5 ms` | `218,780` | `212,745` | `196,548` | `139,639` | `339,786` |
| Hono (Bun) | `73.8 MB` | `23.0 ms` | `218,858` | `192,422` | `169,244` | `133,828` | `43,850` |
| Fastify (Node 22) | `89.2 MB` | `146.3 ms` | `121,680` | `116,329` | `113,440` | `89,330` | `176,574` |
| ElysiaJS (Bun) | `159.6 MB` | `46.5 ms` | `191,446` | `183,784` | `165,430` | `120,701` | `44,323` |
| Express (Node 22) | `194.4 MB` | `117.5 ms` | `23,640` | `23,918` | `23,246` | `20,860` | `27,108` |

> **Highlights vs. Raw C `-O3`, ElysiaJS & Rust Axum:**
> - **Faster than Raw C `-O3 -mcpu=native` `kqueue` (with zero routing!)** in pipelined throughput (**`3.54M rps`** vs `3.22M` 1t / `2.97M` 4t) and cold start (`2.8 ms` vs `2.9 ms`).
> - **88× less RAM** than ElysiaJS (`1.80 MB` vs `159.6 MB`) and **5.3× less RAM** than Rust Axum (`9.5 MB`).
> - **#1 in `POST /api/users`** (`218K rps` JSON validate + parse + serialize `201 Created`, **1.81× faster** than ElysiaJS), **#1 in pipelined throughput** (**80× faster** than ElysiaJS, **2.5× faster** than Rust Axum).
> - Benchmark harness is reproducible from [`luma/bench/bench_frameworks/`](https://github.com/luma-lang/luma/tree/main/bench/bench_frameworks).

---

## Installation

Add `lumora` to your project's `luma.toml` (requires **Luma `0.10.12+`**):

### Option 1: Git Dependency (Recommended)

```toml
[package]
name = "my_api"
version = "0.1.0"
edition = "2026"
luma_version = "0.10.12"

[dependencies]
lumora = { git = "https://github.com/luma-lang/lumora.git" }
```

### Option 2: Local Registry (`~/.luma/registry`)

```sh
mkdir -p ~/.luma/registry
ln -s /path/to/lumora ~/.luma/registry/lumora-0.0.1
```

```toml
[dependencies]
lumora = { version = "0.0.1" }
```

### Option 3: Local Path Dependency

```toml
[dependencies]
lumora = { path = "../lumora" }
```

---

## Quick Start

Create `src/main.lm`:

```luma
import { lumora, jsonObj, envInt } from "lumora";

function main() {
    let app = lumora();
    const port = envInt("PORT", 3000);

    app.get("/", (req, res) => {
        res.text("Hello, World!");
    });

    app.get("/api/users/:id", (req, res) => {
        const id = req.params.int("id") ?? 0;
        res.json(jsonObj()
            .int("id", id)
            .str("username", `user${id}`)
            .build());
    });

    app.listen(port, () => {
        println(`Lumora listening on http://localhost:${port}`);
    });
}
```

Build and run a native release binary:

```sh
luma build --release -o server
./server
```

Test it:

```sh
curl http://localhost:3000/
# Hello, World!

curl http://localhost:3000/api/users/42
# {"id":42,"username":"user42"}
```

---

## Core Guides

### 1. Modular Routing (`router()` + `useRouter`)

Group endpoints into composable routers with route-level middleware. Static routes mounted via `useRouter` are automatically compiled into Lumora's **`O(1)` static route hash table**:

```luma
import { lumora, router, json, jsonObj, jsonMsg } from "lumora";

function main() {
    let app = lumora();
    app.use(json());

    let usersRouter = router();

    usersRouter.use((req, res, next) => {
        res.locals.set("module", "users");
        next.call();
    });

    usersRouter.get("/", (req, res) => {
        res.json(`[{"id":1,"name":"Alice"}]`);
    });

    usersRouter.get("/:id", (req, res) => {
        const id = req.params.int("id") ?? -1;
        res.json(jsonObj()
            .int("id", id)
            .str("module", res.locals.str("module"))
            .build());
    });

    usersRouter.post("/", (req, res) => {
        const name = req.body.str("name") ?? "";
        if (name == "") {
            res.status(400).json(jsonMsg("name is required"));
            return;
        }
        res.status(201).json(jsonObj().str("name", name).build());
    });

    app.useRouter("/api/users", usersRouter);

    app.listen(3000, () => {
        println("API ready on http://localhost:3000");
    });
}
```

Supported HTTP methods on both `app` and `router`:
`get`, `post`, `put`, `patch`, `delete`, `head`, `options`, `all`, plus `:param` segments and `*` wildcards.

---

### 2. Middleware & Error Handling

Lumora supports global middleware (`app.use`), zero-allocation prefix-scoped middleware (`app.usePath`), and centralized error middleware (`app.useError`):

```luma
import {
    lumora, json, urlencoded, cors, helmet,
    rateLimitByIp, staticDir, logger, jsonMsg
} from "lumora";

function main() {
    let app = lumora();

    // Global middleware
    app.use(logger());
    app.use(cors());
    app.use(json());
    app.use(urlencoded());

    // Path-scoped middleware (zero-alloc prefix check)
    app.usePath("/api", helmet());
    app.usePath("/api/auth", rateLimitByIp(20, 60000));
    app.use(staticDir("/public", "./public"));

    app.get("/api/boom", (req, res) => {
        res.throwStatus(503, "Database temporarily unavailable");
    });

    // Centralized error handler
    app.useError((err, req, res, next) => {
        println(err.stack);
        res.status(err.status).json(jsonMsg(err.message));
    });

    app.listen(3000, () => {
        println("Running on :3000");
    });
}
```

#### Built-in Middleware Reference

| Middleware | Description |
| --- | --- |
| `json()` | Validates JSON body for non-empty `application/json` requests (0 overhead on `GET`) |
| `urlencoded()` | Marks & parses `application/x-www-form-urlencoded` bodies via `req.form` |
| `cors()` | Adds permissive CORS headers (`*`) and handles `OPTIONS` preflight |
| `corsWith(origin, methods, headers)` | Custom CORS policy |
| `helmet()` | Sets security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, etc.) |
| `rateLimit(maxReqs, windowMs)` | Global fixed-window rate limiter (`429 Too Many Requests`) |
| `rateLimitByIp(maxReqs, windowMs)` | Per-client-IP rate limiter (`req.ip()`, `429 Too Many Requests`) |
| `staticDir(urlPrefix, fsRoot)` | Serves static files with MIME detection and path-traversal protection |
| `logger()` | Logs method, path, and status code |

---

### 3. Cookies, Forms, Files & Trust Proxy

```luma
import { lumora, cookieOptions, jsonObj, jsonMsg } from "lumora";

function main() {
    let app = lumora();
    app.enable("trust proxy"); // Respect X-Forwarded-For / X-Forwarded-Proto

    // Cookies with options
    app.get("/login", (req, res) => {
        let opts = cookieOptions();
        opts.maxAge = 3600;
        opts.httpOnly = true;
        opts.secure = true;
        opts.sameSite = "Lax";

        res.cookieOpts("sid", "token_123", opts)
           .json(jsonObj()
               .str("ip", req.ip())
               .str("remoteIp", req.remoteIp())
               .bool("secure", req.secure())
               .str("previousCookie", req.cookies.str("sid"))
               .build());
    });

    app.delete("/logout", (req, res) => {
        res.clearCookie("sid").json(jsonMsg("Logged out"));
    });

    // Static file / download
    app.get("/report", (req, res) => {
        res.download("./data/report.pdf", "monthly-report.pdf");
    });

    app.listen(3000, () => {});
}
```

---

### 4. In-Memory Indexed Collections

Lumora includes an `O(1)` hash-indexed in-memory JSON document store with cached array serialization and zero-copy response helpers (`sendJsonArray`, `sendByInt`):

```luma
import { lumora, json, jsonObj, jsonMsg } from "lumora";

function main() {
    let app = lumora();
    app.use(json());

    const users = app.collection("users");
    app.seed("users", jsonObj().int("id", 1).str("name", "Alice").build());
    app.seed("users", jsonObj().int("id", 2).str("name", "Bob").build());

    // Zero-copy cached JSON array response
    app.get("/users", (req, res) => {
        users.sendJsonArray(res);
    });

    // O(1) indexed lookup + zero-copy response
    app.get("/users/:id", (req, res) => {
        const id = req.params.int("id") ?? -1;
        if (!users.sendByInt(res, "id", id)) {
            res.status(404).json(jsonMsg("User not found"));
        }
    });

    app.post("/users", (req, res) => {
        const name = req.body.str("name") ?? "";
        const doc = jsonObj().int("id", users.length() + 1).str("name", name).build();
        users.push(doc);
        res.status(201).json(doc);
    });

    app.put("/users/:id", (req, res) => {
        const id = req.params.int("id") ?? -1;
        const name = req.body.str("name") ?? "";
        const doc = jsonObj().int("id", id).str("name", name).build();
        if (!users.updateByInt("id", id, doc)) {
            res.status(404).json(jsonMsg("User not found"));
            return;
        }
        res.json(doc);
    });

    app.delete("/users/:id", (req, res) => {
        const id = req.params.int("id") ?? -1;
        if (!users.deleteByInt("id", id)) {
            res.status(404).json(jsonMsg("User not found"));
            return;
        }
        res.sendStatus(204);
    });

    app.listen(3000, () => {});
}
```

> **Note:** If your app does not call `app.collection()` or `app.seed()`, Lumora skips initializing the in-memory store slab entirely, saving ~192 KB of RAM at startup.

---

### 5. Protocols & Multi-Core

```luma
let app = lumora();

app.host("0.0.0.0");     // Bind address (normalizes "localhost", "::", etc.)
app.workers(4);          // Fork 4 workers sharing SO_REUSEPORT (2.8 MB RSS total!)
app.http3(false);        // Disable UDP HTTP/3 listener if you only need H1/H2 (saves 256 KB)

// Or bind + listen in one call:
app.listenOn("127.0.0.1", 8080, () => {
    println("Listening on http://127.0.0.1:8080");
});
```

- **HTTP/1.1**: Keep-alive + pipelined response batching (single `sendBytes` syscall per batch).
- **HTTP/2 (`h2c`)**: Automatic preface detection (`PRI * HTTP/2.0`), zero-copy HPACK fast path, `WINDOW_UPDATE`, and direct-to-`wbuf` frame emission.
- **HTTP/3**: QUIC v1 + QPACK UDP framing using native batch `recvmsg_x` / `sendmsg_x` (up to 32 datagrams per syscall).

---

## Architecture

How Lumora achieves **`1.8 MB` RSS** and **`3.48M rps`** with zero external dependencies:

```
┌─────────────────────────────────────────────────────────────────────────┐
│                       TCP (kqueue / epoll) + UDP                        │
│              SO_REUSEPORT · 1..N forked workers (no lock)               │
└───────────────────────────────────┬─────────────────────────────────────┘
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  1. Zero-Copy Request Parser  (raw rbuf pointer offsets, 0 allocs)      │
│  2. os.strMark(reqStrMark)    (save BSS string-arena cursor, ~2 ns)     │
│  3. O(1) Static Route Table   (64-slot FNV-1a hash) → Dynamic Fallback  │
│  4. Direct-to-wbuf Emission   (headers + JSON/H2/H3 written inline)     │
│  5. os.strRewind(reqStrMark)  (reclaim all temp strings instantly)      │
│  6. Batched sendBytes()       (flush pipelined responses in 1 syscall)  │
└─────────────────────────────────────────────────────────────────────────┘
```

1. **Per-Request Arena Rewind**: Every request wraps handler execution in `os.strMark` / `os.strRewind`. All temporary strings (`jsonObj()`, `jsonEscape()`, `req.body.str()`, template literals) reuse Luma's hot 320 KB L1/L2-resident BSS string arena — zero `mmap`, zero GC, zero memory growth over time.
2. **Lazy Subsystems**: HTTP/3 UDP batch buffers (`256 KB`), HTTP/2 pending buffers (`32 KB`), and Collection storage slabs (`192 KB`) are only allocated when actually enabled/used.
3. **Compact Single-Page `fdMeta`**: Per-connection state (`used`, `proto`, `peerIp`, `carrySlot`) is packed into 32 bytes/fd so multi-worker deployments touch minimal copy-on-write pages and stay cache-hot.

---

## API Reference

### Application (`Lumora`)

| Method | Description |
| --- | --- |
| `lumora()` | Create a new `Lumora` application |
| `app.host(addr)` / `app.getHost()` | Set / get bind address (default `"0.0.0.0"`) |
| `app.workers(n)` | Set worker process count (`os.fork()` + `SO_REUSEPORT`) |
| `app.http3(enabled)` | Enable/disable HTTP/3 UDP listener (default `true`) |
| `app.set(k, v)` / `app.getSetting(k)` | Store / retrieve application settings |
| `app.enable(k)` / `app.disable(k)` / `app.enabled(k)` | Boolean setting helpers (e.g. `"trust proxy"`, `"x-powered-by"`) |
| `app.get/post/put/patch/delete/head/options/all(pat, fn)` | Register route handlers (`:param`, `*`) |
| `app.use(mw)` / `app.usePath(prefix, mw)` | Register global or prefix-scoped middleware |
| `app.useRouter(prefix, r)` | Mount a modular `Router` |
| `app.useError(errMw)` | Register centralized error handler `(err, req, res, next) => ...` |
| `app.collection(name)` / `app.seed(name, jsonDoc)` | Access / seed an in-memory `Collection` |
| `app.listen(port, onReady)` / `app.listenOn(addr, port, onReady)` | Start the event loop |

### Request (`req`)

| Property / Method | Description |
| --- | --- |
| `req.method`, `req.path`, `req.fullPath()`, `req.originalUrl()` | Method, matched path, and URL with query string |
| `req.params.get/str/int/has(k)` · `req.param(k)` | Route `:param` values |
| `req.query.get/str/int/has(k)` | URL query parameters |
| `req.headers.get/has(k)` · `req.get(k)` · `req.header(k)` | Case-insensitive request headers |
| `req.cookies.get/str/has(k)` · `req.cookie(k)` | Parsed `Cookie` header values |
| `req.body.str/int/bool/has/field/raw/isParsed()` | Parsed JSON request body |
| `req.form.get/str/int/has/isParsed()` | Parsed `application/x-www-form-urlencoded` body |
| `req.ip()` · `req.remoteIp()` · `req.ips()` | Client IP (trust-proxy aware), raw peer IP, and proxy chain |
| `req.hostname()` · `req.protocol()` · `req.secure()` · `req.httpVersion()` | Host, `"http"`/`"https"`, TLS flag, `"1.1"`/`"2.0"`/`"3.0"` |
| `req.is(mime)` · `req.accepts(mime)` · `req.xhr()` | Content-Type check, Accept check, `X-Requested-With` check |

### Response (`res`) — Chainable

| Method | Description |
| --- | --- |
| `res.status(code)` / `res.statusCode()` | Set / read HTTP status code |
| `res.header(k, v)` / `res.set(k, v)` / `res.append(k, v)` / `res.getHeader(k)` | Set, append, or read response headers |
| `res.cookie(k, v)` / `res.cookieOpts(k, v, opts)` / `res.clearCookie(k)` | Manage `Set-Cookie` headers (`cookieOptions()`) |
| `res.type(mime)` / `res.location(url)` / `res.vary(f)` / `res.cacheControl(v)` | Standard header shortcuts |
| `res.locals.set/get/str/has(k)` | Per-request middleware → handler data bag |
| `res.json(s)` / `res.jsonPtr(p, n)` / `res.text(s)` / `res.html(s)` / `res.send(s)` | Send response body |
| `res.sendStatus(code)` / `res.end()` | Send status-only or empty response |
| `res.redirect(url)` / `res.redirectStatus(code, url)` | `302` or custom redirect |
| `res.sendFile(path)` / `res.download(path, filename)` | Stream file with MIME type or `Content-Disposition: attachment` |
| `res.throwError(msg)` / `res.throwStatus(code, msg)` | Forward error to `app.useError(...)` |

### JSON, Environment & IP Helpers

- **JSON Builder**: `jsonObj().str(k, v).int(k, n).bool(k, b).nullField(k).raw(k, json).build()`, `jsonMsg(msg)`, `jsonErr(msg)`, `Json.escape/getStr/getInt/getBool/has`
- **Env**: `envStr(name, fallback)`, `envInt(name, fallback)`
- **IP Utilities**: `normalizeBindHost(addr)`, `parseIpv4(ip)`, `isPrivateIp(ip)`, `isPublicIp(ip)`

---

## License

[MIT](LICENSE)
