# Lumora

Lumora is a web framework for [Luma](https://luma-lang.org/). It provides
Express-style routes, middleware and JSON helpers in a native executable
with no external library dependencies.

## Getting started

Use Git and the [full Luma compiler](https://luma-lang.org/learn/get-started/)
0.10.12 or later. Create an application and install Lumora.

```sh
luma new hello
cd hello
luma install --git https://github.com/luma-lang/lumora.git --branch main
```

Commit `luma.toml` and `luma.lock` to pin the revision. Replace `src/main.lm`
with this server.

```ts
import { lumora, jsonObj } from "lumora";

function main() {
    let app = lumora();
    app.http3(false);

    app.get("/users/:id", (req, res) => {
        const id = req.params.int("id") ?? 0;
        res.json(jsonObj().int("id", id).build());
    });

    app.listenOn("127.0.0.1", 3000, () => {
        println("Listening on http://127.0.0.1:3000");
    });
}
```

On ARM64, start the server with `luma run`. On Linux x86-64, the native
server built with Luma 0.10.12 crashes on the first request. You can run
the ARM64 build with QEMU on that platform.

```sh
luma build --target linux-arm64 -o server
qemu-aarch64 ./server
```

In a second terminal, run `curl http://127.0.0.1:3000/users/42`. You should
see `{"id":42}`. Press Ctrl+C in the first terminal to stop the server.

## Documentation

The [guide](GUIDE.md) covers routers, middleware, cookies, in-memory
collections and the [request and response API](GUIDE.md#api-reference).

Lumora handles HTTP/1.1 and cleartext HTTP/2 (h2c) over TCP. The example
disables the [experimental UDP listener](src/h3.lm), which implements
cleartext HTTP/3 framing without a QUIC TLS handshake.

## Contributing

To try changes from a local checkout, run `luma install --path ../lumora`
in a sibling application. Run the tests from the Lumora repository root.

```sh
luma test tests/helpers.lm
python3 tests/http_smoke.py --arm64
```

The HTTP test uses `qemu-aarch64`. Omit `--arm64` to test a native build.
When [reporting a bug](https://github.com/luma-lang/lumora/issues), include
your platform, `luma -V`, a request and the expected response.

## License

[MIT](LICENSE)
