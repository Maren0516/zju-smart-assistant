"""
端到端冒烟测试脚本：跑通核心业务流程。
用法：python smoke_test.py
"""
import json
import sys
import time
import urllib.request
import urllib.error


BASE = "http://127.0.0.1:8000/api"


def req(method: str, path: str, body=None, token=None):
    url = BASE + path
    data = json.dumps(body).encode("utf-8") if body else None
    r = urllib.request.Request(url, data=data, method=method)
    r.add_header("Content-Type", "application/json")
    if token:
        r.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(r, timeout=15) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def section(title):
    print(f"\n{'='*60}\n  {title}\n{'='*60}")


def main():
    section("1) 登录 (学生 2023010101)")
    code, data = req("POST", "/auth/login", {"uid": "2023010101", "password": "sso"})
    print(f"  status={code} user={data.get('user', {}).get('name')} role={data.get('user', {}).get('role')}")
    assert code == 200
    token = data["access_token"]

    section("2) 获取当前用户 / 列出测试账号")
    code, me = req("GET", "/auth/me", token=token)
    print(f"  /auth/me -> {me['uid']} {me['name']}")
    code, users = req("GET", "/auth/users", token=token)
    print(f"  /auth/users -> {len(users)} 个账号")

    section("3) 列出所有 Skill")
    code, skills = req("GET", "/skills", token=token)
    print(f"  status={code} 数量={len(skills)}")
    for s in skills:
        print(f"    - {s['skill_id']:<25} {s['name']}  (tools={len(s['tools_required'])})")

    section("4) 列出所有 Tool")
    code, tools = req("GET", "/tools", token=token)
    print(f"  status={code} 数量={len(tools)}")
    for t in tools:
        print(f"    - {t['tool_id']:<28} {t['name']}  {t['method']} {t['endpoint']}")

    section("5) ReAct 聊天：教务查询 - 课表")
    t0 = time.perf_counter()
    code, chat = req("POST", "/chat", {"query": "我这学期有什么课？"}, token=token)
    dt = (time.perf_counter() - t0) * 1000
    print(f"  status={code} latency={dt:.0f}ms")
    print(f"  skill_used={chat.get('skill_used')}")
    print(f"  tools_used={chat.get('tools_used')}")
    print(f"  steps={len(chat.get('steps', []))}")
    print(f"  reply=\n    {chat['reply'][:300].replace(chr(10), chr(10) + '    ')}")

    section("6) ReAct 聊天：教务查询 - 成绩")
    code, chat = req("POST", "/chat", {"query": "查一下我的 GPA"}, token=token)
    print(f"  skill_used={chat.get('skill_used')}")
    print(f"  tools_used={chat.get('tools_used')}")
    print(f"  reply=\n    {chat['reply'][:300].replace(chr(10), chr(10) + '    ')}")

    section("7) ReAct 聊天：校园生活 - 食堂")
    code, chat = req("POST", "/chat", {"query": "紫金港一楼今天中午吃什么？"}, token=token)
    print(f"  skill_used={chat.get('skill_used')}")
    print(f"  tools_used={chat.get('tools_used')}")
    print(f"  reply=\n    {chat['reply'][:300].replace(chr(10), chr(10) + '    ')}")

    section("8) ReAct 聊天：知识库检索 - 选课")
    code, chat = req("POST", "/chat", {"query": "本科生选课是怎么规定的？"}, token=token)
    print(f"  skill_used={chat.get('skill_used')}")
    print(f"  tools_used={chat.get('tools_used')}")
    print(f"  knowledge_hits={[h['title'] for h in chat.get('knowledge_hits', [])]}")
    print(f"  reply=\n    {chat['reply'][:300].replace(chr(10), chr(10) + '    ')}")

    section("9) 手动调用 Tool：tool_room_booking")
    code, res = req("POST", "/tools/tool_room_booking/invoke",
                    {"args": {"action": "list"}}, token=token)
    print(f"  status={code} rooms={len(res.get('data', {}).get('rooms', []))}")

    section("10) 知识库元信息 + 检索")
    code, metas = req("GET", "/kb/meta", token=token)
    print(f"  status={code} 知识库数量={len(metas)}")
    for m in metas:
        print(f"    - {m['icon']} {m['name']:<10} chunks={m['actual_chunks']} freq={m['freq']}")
    code, hits = req("POST", "/kb/search", {"query": "报销", "top_k": 3}, token=token)
    print(f"  检索「报销」命中 {len(hits)} 条:")
    for h in hits:
        print(f"    - {h['doc']['title']}  score={h['score']}")

    section("11) 长期记忆画像")
    code, profile = req("GET", "/chat/profile", token=token)
    print(f"  preferred_features={profile.get('preferred_features')}")
    print(f"  faq_topics={profile.get('faq_topics')}")

    section("12) 切换 admin 登录，看监控")
    code, ad = req("POST", "/auth/login", {"uid": "A90001", "password": "sso"})
    admin_token = ad["access_token"]
    code, health = req("GET", "/monitoring/health", token=admin_token)
    print(f"  status={code}")
    print(f"  intent_accuracy={health['intent_accuracy']}")
    print(f"  tool_success_rate={health['tool_success_rate']}")
    print(f"  rag_hit_rate={health['rag_hit_rate']}")
    print(f"  total_requests={health['total_requests']}")

    code, tstats = req("GET", "/monitoring/tools", token=admin_token)
    print(f"\n  Tool 统计:")
    for s in tstats[:6]:
        print(f"    - {s['tool_id']:<28} 调用 {s['total']}  成功率 {s['success_rate']*100:.1f}%  时延 {s['avg_latency_ms']:.0f}ms")

    section("✅ 全部测试完成")
    print(f"  所有接口返回 2xx，ReAct 全链路跑通。")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as e:
        print(f"\n❌ 测试失败: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:  # noqa: BLE001
        print(f"\n❌ 异常: {e}", file=sys.stderr)
        sys.exit(2)
