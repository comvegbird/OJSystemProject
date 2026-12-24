#!/usr/bin/env python3
"""Minimal WebSocket <-> LSP gateway for the OJ student editor.

One WebSocket connection owns one language-server process and one temporary
workspace.  The browser only needs completion support; language servers still
speak standard LSP over stdio inside this container.
"""

import asyncio
import json
import logging
import os
import shutil
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request

import websockets

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logging.getLogger("websockets.server").setLevel(logging.WARNING)
LOG = logging.getLogger("lsp-gateway")

PORT = int(os.getenv("LSP_GATEWAY_PORT", "8765"))
BACKEND_URL = os.getenv("BACKEND_URL", "http://backend:8080/api").rstrip("/")
JAVA_HOME = os.getenv("JAVA_HOME", "/opt/java/openjdk")
JDTLS_HOME = os.getenv("JDTLS_HOME", "/opt/jdtls")

LANGUAGE_FILES = {
    "python": "main.py",
    "c": "main.c",
    "cpp": "main.cpp",
    "java": "Main.java",
}

JAVA_SETTINGS = {
    "home": JAVA_HOME,
    "jdt": {"ls": {"vmargs": "-Xms64m -Xmx256m"}},
    "configuration": {"updateBuildConfiguration": "automatic"},
    "import": {"gradle": {"enabled": False}, "maven": {"enabled": False}},
    "completion": {"enabled": True},
    "signatureHelp": {"enabled": True},
}


def normalize_language(value):
    value = (value or "").strip().lower()
    aliases = {"c++": "cpp", "g++": "cpp", "gcc": "c", "python3": "python", "py": "python"}
    return aliases.get(value, value)


def parse_path(path):
    clean = (path or "").split("?", 1)[0].strip("/")
    if clean.startswith("lsp/"):
        clean = clean[4:]
    return normalize_language(clean)


def verify_token(token):
    if not token:
        return None
    request = urllib.request.Request(
        BACKEND_URL + "/me",
        headers={"Authorization": "Bearer " + token, "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            body = json.load(response)
        data = body.get("data") or {}
        if body.get("code") == 0 and data.get("role") == "STUDENT" and data.get("status") == "ACTIVE":
            return data
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return None
    return None


def write_workspace(language, workspace):
    filename = LANGUAGE_FILES[language]
    path = os.path.join(workspace, filename)
    with open(path, "a+", encoding="utf-8"):
        pass
    if language in ("c", "cpp"):
        compiler = "/usr/bin/gcc" if language == "c" else "/usr/bin/g++"
        std = "-std=gnu17" if language == "c" else "-std=gnu++17"
        compile_commands = [{
            "directory": workspace,
            "command": f"{compiler} {std} -c {filename}",
            "file": filename,
        }]
        with open(os.path.join(workspace, "compile_commands.json"), "w", encoding="utf-8") as file:
            json.dump(compile_commands, file)
    if language == "java":
        with open(os.path.join(workspace, ".project"), "w", encoding="utf-8") as file:
            file.write("""<?xml version="1.0" encoding="UTF-8"?>
<projectDescription>
  <name>oj-workspace</name>
  <comment></comment>
  <projects></projects>
  <buildSpec><buildCommand><name>org.eclipse.jdt.core.javabuilder</name></buildCommand></buildSpec>
  <natures><nature>org.eclipse.jdt.core.javanature</nature></natures>
</projectDescription>
""")
        with open(os.path.join(workspace, ".classpath"), "w", encoding="utf-8") as file:
            file.write("""<?xml version="1.0" encoding="UTF-8"?>
<classpath>
  <classpathentry kind="src" path=""/>
  <classpathentry kind="con" path="org.eclipse.jdt.launching.JRE_CONTAINER"/>
  <classpathentry kind="output" path="bin"/>
</classpath>
""")
    return path


def write_document(workspace, language, text):
    path = os.path.join(workspace, LANGUAGE_FILES[language])
    with open(path, "w", encoding="utf-8") as file:
        file.write(text or "")


def command_for(language, workspace, data_dir):
    if language == "python":
        return ["jedi-language-server"]
    if language in ("c", "cpp"):
        return [
            "clangd",
            "--background-index=0",
            "--clang-tidy=0",
            "--header-insertion=never",
            "--log=error",
            "--query-driver=/usr/bin/gcc,/usr/bin/g++,/usr/bin/clang,/usr/bin/clang++",
            "--compile-commands-dir=" + workspace,
        ]
    if language == "java":
        return [
            os.path.join(JDTLS_HOME, "bin", "jdtls"),
            "-data", data_dir,
            "--jvm-arg=-Xms64m",
            "--jvm-arg=-Xmx256m",
        ]
    return None


def server_request_result(method, params):
    if method == "workspace/configuration":
        items = (params or {}).get("items") or []
        result = []
        for item in items:
            section = (item or {}).get("section") or ""
            result.append(JAVA_SETTINGS if section == "java" else {})
        return result
    if method == "workspace/workspaceFolders":
        return [{"uri": params["_workspace_uri"], "name": "oj"}] if isinstance(params, dict) and "_workspace_uri" in params else []
    if method == "workspace/applyEdit":
        return {"applied": False}
    if method in ("window/showMessageRequest", "window/showDocument"):
        return None
    if method in (
        "client/registerCapability",
        "client/unregisterCapability",
        "window/workDoneProgress/create",
    ):
        return None
    return None


async def read_lsp(stream):
    headers = {}
    while True:
        line = await stream.readline()
        if not line:
            return None
        if line in (b"\r\n", b"\n"):
            break
        decoded = line.decode("ascii", "replace")
        if ":" in decoded:
            key, value = decoded.split(":", 1)
            headers[key.strip().lower()] = value.strip()
    try:
        length = int(headers.get("content-length", "0"))
    except ValueError:
        return None
    if length <= 0:
        return None
    try:
        body = await stream.readexactly(length)
    except asyncio.IncompleteReadError:
        return None
    return body.decode("utf-8", "replace")


async def write_lsp(proc, write_lock, payload):
    data = payload.encode("utf-8")
    frame = f"Content-Length: {len(data)}\r\n\r\n".encode("ascii") + data
    async with write_lock:
        proc.stdin.write(frame)
        await proc.stdin.drain()


async def handle_connection(ws, path=None):
    if path is None:
        request = getattr(ws, "request", None)
        path = getattr(request, "path", None) or getattr(ws, "path", "")
    query = path.split("?", 1)[1] if "?" in path else ""
    params = {}
    for pair in query.split("&"):
        if "=" in pair:
            key, value = pair.split("=", 1)
            params[key] = value
    token = params.get("token", "")
    language = parse_path(path)
    if language not in LANGUAGE_FILES:
        await ws.close(code=1008, reason="unsupported language")
        return
    user = await asyncio.to_thread(verify_token, urllib.parse.unquote(token))
    if not user:
        await ws.close(code=1008, reason="unauthorized")
        return

    workspace = tempfile.mkdtemp(prefix="oj-lsp-")
    data_dir = os.path.join(workspace, "jdt-data")
    os.makedirs(data_dir, exist_ok=True)
    workspace_uri = "file://" + workspace
    document_path = write_workspace(language, workspace)
    command = command_for(language, workspace, data_dir)
    if not command:
        shutil.rmtree(workspace, ignore_errors=True)
        await ws.close(code=1011, reason="language server unavailable")
        return

    env = os.environ.copy()
    env["JAVA_HOME"] = JAVA_HOME
    env["HOME"] = workspace
    LOG.info("start language=%s user=%s workspace=%s", language, user.get("username"), workspace)
    try:
        proc = await asyncio.create_subprocess_exec(
            *command,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
            cwd=workspace,
            env=env,
        )
    except Exception as exc:
        LOG.exception("spawn failed: %s", exc)
        shutil.rmtree(workspace, ignore_errors=True)
        await ws.close(code=1011, reason="language server failed to start")
        return

    write_lock = asyncio.Lock()
    closed = False

    async def send_server(payload):
        await write_lsp(proc, write_lock, payload)

    async def server_reader():
        try:
            while not closed:
                body = await read_lsp(proc.stdout)
                if body is None:
                    break
                try:
                    message = json.loads(body)
                except json.JSONDecodeError:
                    continue
                if "id" in message and "method" in message:
                    # Server -> client request. The browser client only provides
                    # completion, so answer workspace plumbing requests here.
                    request_params = dict(message.get("params") or {}) if isinstance(message.get("params"), dict) else {}
                    request_params["_workspace_uri"] = workspace_uri
                    result = server_request_result(message.get("method"), request_params)
                    await send_server(json.dumps({
                        "jsonrpc": "2.0",
                        "id": message["id"],
                        "result": result,
                    }, ensure_ascii=False))
                    continue
                outbound = body.replace(workspace_uri, "file:///workspace")
                await ws.send(outbound)
        except Exception as exc:
            LOG.info("server reader ended: %s", exc)

    async def client_reader():
        nonlocal closed
        try:
            async for raw in ws:
                if isinstance(raw, bytes):
                    raw = raw.decode("utf-8", "replace")
                try:
                    message = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                method = message.get("method")
                message_params = message.get("params") if isinstance(message.get("params"), dict) else {}
                if method == "initialize":
                    message_params["rootUri"] = workspace_uri
                    message_params["rootPath"] = workspace
                    message_params["workspaceFolders"] = [{"uri": workspace_uri, "name": "oj"}]
                    message_params["processId"] = None
                    if language == "java":
                        message_params["initializationOptions"] = {"settings": {"java": JAVA_SETTINGS}}
                    message["params"] = message_params
                elif method == "textDocument/didOpen":
                    document = message_params.get("textDocument") or {}
                    write_document(workspace, language, document.get("text", ""))
                elif method == "textDocument/didChange":
                    changes = message_params.get("contentChanges") or []
                    for change in reversed(changes):
                        if isinstance(change, dict) and "text" in change:
                            write_document(workspace, language, change.get("text", ""))
                            break
                outbound = json.dumps(message, ensure_ascii=False).replace("file:///workspace", workspace_uri)
                await send_server(outbound)
        except Exception as exc:
            LOG.info("client reader ended: %s", exc)
        finally:
            closed = True
            try:
                await ws.close()
            except Exception:
                pass

    reader_task = asyncio.create_task(server_reader())
    client_task = asyncio.create_task(client_reader())
    await asyncio.wait({reader_task, client_task}, return_when=asyncio.FIRST_COMPLETED)
    closed = True
    for task in (reader_task, client_task):
        if not task.done():
            task.cancel()
    try:
        if proc.stdin:
            proc.stdin.close()
        proc.terminate()
        try:
            await asyncio.wait_for(proc.wait(), timeout=3)
        except asyncio.TimeoutError:
            proc.kill()
            await proc.wait()
    except Exception:
        pass
    shutil.rmtree(workspace, ignore_errors=True)
    LOG.info("stop language=%s user=%s", language, user.get("username"))


async def main():
    LOG.info("listening on 0.0.0.0:%s backend=%s", PORT, BACKEND_URL)
    async with websockets.serve(
        handle_connection,
        "0.0.0.0",
        PORT,
        max_size=8 * 1024 * 1024,
        ping_interval=20,
        ping_timeout=20,
    ):
        await asyncio.Future()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        sys.exit(0)
