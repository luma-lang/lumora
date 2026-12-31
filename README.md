# Lumora

Lumora is a web framework for [Luma](https://luma-lang.org/). It provides
Express-style routes, middleware and JSON helpers in a native executable
with no external library dependencies.

## Getting started

Use Git and the [full Luma compiler](https://luma-lang.org/learn/get-started/)
from [c7a12c6](https://github.com/luma-lang/luma/commit/c7a12c6bdbb01aa8ee2df3ab2d4da0c5923eb089)
or later. Earlier 0.10.12 development builds could crash on the first HTTP
request on Linux x86-64. Create an application and install Lumora.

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

Start the server with `luma run` on Linux x86-64 or ARM64. To try the
ARM64 build on an x86-64 machine with QEMU installed, run the following
commands instead.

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
python3 tests/http_smoke.py
python3 tests/http_smoke.py --arm64
```

The first HTTP test runs natively. The second uses `qemu-aarch64`.
When [reporting a bug](https://github.com/luma-lang/lumora/issues), include
your platform, `luma -V`, a request and the expected response.

## License

[MIT](LICENSE)
