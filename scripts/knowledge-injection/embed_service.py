"""Query embedding service (Mac, MPS): POST /embed {"texts":[...], "prompt": "query"|null} -> {"vectors": [[768 floats]]}.
Model google/embeddinggemma-300m, L2-normalized (matches the Grokipedia v0.1 dump vectors, which used no prompt)."""
import json, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from sentence_transformers import SentenceTransformer
import threading
m = SentenceTransformer("google/embeddinggemma-300m", device="mps"); lock = threading.Lock()
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        kw = {"prompt_name": d["prompt"]} if d.get("prompt") else {}
        with lock:
            V = m.encode(d["texts"], normalize_embeddings=True, **kw)
        body = json.dumps({"vectors": V.astype(float).round(6).tolist()}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
