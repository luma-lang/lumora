# Lumora guide

[Install Lumora](README.md#getting-started) first. Each example below replaces
`src/main.lm` in that project. Start one server at a time, then send requests
to `http://127.0.0.1:3000` in a second terminal.

## Routers

Mount a group of handlers at a common prefix with `app.useRouter`. In this
example, `GET /api/users/42` reads the route parameter and the value that
middleware stored in `res.locals`. Call `next.call()` to continue to the handler.

```ts
import { lumora, router, json, jsonObj, jsonMsg } from "lumora";

function main() {
    let app = lumora();
    app.http3(false);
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

    app.listenOn("127.0.0.1", 3000, () => {
        println("API ready on http://127.0.0.1:3000");
    });
}
```

Both apps and routers support `get`, `post`, `put`, `patch`, `delete`, `head`,
`options` and `all`. Use `:name` to capture one segment and `*` for a wildcard.

## Middleware and errors

Use `app.use` for all requests and `app.usePath` to restrict middleware to a
path prefix. The `/api/boom` route passes an error to `app.useError`.

```ts
import {
    lumora, json, urlencoded, cors, helmet,
    rateLimitByIp, staticDir, logger, jsonMsg
} from "lumora";

function main() {
    let app = lumora();
    app.http3(false);

    app.use(logger());
    app.use(cors());
    app.use(json());
    app.use(urlencoded());

    app.usePath("/api", helmet());
    app.usePath("/api/auth", rateLimitByIp(20, 60000));
    app.use(staticDir("/public", "./public"));

    app.get("/api/boom", (req, res) => {
        res.throwStatus(503, "Database temporarily unavailable");
    });

    app.useError((err, req, res, next) => {
        println(err.stack);
        res.status(err.status).json(jsonMsg(err.message));
    });

    app.listenOn("127.0.0.1", 3000, () => {
        println("Listening on http://127.0.0.1:3000");
    });
}
```

| Middleware | Effect |
| --- | --- |
| `json()` | Validates nonempty JSON bodies and makes fields available through `req.body`. |
| `urlencoded()` | Exposes URL-encoded fields through `req.form`. |
| `cors()` | Allows every origin and handles preflight requests. |
| `corsWith(origin, methods, headers)` | Sets the allowed origin, methods and headers. |
| `helmet()` | Sets response headers including `X-Content-Type-Options` and `X-Frame-Options`. |
| `rateLimit(maxReqs, windowMs)` | Counts requests in fixed windows and returns HTTP 429 above the limit. |
| `rateLimitByIp(maxReqs, windowMs)` | Counts requests separately for each client IP. |
| `staticDir(urlPrefix, fsRoot)` | Serves files from a directory under a URL prefix. |
| `logger()` | Logs the method and request URL. |

## Cookies and downloads

Send `POST /theme` to set a cookie and `DELETE /theme` to clear it.
The download route reads `./data/report.pdf` relative to the server's working
directory. By default, `req.ip()` reads the peer address. Calling
`app.enable("trust proxy")` makes the server use forwarded headers for the
client address and protocol.

```ts
import { lumora, cookieOptions, jsonObj, jsonMsg } from "lumora";

function main() {
    let app = lumora();
    app.http3(false);

    app.post("/theme", (req, res) => {
        let opts = cookieOptions();
        opts.maxAge = 3600;
        opts.httpOnly = true;
        opts.secure = false; // This example runs on loopback over HTTP.
        opts.sameSite = "Lax";

        res.cookieOpts("theme", "dark", opts)
           .json(jsonObj()
               .str("ip", req.ip())
               .str("remoteIp", req.remoteIp())
               .bool("secure", req.secure())
               .str("previousCookie", req.cookies.str("theme"))
               .build());
    });

    app.delete("/theme", (req, res) => {
        res.clearCookie("theme").json(jsonMsg("Theme cleared"));
    });

    app.get("/report", (req, res) => {
        res.download("./data/report.pdf", "monthly-report.pdf");
    });

    app.listenOn("127.0.0.1", 3000, () => {});
}
```

## In-memory collections

This example starts with two users. Try `GET /users/1` or send
`{"id":3,"name":"Charlie"}` as JSON to `POST /users`. The collection indexes
integer IDs and caches its JSON array. Each worker has its own copy and
changes disappear when the process exits.

```ts
import { lumora, json, jsonObj, jsonMsg } from "lumora";

function main() {
    let app = lumora();
    app.http3(false);
    app.use(json());

    const users = app.collection("users");
    app.seed("users", jsonObj().int("id", 1).str("name", "Alice").build());
    app.seed("users", jsonObj().int("id", 2).str("name", "Bob").build());

    app.get("/users", (req, res) => {
        users.sendJsonArray(res);
    });

    app.get("/users/:id", (req, res) => {
        const id = req.params.int("id") ?? -1;
        if (!users.sendByInt(res, "id", id)) {
            res.status(404).json(jsonMsg("User not found"));
        }
    });

    app.post("/users", (req, res) => {
        const name = req.body.str("name") ?? "";
        const id = req.body.int("id") ?? 0;
        if (id <= 0 || users.findByInt("id", id) != null) {
            res.status(400).json(jsonMsg("Choose a unique positive id"));
            return;
        }
        const doc = jsonObj().int("id", id).str("name", name).build();
        if (!users.push(doc)) {
            res.status(507).json(jsonMsg("Collection full"));
            return;
        }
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

    app.listenOn("127.0.0.1", 3000, () => {});
}
```

## Listeners and workers

The default address is `0.0.0.0`. The examples bind to `127.0.0.1` so only
local clients can connect. Use `app.workers(4)` before listening to run
four workers that share the TCP listener. The default is one worker.

The TCP listener accepts HTTP/1.1 keep-alive and pipelined requests. It also
recognizes the [HTTP/2 connection preface](src/h2.lm) for cleartext h2c.
By default Lumora also opens a UDP socket on the same port. Its
[experimental HTTP/3 framing](src/h3.lm) omits the QUIC TLS handshake.
Call `app.http3(false)` before listening to disable UDP.

The [request loop](src/lib.lm) matches static routes in a hash table, checks
dynamic patterns and batches pipelined responses. It uses `os.strMark` and
`os.strRewind` to reclaim temporary strings after a request. The
[benchmark harness and recorded results](https://github.com/luma-lang/luma/tree/main/bench/bench_frameworks)
live in the compiler repository.

## API reference

### Application

| Method | Description |
| --- | --- |
| `lumora()` | Create a new `Lumora` application |
| `app.host(addr)` / `app.getHost()` | Set / get bind address (default `"0.0.0.0"`) |
| `app.workers(n)` | Set the number of worker processes |
| `app.http3(enabled)` | Toggle the experimental UDP listener (default `true`) |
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
| `req.hostname()` · `req.protocol()` · `req.secure()` · `req.httpVersion()` | Host, `"http"`/`"https"`, protocol flag, `"1.1"`/`"2.0"`/`"3.0"` |
| `req.is(mime)` · `req.accepts(mime)` · `req.xhr()` | Content-Type check, Accept check, `X-Requested-With` check |

### Response (`res`)

| Method | Description |
| --- | --- |
| `res.status(code)` / `res.statusCode()` | Set / read HTTP status code |
| `res.header(k, v)` / `res.set(k, v)` / `res.append(k, v)` / `res.getHeader(k)` | Set, append, or read response headers |
| `res.cookie(k, v)` / `res.cookieOpts(k, v, opts)` / `res.clearCookie(k)` | Manage `Set-Cookie` headers (`cookieOptions()`) |
| `res.type(mime)` / `res.location(url)` / `res.vary(f)` / `res.cacheControl(v)` | Standard header shortcuts |
| `res.locals.set(k, v)` / `res.locals.get/str/has(k)` | Share values between middleware and the handler for one request |
| `res.json(s)` / `res.jsonPtr(p, n)` / `res.text(s)` / `res.html(s)` / `res.send(s)` | Send response body |
| `res.sendStatus(code)` / `res.end()` | Send the status text or finish with an empty response |
| `res.redirect(url)` / `res.redirectStatus(code, url)` | `302` or custom redirect |
| `res.sendFile(path)` / `res.download(path, filename)` | Read a file and return it inline or as an attachment |
| `res.throwError(msg)` / `res.throwStatus(code, msg)` | Forward error to `app.useError(...)` |

### Helpers

- Build a JSON object with `jsonObj()`, add fields with `str`, `int`, `bool`,
  `nullField` or `raw`, then call `build()`. For a single message or error
  use `jsonMsg(message)` or `jsonErr(message)`.
- Read JSON fields with `Json.getStr`, `Json.getInt`, `Json.getBool` and
  `Json.has`. Escape string contents with `Json.escape`.
- Read environment variables with `envStr(name, fallback)` and `envInt(name, fallback)`.
- Work with IP addresses using `normalizeBindHost`, `parseIpv4`, `isPrivateIp`
  and `isPublicIp`.
