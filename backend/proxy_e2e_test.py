"""通过前端 dev server 代理（5173 → 8000）跑一次真实流式聊天。"""
import json
import time
import urllib.request

PROXY = "http://127.0.0.1:5173"


def main():
    # 登录
    r = urllib.request.urlopen(urllib.request.Request(
        f"{PROXY}/api/auth/login",
        data=json.dumps({"uid": "2023010101", "password": "sso"}).encode(),
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    ), timeout=10)
    token = json.loads(r.read())["access_token"]
    print(f"✓ 登录成功 token={token[:20]}...")

    # 发起流式聊天
    print("\n--- 流式聊天：「查 GPA + 数据结构分数」---")
    req = urllib.request.Request(
        f"{PROXY}/api/chat/stream",
        data=json.dumps({"query": "帮我查一下我这学期的 GPA，并告诉我数据结构考了多少分"}).encode(),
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
    tool_count = 0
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
            if current_event == "step":
                tcs = obj["step"].get("tool_calls", [])
                print(f"  [step iter={obj['step']['iter']}] finish={obj['step']['finish_reason']} tool_calls={[t['name'] for t in tcs]}")
            elif current_event == "tool_call":
                for tc in obj["tool_calls"]:
                    print(f"  [tool_call] {tc['name']} args={tc['arguments']}")
                    tool_count += 1
            elif current_event == "token":
                buf_text += obj["text"]
            elif current_event == "done":
                print(f"  [done] skill={obj.get('skill_used')} latency={obj.get('latency_ms')}ms model={obj.get('llm_model')}")
                if obj.get("tools_used"):
                    print(f"         tools={obj['tools_used']}")

    total = (time.perf_counter() - start) * 1000
    print(f"\n✓ 流式结束 wall={total:.0f}ms tokens={len(buf_text)} chars tool_calls={tool_count}")
    print(f"\n最终回复 ({len(buf_text)} 字符):")
    print(buf_text)


if __name__ == "__main__":
    main()
