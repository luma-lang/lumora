# Lumora

> Express.js-style web framework for Luma. Native HTTP/1.1 and HTTP/2 (h2c) server with routing, middleware, JSON, and zero dependencies.

**Lumora** lets you write HTTP servers in Luma the way you write them with Express.js: `app.use()`, `app.get("/users/:id", (req, res) => ...)`, `res.status(404).json(...)` and error-handling middleware. It compiles to a single small native binary (about 50–70 KB), starts in under 20 ms, and runs on Luma's non-blocking `kqueue`/`epoll` event loop.

## Features

- **Express-style API:** `lumora()`, `get/post/put/patch/delete/head/options/all`, `:param` and `*` routes, chainable `Response`
- **Middleware:** `use`, `usePath`, `useError`, plus built-in `json()`, `cors()` and `logger()`
- **Protocols:** HTTP/1.1 keep-alive with pipelining, and cleartext HTTP/2 (h2c) with HPACK, auto-detected on the same port
- **JSON:** body validation and field access (`req.body.str/int/bool`), and a builder (`jsonObj().int(...).str(...).build()`)
- **In-memory collections:** `app.collection()`, `seed`, `push`, `findByInt`, `updateByInt`, `deleteByInt`
- **Self-contained:** pure Luma, no external dependencies, no runtime, no garbage collector
- **Multi-process:** `app.workers(n)` forks workers that share one listener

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

- **App factory & config:** `lumora()`, `app.host("0.0.0.0")`, `app.workers(4)`, `app.listen(port, onReady)`
- **Routing:** `app.get`, `app.post`, `app.put`, `app.patch`, `app.delete`, `app.head`, `app.options`, `app.all` with `:param` dynamic segments and `*` wildcards
- **Middleware:** `app.use(mw)`, `app.usePath("/api", mw)`, `app.useError(errMw)`, built-ins `json()`, `cors()`, `logger()`
- **Request:** `req.method`, `req.path`, `req.url`, `req.rawBody`, `req.params.get/str/int`, `req.param(name)`, `req.query.get/str/int`, `req.headers.get`, `req.header(name)`, `req.body.str/int/bool/has/raw`
- **Response:** chainable `res.status(code)`, `res.header(k, v)` / `res.set(k, v)`, `res.type(mime)`, `res.json(s)`, `res.text(s)`, `res.html(s)`, `res.send(s)`, `res.sendStatus(code)`, `res.redirect(url)`, `res.throwError(msg)`, `res.throwStatus(code, msg)`
- **In-memory Collections:** `app.collection("name")`, `app.seed("name", jsonDoc)`, `.length()` / `.count()`, `.push()`, `.get()`, `.findByInt()`, `.findByStr()`, `.updateByInt()`, `.deleteByInt()`, `.toJsonArray()`, `.clear()`
- **JSON & Env Helpers:** `jsonObj().int(...).str(...).bool(...).raw(...).build()`, `jsonMsg(...)`, `jsonErr(...)`, `envInt("PORT", 3000)`, `envStr("HOST", "127.0.0.1")`
