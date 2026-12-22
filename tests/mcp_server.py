"""Small deterministic MCP fixture. Run with python3 -I, no external packages."""

import json
import sys


def reply(request):
    method = request["method"]
    if method == "initialize":
        result = {"protocolVersion": request["params"]["protocolVersion"],
                  "capabilities": {"tools": {}}, "serverInfo": {"name": "fixture", "version": "1"}}
    elif method == "tools/list":
        result = {"tools": [
            {"name": "double", "description": "Return twice the integer n.",
             "inputSchema": {"type": "object", "properties": {"n": {"type": "integer"}},
                             "required": ["n"], "additionalProperties": False}},
            {"name": "hidden", "inputSchema": {"type": "object"}}
        ]}
    elif method == "tools/call" and request["params"]["name"] == "double":
        number = request["params"]["arguments"]["n"]
        result = {"content": [{"type": "text", "text": "double=" + str(number * 2)}]}
    else:
        return {"jsonrpc": "2.0", "id": request["id"], "error": {"code": -32601, "message": "unknown"}}
    return {"jsonrpc": "2.0", "id": request["id"], "result": result}


if __name__ == "__main__":
    for line in sys.stdin:
        request = json.loads(line)
        if "id" in request:
            print(json.dumps(reply(request)), flush=True)
