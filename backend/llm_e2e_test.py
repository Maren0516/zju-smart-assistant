"""
真实 LLM 端到端测试：登录 → 聊天 → 看 LLM 是否自主调用 Tool → 拿到最终回答
"""
import json
import sys
import time
import urllib.request
import urllib.error


BASE = "http://127.0.0.1:8000/api"


def req(method, path, body=None, token=None):
    url = BASE + path
    data = json.dumps(body).encode("utf-8") if body else None
    r = urllib.request.Request(url, data=data, method=method)
    r.add_header("Content-Type", "application/json; charset=utf-8")
    if token:
        r.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        body = e.read()
        try:
            return e.code, json.loads(body)
        except Exception:
            return e.code, {"raw": body[:500].decode("utf-8", "replace")}


def section(t):
    print(f"\n{'='*70}\n  {t}\n{'='*70}")


def main():
    # 0) LLM info
    section("0) LLM 配置自检")
    # 先匿名拿不到，加个临时的 admin 登录
    code, ad = req("POST", "/auth/login", {"uid": "A90001", "password": "sso"})
    admin_token = ad["access_token"]
    code, info = req("GET", "/chat/llm/info", token=admin_token)
    print(f"  status={code}")
    for k, v in info.items():
        if k == "all_presets":
            print(f"  {k}: ({len(v)} presets)")
        else:
            print(f"  {k}: {v}")

    # 1) 学生登录
    section("1) 学生登录 (2023010101)")
    code, data = req("POST", "/auth/login", {"uid": "2023010101", "password": "sso"})
    token = data["access_token"]
    print(f"  status={code} user={data['user']['name']}")

    # 2) Function Calling 测试
    cases = [
        ("我这学期有什么课？", "应该调用 tool_academic_schedule"),
        ("查一下我的 GPA 和成绩", "应该调用 tool_score_query"),
        ("紫金港一楼今天中午吃什么？", "应该调用 tool_canteen_menu"),
        ("本科生选课是怎么规定的？", "应该调用 tool_knowledge_search"),
    ]
    for query, expected in cases:
        section(f"2) Chat: {query}")
        print(f"  预期: {expected}")
        t0 = time.perf_counter()
        code, chat = req("POST", "/chat", {"query": query}, token=token)
        dt = (time.perf_counter() - t0) * 1000
        print(f"  status={code} 总耗时={dt:.0f}ms")
        print(f"  skill_used = {chat.get('skill_used')}")
        print(f"  tools_used = {chat.get('tools_used')}")
        print(f"  steps      = {len(chat.get('steps', []))}")
        if chat.get('knowledge_hits'):
            print(f"  kb_hits    = {[h['title'] for h in chat['knowledge_hits']]}")
        print(f"  reply ({len(chat['reply'])} chars):")
        for line in chat['reply'].split('\n')[:8]:
            print(f"    {line}")

    section("✅ 真实 LLM 端到端完成")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ 异常: {e}", file=sys.stderr)
        sys.exit(1)
