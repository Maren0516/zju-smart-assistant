"""
SSE 流式端点测试：看每个 event 类型 + 累积 token。
"""
import json
import time
import urllib.request


BASE = "http://127.0.0.1:8000"


def login(uid: str) -> str:
    r = urllib.request.urlopen(urllib.request.Request(
        f"{BASE}/api/auth/login",
        data=json.dumps({"uid": uid, "password": "sso"}).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    ), timeout=15)
    return json.loads(r.read())["access_token"]


def sse_chat(token: str, query: str):
    print(f"\n--- query: {query} ---")
    req = urllib.request.Request(
        f"{BASE}/api/chat/stream",
        data=json.dumps({"query": query}).encode("utf-8"),
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "Authorization": f"Bearer {token}",
        },
        method="POST",
    )
    start = time.perf_counter()
    resp = urllib.request.urlopen(req, timeout=120)
    current_event = None
    buf_text = ""
    tool_names = []
    skill = ""
    latency = 0
    model = ""
    for raw in resp:
        line = raw.decode("utf-8", "replace").rstrip("\n")
        if line.startswith("event:"):
            current_event = line[6:].strip()
        elif line.startswith("data:"):
            payload = line[5:].strip()
            if not payload:
                continue
            try:
                obj = json.loads(payload)
            except json.JSONDecodeError:
                continue
            if current_event == "meta":
                print(f"  [meta] session={obj['session_id']}")
            elif current_event == "step":
                tcs = obj["step"].get("tool_calls", [])
                iter_no = obj["step"]["iter"]
                finish = obj["step"]["finish_reason"]
                print(f"  [step iter={iter_no}] finish={finish} tool_calls={[t['name'] for t in tcs]}")
                if tcs:
                    tool_names.extend(t["name"] for t in tcs)
            elif current_event == "tool_call":
                print(f"  [tool_call] {[t['name'] for t in obj['tool_calls']]}")
            elif current_event == "token":
                buf_text += obj["text"]
            elif current_event == "done":
                skill = obj.get("skill_used", "")
                latency = obj.get("latency_ms", 0)
                model = obj.get("llm_model", "")
                print(f"  [done] skill={skill} latency={latency}ms model={model}")
                if obj.get("tools_used"):
                    tool_names = obj["tools_used"]
            elif current_event == "error":
                print(f"  [ERROR] {obj}")

    total = (time.perf_counter() - start) * 1000
    print(f"  [stream-end] wall={total:.0f}ms, tokens={len(buf_text)}, tools={tool_names}")
    print(f"  reply ({len(buf_text)} chars):")
    for line in buf_text.split("\n")[:8]:
        print(f"    {line}")


def main():
    print("===== SSE 流式端点测试 =====")
    token = login("2023010101")
    print(f"登录 OK, token={token[:20]}...")
    sse_chat(token, "我这学期有什么课？")
    sse_chat(token, "紫金港一楼今天中午吃什么？")
    print("\n===== 完成 =====")


if __name__ == "__main__":
    main()
