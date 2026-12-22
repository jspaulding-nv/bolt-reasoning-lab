"""Inspect Switchyard outbound requests with a loopback stub before inference."""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

from lab import modes, post
from switchyard_rust.server import Server


class Stub(BaseHTTPRequestHandler):
    def do_POST(self):
        self.server.request_body = json.loads(
            self.rfile.read(int(self.headers["content-length"]))
        )
        data = dict(
            id="chatcmpl-probe",
            object="chat.completion",
            created=1,
            model="bolt",
            choices=[
                dict(
                    index=0,
                    message=dict(role="assistant", content="OK"),
                    finish_reason="stop",
                )
            ],
            usage=dict(prompt_tokens=10, completion_tokens=1, total_tokens=11),
        )
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())


with TemporaryDirectory() as tmp, HTTPServer(("127.0.0.1", 0), Stub) as stub:
    Thread(target=stub.serve_forever, daemon=True).start()
    cfg = Path(tmp) / "routes.toml"
    cfg.write_text(
        Path("phase2/routes.toml")
        .read_text()
        .replace(":18713/", f":{stub.server_port}/")
    )
    with Server(str(cfg)) as server:
        for m in modes:
            data = dict(
                messages=[dict(role="user", content="teste")],
                model="bolt-" + m,
                temperature=1.0,
                top_p=0.95,
                max_tokens=16384,
                seed=17102,
                cache_prompt=False,
                stream=False,
                chat_template_kwargs={"enable_thinking": False, "junk": True},
                reasoning_effort="high",
            )
            post("v1/chat/completions", data, server.port)
            body = stub.request_body
            print(m, body)
            assert body["model"] == "bolt" and body["chat_template_kwargs"] == modes[m]
            assert "reasoning_effort" not in body
            for field in (
                "messages",
                "temperature",
                "top_p",
                "max_tokens",
                "seed",
                "cache_prompt",
            ):
                assert body[field] == data[field], field
    stub.shutdown()
