"""One-time, fail-closed source edits for the OpenAI migration branch.

The verification workflow removes this helper after tests pass and commits only
its explicit source targets. It is not part of the plugin or production image.
"""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
EDITS = [
('procurement_core/oauth.py', 'SUPPORTED_SCOPES = (SCOPE_PRO, SCOPE_OFFLINE)', 'SUPPORTED_SCOPES = (SCOPE_PRO, SCOPE_OFFLINE, "openid", "email")', 1),
('procurement_core/oauth.py', '    if uri in CLAUDE_REDIRECTS:\n        return True\n    return _loopback_key(uri) is not None', '    from procurement_core.openai_support import openai_redirect_allowed\n    if uri in CLAUDE_REDIRECTS or openai_redirect_allowed(uri):\n        return True\n    return _loopback_key(uri) is not None', 1),
('procurement_core/oauth.py', '"scopes_supported": [SCOPE_PRO, SCOPE_OFFLINE],', '"scopes_supported": list(SUPPORTED_SCOPES),\n        "userinfo_endpoint": f"{origin}/userinfo",\n        "authorization_response_iss_parameter_supported": True,', 1),
('procurement_core/oauth.py', '    return {\n        "response_type": "code",', '    requested_scope = params.get("scope") or SCOPE_PRO\n    if not set(requested_scope.split()).issubset(SUPPORTED_SCOPES):\n        raise OAuthError(400, "invalid_scope", "Unsupported OAuth scope requested.")\n    return {\n        "response_type": "code",', 1),
('procurement_core/oauth.py', '    query["code"] = code\n', '    query["code"] = code\n    query["iss"] = public_origin()\n', 1),
('procurement_core/oauth.py', '        "email": user["email"],\n        "aud": resource,', '        "email": user["email"],\n        "email_verified": user.get("email_verified") is True,\n        "aud": resource,', 1),
('procurement_core/oauth.py', '    user = {"id": row["user_id"], "email": row["user_email"]}', '    # These grants originate only from verified Google or email-code login.\n    user = {"id": row["user_id"], "email": row["user_email"], "email_verified": True}', 2),
('procurement_core/oauth.py', '        user = current\n', '        user = {**current, "email_verified": True}\n', 1),
('procurement_core/oauth.py', '"redirect_uri is not a Claude callback or loopback URI."', '"redirect_uri is not an allowed MCP client callback or loopback URI."', 1),
('procurement_core/oauth_http.py', '    query["error"] = error\n', '    query["error"] = error\n    query["iss"] = oauth.public_origin()\n', 1),
('procurement_core/oauth_http.py', 'from procurement_core.auth_pages import CONSENT, auth_page', 'from procurement_core.auth_pages import CONSENT, auth_page\nfrom procurement_core.openai_support import register_openai_routes', 1),
('procurement_core/oauth_http.py', '    """Attach RFC 8414 / RFC 7591 / authorization-code routes to *app*."""', '    """Attach RFC 8414 / RFC 7591 / authorization-code routes to *app*."""\n    register_openai_routes(app)', 1),
('procurement_core/identity.py', '        "auth_type": "oauth",', '        "auth_type": "oauth",\n        "oauth_scopes": str(claims.get("scope") or "").split(),', 1),
('procurement_core/identity.py', '    if is_pro and not record.get("pro_active"):', '    if record.get("auth_type") == "oauth" and oauth.SCOPE_PRO not in record.get("oauth_scopes", []):\n        if requires_identity:\n            raise GateError(401, "Reauthorize with the pro scope to access procurement account tools.")\n        return None\n\n    if is_pro and not record.get("pro_active"):', 1),
('mcp-servers/canadabuys/mcp_tools.py', '    return tools\n', '    from procurement_core.openai_support import annotate_tools\n    return annotate_tools(tools)\n', 1),
('mcp-servers/canadabuys/server_http.py', '    return ListToolsResult(tools=get_mcp_tools())', '    from procurement_core.openai_support import OpenAIListToolsResult\n    return OpenAIListToolsResult(tools=get_mcp_tools())', 1),
('mcp-servers/canadabuys/server_http.py', '            is_error=True,\n        )', '            is_error=True,\n            _meta={"mcp/www_authenticate": [oauth.www_authenticate_challenge()]}\n            if exc.status_code == 401 else None,\n        )', 1),
]

def main():
    updated = {}
    for path, old, new, expected in EDITS:
        text = updated.get(path, (ROOT/path).read_text())
        if text.count(old) != expected:
            raise RuntimeError(f'Source changed: {path}; expected {expected} exact anchors. No files written.')
        updated[path] = text.replace(old, new)
    for path, content in updated.items():
        (ROOT/path).write_text(content)
    print('Prepared only:', ', '.join(sorted(updated)))

if __name__ == '__main__': main()
