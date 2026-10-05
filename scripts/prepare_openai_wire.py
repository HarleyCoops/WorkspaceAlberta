"""One-time exact source edits; removed after the verified branch commit."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
EDITS = [
    ('mcp-servers/canadabuys/server_http.py',
     'session_manager: StreamableHTTPSessionManager | None = None',
     'from procurement_core.openai_wire import preserve_auth_metadata\nmcp_server.middleware.append(preserve_auth_metadata)\nsession_manager: StreamableHTTPSessionManager | None = None'),
    ('scripts/openai_plugin.py',
     "for field in ('websiteURL','privacyPolicyURL','termsOfServiceURL'):",
     "for field in ('websiteURL','supportURL','privacyPolicyURL','termsOfServiceURL'):"),
    ('scripts/openai_plugin.py',
     "for path in ('/health','/privacy','/terms'):",
     "for path in ('/health','/support','/privacy','/terms'):"),
]
updates = {}
for path, old, new in EDITS:
    text = updates.get(path, (ROOT/path).read_text())
    if text.count(old) != 1:
        raise RuntimeError('Source anchor changed: '+path)
    updates[path] = text.replace(old, new)
for path, text in updates.items():
    (ROOT/path).write_text(text)
