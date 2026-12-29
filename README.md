# Lumora

> Express.js-compatible web framework for Luma. Native HTTP/1.1, HTTP/2 (h2c), and HTTP/3 (QUIC/QPACK) server with modular Router, middleware, cookies, static files, rate limiting, JSON, and zero external dependencies.

**Lumora** gives you the full Express.js developer experience in Luma (`lumora()`, `router()`, `app.useRouter()`, `res.cookie()`, `res.locals`, `res.sendFile()`, `urlencoded()`, `helmet()`, `rateLimit()`, `staticDir()`, `app.set()`/`enable()`) while compiling to a single native binary with **100% native Luma performance** — an `O(1)` static route hash table, zero-allocation request parsing, direct-to-write-buffer JSON emission, and multi-core `kqueue`/`epoll` + batch UDP `recvmsg_x`/`sendmsg_x`.

## Features

- **Full Express.js API:** `lumora()`, modular `router()` + `app.useRouter(prefix, r)`, `get/post/put/patch/delete/head/options/all`, `:param` and `*` routes, `app.set/getSetting/enable/disable/enabled`, chainable `Response`
- **Built-in Middleware Suite:** `use`, `usePath`, `useError`, plus `json()`, `urlencoded()`, `cors()`, `corsWith(...)`, `helmet()`, `rateLimit(maxReqs, windowMs)`, `staticDir(urlPrefix, fsRoot)`, and `logger()`
- **Rich Request & Response:** `req.cookies`, `req.form`, `req.ip()`, `req.hostname()`, `req.protocol()`, `req.httpVersion()`, `req.is()`, `req.accepts()`, `req.xhr()`, `res.locals`, `res.cookie()` / `cookieOpts()` / `clearCookie()`, `res.append()`, `res.sendFile()`, `res.download()`, `res.redirectStatus()`, `res.vary()`, `res.cacheControl()`, `res.end()`
- **Protocols:** HTTP/1.1 keep-alive + pipelining, HTTP/2 (h2c) with HPACK, and HTTP/3 (QUIC v1 + QPACK UDP batching) auto-served on the same port
- **Zero-Overhead Hot Path:** `O(1)` 64-slot static route hash table (including Router-mounted static routes!), direct-to-write-buffer JSON/H2/H3 framing, and zero heap allocations per request
- **In-memory Collections:** `app.collection()`, `seed`, `push`, `findByInt` (`O(1)` indexed on `id`), `sendJsonArray` / `sendByInt` (zero-copy direct response), `updateByInt`, `deleteByInt`
- **Multi-core:** `app.workers(n)` forks workers sharing one `SO_REUSEPORT` listener

## Quick Start

Add `lumora` to your `luma.toml` (just like Rust/Cargo):

```toml
[package]
name = "lumora_api"
version = "0.1.0"
edition = "2026"
luma_version = "0.10.10"

[dependencies]
lumora = { version = "0.0.1" }
```

### Registering Locally

Luma resolves `name = { version = "X.Y.Z" }` from `$LUMA_HOME/registry/<name>-<version>` (or `~/.luma/registry/<name>-<version>`):

```sh
mkdir -p ~/.luma/registry
ln -s /Users/popsuk/Desktop/Language/lumora ~/.luma/registry/lumora-0.0.1
```

You can also use an editable path or pinned Git dependency:

```toml
[dependencies]
lumora = { path = "../lumora" }
```

Write your server in `src/main.lm`:

```luma
import {
    lumora, json, jsonObj, jsonMsg, envInt
} from "lumora";

struct User {
    id: i64,
    username: str,
    email: str,

    function toJson(self): str {
        return jsonObj()
            .int("id", self.id)
            .str("username", self.username)
            .str("email", self.email)
            .build();
    }
}

function main() {
    let app = lumora();
    const PORT = envInt("PORT", 3000);

    // Middleware
    app.use(json());

    // In-memory database
    const users = app.collection("users");
    app.seed("users", User { id: 1, username: "user1", email: "user1@example.com" }.toJson());
    app.seed("users", User { id: 2, username: "user2", email: "user2@example.com" }.toJson());

    // Routes
    app.get("/api/users", (req, res) => {
        res.json(users.toJsonArray());
    });

    app.get("/api/users/:id", (req, res) => {
        const user = users.findByInt("id", req.params.int("id") ?? -1);
        if (user == null) {
            res.status(404).json(jsonMsg("User not found"));
            return;
        }
        res.json(user);
    });

    app.post("/api/users", (req, res) => {
        const username = req.body.str("username") ?? "";
        const email = req.body.str("email") ?? "";
        if (username == "" || email == "") {
            res.status(400).json(jsonMsg("Username and email are required"));
            return;
        }
        const newUser = User { id: users.length() + 1, username: username, email: email };
        const encoded = newUser.toJson();
        users.push(encoded);
        res.status(201).json(encoded);
    });

    // Error handling middleware
    app.useError((err, req, res, next) => {
        println(err.stack);
        res.status(500).json(jsonMsg("Something went wrong!"));
    });

    // Start server
    app.listen(PORT, () => {
        println(`Server is running on http://localhost:${PORT}`);
    });
}
```

## API Overview

- **App factory & config:** `lumora()`, `app.host("0.0.0.0")`, `app.workers(4)`, `app.http3(true)`, `app.set(k, v)`, `app.getSetting(k)`, `app.enable(k)`, `app.disable(k)`, `app.enabled(k)`, `app.listen(port, onReady)`
- **Routing & Modular Router:** `app.get/post/put/patch/delete/head/options/all`, `router()` + `r.use(mw)` + `r.get/post/...` + `app.useRouter("/api/v1", r)` with `:param` dynamic segments and `*` wildcards
- **Middleware:** `app.use(mw)`, `app.usePath("/api", mw)`, `app.useError(errMw)`, built-ins `json()`, `urlencoded()`, `cors()`, `corsWith(origin, methods, headers)`, `helmet()`, `rateLimit(maxReqs, windowMs)`, `staticDir(urlPrefix, fsRoot)`, `logger()`
- **Request:** `req.method`, `req.path`, `req.fullPath()`, `req.originalUrl()`, `req.params.get/str/int/has`, `req.param(name)`, `req.query.get/str/int/has`, `req.headers.get/has`, `req.get(name)` / `req.header(name)`, `req.cookies.get/str/has` / `req.cookie(name)`, `req.body.str/int/bool/has/raw`, `req.form.get/str/int/has`, `req.ip()`, `req.hostname()`, `req.protocol()`, `req.httpVersion()`, `req.is(mime)`, `req.accepts(mime)`, `req.xhr()`
- **Response:** chainable `res.status(code)`, `res.statusCode()`, `res.header(k, v)` / `res.set(k, v)` / `res.append(k, v)` / `res.getHeader(k)`, `res.cookie(k, v)` / `res.cookieOpts(k, v, CookieOptions)` / `res.clearCookie(k)`, `res.type(mime)`, `res.location(url)`, `res.vary(field)`, `res.cacheControl(val)`, `res.locals.set/get/str/has`, `res.json(s)`, `res.jsonPtr(p, n)`, `res.text(s)`, `res.html(s)`, `res.send(s)`, `res.sendStatus(code)`, `res.end()`, `res.redirect(url)`, `res.redirectStatus(code, url)`, `res.sendFile(path)`, `res.download(path, filename)`, `res.throwError(msg)`, `res.throwStatus(code, msg)`
- **In-memory Collections:** `app.collection("name")`, `app.seed("name", jsonDoc)`, `.length()` / `.count()`, `.push()`, `.get()`, `.findByInt()`, `.findByStr()`, `.updateByInt()`, `.deleteByInt()`, `.toJsonArray()`, `.sendJsonArray(res)`, `.sendByInt(res, field, val)`, `.clear()`
- **JSON & Env Helpers:** `jsonObj().int(...).str(...).bool(...).raw(...).build()`, `jsonMsg(...)`, `jsonErr(...)`, `envInt("PORT", 3000)`, `envStr("HOST", "127.0.0.1")`
