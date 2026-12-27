"""The http client and proxies: which requests go through one, how, and that a handler that waits for one holds no
thread. Usage: proxy.py PROXY WAITS [CERT KEY]: the programs built from proxy.fdg and waits.fdg."""
import base64, os, socket, ssl, subprocess, sys, threading, time

program, waits = sys.argv[1:3]
cert = sys.argv[3:5]
win = sys.platform in ("win32", "cygwin", "msys")  # there https:// always goes through libcurl
bad = []
log = []  # what the proxies were asked for
AUTH = "Basic " + base64.b64encode(b"ann:p@ss").decode()


def check(got, want, what):
    if got != want:
        bad.append(what)
        print(f"FAIL proxy: {what}:\n  got  {got}\n  want {want}")


def head(f):
    lines = []
    while True:
        l = f.readline()
        if l in (b"\r\n", b""):
            return lines
        lines.append(l.decode().rstrip("\r\n"))


def field(lines, name):
    return next((l.split(":", 1)[1].strip() for l in lines[1:] if l.lower().startswith(name + ":")), "-")


def listen(serve):
    s = socket.create_server(("127.0.0.1", 0), backlog=256)
    def one(c):
        try:
            serve(c)
        except OSError:
            pass
        finally:
            c.close()
    def loop():
        while True:
            c, _ = s.accept()
            threading.Thread(target=one, args=(c,), daemon=True).start()
    threading.Thread(target=loop, daemon=True).start()
    return s.getsockname()[1]


def pipe(a, b):
    def copy(x, y):
        try:
            while d := x.recv(65536):
                y.sendall(d)
            y.shutdown(socket.SHUT_WR)
        except OSError:
            pass
    t = threading.Thread(target=copy, args=(b, a), daemon=True)
    t.start()
    copy(a, b)
    t.join()


def origin(c, context=None):
    """Answers with how it was asked; /to/URL redirects there."""
    if context:
        c = context.wrap_socket(c, server_side=True)
    f = c.makefile("rb")
    while lines := head(f):
        method, target, _ = lines[0].split(" ")
        n = field(lines, "content-length")
        f.read(int(n) if n != "-" else 0)
        if target.startswith("/to/"):
            c.sendall(f"HTTP/1.1 302 Found\r\nLocation: {target[4:]}\r\nContent-Length: 0\r\n\r\n".encode())
            continue
        body = f"{'https' if context else 'http'} {method} {target} {field(lines, 'proxy-authorization')}".encode()
        c.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: %d\r\n\r\n%s" % (len(body), body))


def proxy(c):
    """An http:// proxy; every name is 127.0.0.1 to it. The user `no` gets 407."""
    f = c.makefile("rb")
    while lines := head(f):
        method, target, version = lines[0].split(" ")
        auth = field(lines, "proxy-authorization")
        log.append(f"{method} {target}" + (" auth" if auth == AUTH else "" if auth == "-" else " bad"))
        if log[-1].endswith("bad"):
            c.sendall(b"HTTP/1.1 407 Proxy Authentication Required\r\nContent-Length: 3\r\n\r\nwho")
            continue
        if method == "CONNECT":
            up = socket.create_connection(("127.0.0.1", int(target.rsplit(":", 1)[1])))
            c.sendall(b"HTTP/1.1 200 Connection established\r\nX-Proxy: 1\r\n\r\n")
            return pipe(c, up)
        host, path = target.removeprefix("http://").split("/", 1)
        assert field(lines, "host") == host
        n = field(lines, "content-length")
        body = f.read(int(n) if n != "-" else 0)
        up = socket.create_connection(("127.0.0.1", int(host.rsplit(":", 1)[1])))
        up.sendall(f"{method} /{path} {version}\r\nHost: {host}\r\nContent-Length: {len(body)}\r\n\r\n".encode() + body)
        g = up.makefile("rb")
        lines = head(g)
        body = g.read(int(field(lines, "content-length")))
        c.sendall(("\r\n".join(lines) + "\r\n\r\n").encode() + body)
        up.close()


def socks(c):
    """SOCKS5 without a password; every name is 127.0.0.1 to it."""
    f = c.makefile("rb")
    f.read(f.read(2)[1])
    c.sendall(b"\5\0")
    kind = f.read(4)[3]
    name = f.read(f.read(1)[0]).decode() if kind == 3 else socket.inet_ntop(*((socket.AF_INET, f.read(4)) if kind == 1 else (socket.AF_INET6, f.read(16))))
    port = int.from_bytes(f.read(2), "big")
    log.append(f"SOCKS {name}:{port}")
    up = socket.create_connection(("127.0.0.1", port))
    c.sendall(b"\5\0\0\1" + bytes(6))
    pipe(c, up)


NAMES = ("http_proxy", "https_proxy", "HTTPS_PROXY", "all_proxy", "ALL_PROXY", "no_proxy", "NO_PROXY", "FLEDGE_HTTP_LIBCURL")
clean = {k: v for k, v in os.environ.items() if k.lower() not in {n.lower() for n in NAMES}}
if cert:
    clean["SSL_CERT_FILE"] = cert[0]


def run(args, env, out, asked, what, curl=True):
    """The output and what the proxies were asked for; once more through libcurl, which has the same rules."""
    for more in ({}, {"FLEDGE_HTTP_LIBCURL": "1"}) if curl else ({},):
        log.clear()
        r = subprocess.run([program] + args, env={**clean, **env, **more}, capture_output=True, text=True, timeout=120)
        check((r.returncode, r.stdout.splitlines(), list(log)), (0, out, asked), what + (" (libcurl)" if more else "") + (": " + r.stderr[-300:] if r.stderr else ""))


o = listen(origin)
p = listen(proxy)
via, dead = f"http://127.0.0.1:{p}", "http://127.0.0.1:1"
u, here = f"http://one.test:{o}", f"http://127.0.0.1:{o}"
run([f"get:{here}/a"], {}, ["http GET /a -"], [], "no proxy")
run([f"get:{u}/a?b=1", f"post:{u}/p", f"open:{u}/o"], {"http_proxy": via}, ["http GET /a?b=1 -", "http POST /p -", "http GET /o -"],
    [f"GET {u}/a?b=1", f"POST {u}/p", f"GET {u}/o"], "http_proxy")
run([f"get:{u}/a"], {"all_proxy": f"127.0.0.1:{p}"}, ["http GET /a -"], [f"GET {u}/a"], "all_proxy without a scheme")
run([f"get:{here}/a"], {"https_proxy": dead}, ["http GET /a -"], [], "https_proxy is not for http://")
run([f"get:{u}/a"], {"http_proxy": f"http://ann:p%40ss@127.0.0.1:{p}"}, ["http GET /a -"], [f"GET {u}/a auth"], "user:password")
run([f"get:{u}/a"], {"http_proxy": f"http://no:no@127.0.0.1:{p}"}, ["407 who"], [f"GET {u}/a bad"], "a bad password")
for no in ("127.0.0.1", "x.test,127.0.0.1", "10.0.0.0/8 127.0.0.0/8", "*"):
    run([f"get:{here}/a"], {"http_proxy": dead, "no_proxy": no}, ["http GET /a -"], [], f"no_proxy={no}", curl=False)
run([f"get:http://localhost:{o}/a"], {"http_proxy": dead, "NO_PROXY": ".LocalHost"}, ["http GET /a -"], [], "NO_PROXY with a name")
for no in ("ne.test,one.tes,test.one.test", "10.0.0.0/8,127.0.0.1"):
    run([f"get:{u}/a"], {"http_proxy": via, "no_proxy": no}, ["http GET /a -"], [f"GET {u}/a"], f"no_proxy={no} is another host")
# a redirect from a host without a proxy to one that needs it, and back
run([f"get:{here}/to/{u}/b"], {"http_proxy": via, "no_proxy": "127.0.0.1"}, ["http GET /b -"], [f"GET {u}/b"], "a redirect to a host with a proxy")
run([f"get:{u}/to/{here}/b"], {"http_proxy": via, "no_proxy": "127.0.0.1"}, ["http GET /b -"], [f"GET {u}/to/{here}/b"], "a redirect to a host without a proxy")
r = subprocess.run([program, f"get:{u}/a"], env={**clean, "http_proxy": dead}, capture_output=True, text=True, timeout=120)
check(r.stdout.startswith("error: the proxy: cannot connect to 127.0.0.1:1"), True, f"a proxy that is not there: {r.stdout}")
if cert:
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(*cert)
    t = listen(lambda c: origin(c, context))
    s, k = f"https://localhost:{t}", f"CONNECT localhost:{t}"
    socks5 = f"socks5h://127.0.0.1:{listen(socks)}"
    run([f"twice:{s}/a", f"post:{s}/p", f"open:{s}/o"], {"https_proxy": via}, ["https GET /a -", "https POST /p -", "https GET /o -"],
        [k] * (2 if win else 1), "https_proxy", curl=False)  # a stream of libcurl has a connection of its own
    run([f"get:{s}/a"], {"HTTPS_PROXY": f"http://ann:p%40ss@127.0.0.1:{p}"}, ["https GET /a -"], [k + " auth"], "user:password for https://")
    # where the redirect needs libcurl, that makes the request again from the start
    for env, times in ({}, 2 if win else 1), ({"FLEDGE_HTTP_LIBCURL": "1"}, 1):
        run([f"get:{u}/to/{s}/b"], {"http_proxy": via, "https_proxy": via, **env}, ["https GET /b -"], [f"GET {u}/to/{s}/b"] * times + [k], f"a redirect to https:// {env}", curl=False)
    r = subprocess.run([program, f"get:{s}/a"], env={**clean, "https_proxy": f"http://no:no@127.0.0.1:{p}"}, capture_output=True, text=True, timeout=120)
    check("407" in r.stdout and r.stdout.startswith("error: "), True, f"no tunnel: {r.stdout}")
    # only libcurl speaks SOCKS: also when a redirect leads there
    run([f"get:{s}/a"], {"https_proxy": socks5}, ["https GET /a -"], [f"SOCKS localhost:{t}"], "a SOCKS proxy")
    run([f"{how}:{here}/to/{s}/b" for how in ("get", "open")], {"https_proxy": socks5}, ["https GET /b -"] * 2,
        [f"SOCKS localhost:{t}"] * 2, "a redirect to a SOCKS proxy", curl=False)


# one thread, and handlers that ask their own server through the proxy, or without it by no_proxy. Between the look for
# a free port and the start of the server another program may take the port: then it is tried with another one, 5 times.
def server(env, what, tries=5):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    w = subprocess.Popen([waits, str(port), "1"], env={**clean, **env}, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL)
    try:
        end = time.time() + 120
        while True:
            try:
                socket.create_connection(("127.0.0.1", port), timeout=1).close()
                break
            except OSError:
                if w.poll() is not None and tries > 1:
                    return server(env, what, tries - 1)
                if w.poll() is not None or time.time() > end:
                    return check("no server", "", what)
                time.sleep(0.05)
        all = []
        for _ in range(20):
            c = socket.create_connection(("127.0.0.1", port), timeout=20)
            c.sendall(f"GET /get?port={port}&n=300 HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n".encode())
            all.append(c)
        got = []
        for c in all:
            try:
                got.append(c.makefile("rb").read().split(b"\r\n\r\n")[-1])
            except OSError as e:
                got.append(str(e))
        check(got, [b"got /sleep300-199"] * 20, what)
    finally:
        w.stdin.close()
        try:
            w.wait(30)
        except subprocess.TimeoutExpired:
            w.kill()


log.clear()
server({"http_proxy": via}, "handlers that wait for a proxy")
check(len(log), 20, "requests of the handlers through the proxy")
server({"https_proxy": dead, "http_proxy": dead, "no_proxy": "127.0.0.1"}, "handlers that ask a host in no_proxy")
sys.exit(1 if bad else 0)
