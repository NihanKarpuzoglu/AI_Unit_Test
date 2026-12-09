"""
File:    backend/tests/fake_ai_server.py
Project: AI Unit Test Generator
Purpose: Tiny stand-in for Ollama, an OpenAI-compatible server and the
         Anthropic API, used by the automated tests. Its first answer is a
         test file with a compile error and a wrong expectation; when the
         prompt contains repair feedback it answers with a correct file.
         This exercises the connectors and the repair loop without a real
         model.  Run: python backend/tests/fake_ai_server.py [port]
"""

from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BAD = '''```cpp
#include <gtest/gtest.h>
extern "C" {
#include "include/math_utils.h"
}
TEST(MathUtils, GcdBasic) { EXPECT_EQ(gcd(12, 18), 6); }
TEST(MathUtils, Broken) { EXPECT_EQ(not_a_function(1), 1); }
```'''

WRONG = '''```cpp
#include <gtest/gtest.h>
extern "C" {
#include "include/math_utils.h"
}
TEST(MathUtils, GcdBasic) { EXPECT_EQ(gcd(12, 18), 6); }
TEST(MathUtils, GcdWrongExpectation) { EXPECT_EQ(gcd(7, 0), 0); }
```'''

GOOD = '''Here is the corrected file.
```cpp
#include <gtest/gtest.h>
extern "C" {
#include "include/math_utils.h"
}
TEST(MathUtils, GcdBasic) { EXPECT_EQ(gcd(12, 18), 6); }
TEST(MathUtils, GcdWithZero) { EXPECT_EQ(gcd(7, 0), 7); EXPECT_EQ(gcd(0, 0), 0); }
TEST(MathUtils, GcdNegative) { EXPECT_EQ(gcd(-12, 18), 6); EXPECT_EQ(gcd(12, -18), 6); }
```'''


def answer(prompt: str) -> str:
    if "Problems found" not in prompt:
        return BAD
    return WRONG if "Compiler errors" in prompt else GOOD


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep test output quiet
        pass

    def _send(self, body: bytes, ctype: str = "application/json", status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _anthropic_key_ok(self) -> bool:
        """The fake Anthropic API accepts only the key "test-key"."""
        if "test-key" in (self.headers.get("x-api-key"), self.headers.get("authorization", "").removeprefix("Bearer ")):
            return True
        err = {"type": "error", "error": {"type": "authentication_error", "message": "invalid x-api-key"}}
        self._send(json.dumps(err).encode(), status=401)
        return False

    def do_GET(self):
        if self.path.startswith("/api/tags"):
            self._send(json.dumps({"models": [{"name": "qwen3.8:27b"}, {"name": "laguna-xs-2.1:latest"}]}).encode())
        elif self.path.startswith("/v1/models"):
            if self.headers.get("anthropic-version") and not self._anthropic_key_ok():
                return
            self._send(json.dumps({"data": [{"type": "model", "id": "fake-model", "display_name": "Fake model",
                                             "created_at": "2026-01-01T00:00:00Z", "max_tokens": 32000}],
                                   "has_more": False, "first_id": "fake-model", "last_id": "fake-model"}).encode())
        else:
            self.send_error(404)

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        prompt = body.get("messages", [{}])[-1].get("content", "")
        text = answer(prompt)
        if self.path == "/api/chat":
            self._send(json.dumps({"message": {"role": "assistant", "content": text}}).encode())
        elif self.path == "/v1/chat/completions":
            self._send(json.dumps({"choices": [{"message": {"content": text}}]}).encode())
        elif self.path.startswith("/v1/messages"):
            if not self._anthropic_key_ok():
                return
            # The full event sequence of a streamed Messages API reply.
            half = len(text) // 2
            events = [{"type": "message_start", "message": {
                "id": "msg_fake", "type": "message", "role": "assistant", "model": body.get("model", ""),
                "content": [], "stop_reason": None, "stop_sequence": None,
                "usage": {"input_tokens": 10, "output_tokens": 0}}},
                {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}}]
            events += [{"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": part}}
                       for part in (text[:half], text[half:])]
            events += [{"type": "content_block_stop", "index": 0},
                       {"type": "message_delta", "delta": {"stop_reason": "end_turn", "stop_sequence": None},
                        "usage": {"output_tokens": 42}},
                       {"type": "message_stop"}]
            sse = "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events)
            self._send(sse.encode(), "text/event-stream")
        else:
            self.send_error(404)


def serve(port: int) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


if __name__ == "__main__":
    serve(int(sys.argv[1]) if len(sys.argv) > 1 else 11434).serve_forever()
