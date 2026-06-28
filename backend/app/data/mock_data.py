"""
集中管理 mock 数据：
- 用户库（SSO 用）
- 课表 / 成绩 / 考勤
- OA 流程 / 通知
- 图书馆 / 场地 / 食堂
- 知识库初始文档（kb_policy 等）
"""
from __future__ import annotations
from datetime import datetime, timedelta
from typing import Any, Dict, List

from app.models.schemas import KBDocument, User


# ============== 用户 ==============

MOCK_USERS: Dict[str, User] = {
    "2023010101": User(
        uid="2023010101",
        name="林一帆",
        role="student",
        department="计算机科学与技术",
        college="计算机学院",
        email="linyf@zju.edu.cn",
    ),
    "2023010102": User(
        uid="2023010102",
        name="陈思琪",
        role="student",
        department="软件工程",
        college="计算机学院",
        email="chensq@zju.edu.cn",
    ),
    "T20180055": User(
        uid="T20180055",
        name="张建国",
        role="teacher",
        department="计算机科学与技术",
        college="计算机学院",
        email="zhangjg@zju.edu.cn",
    ),
    "T20180056": User(
        uid="T20180056",
        name="李慧敏",
        role="teacher",
        department="数学",
        college="数学科学学院",
        email="lihm@zju.edu.cn",
    ),
    "A90001": User(
        uid="A90001",
        name="王伟",
        role="admin",
        department="信息中心",
        college="校机关",
        email="wangw@zju.edu.cn",
    ),
    "S30001": User(
        uid="S30001",
        name="赵敏",
        role="staff",
        department="教务处",
        college="校机关",
        email="zhaom@zju.edu.cn",
    ),
}


# ============== 教务数据 ==============

def schedule_for(uid: str, semester: str = "2025-2026-2") -> List[Dict[str, Any]]:
    """根据 uid 返回课表。"""
    if uid.startswith("T"):
        # 教师视角：本学期主讲课程
        return [
            {"day": "周一", "time": "08:00-09:40", "name": "数据结构（授课）", "room": "3-201", "weeks": "1-16"},
            {"day": "周三", "time": "10:00-11:40", "name": "算法设计（授课）", "room": "3-305", "weeks": "1-16"},
            {"day": "周五", "time": "14:00-15:40", "name": "研究生讨论班", "room": "教7-302", "weeks": "1-16"},
        ]
    base = [
        {"day": "周一", "time": "08:00-09:40", "name": "软件工程", "room": "3-201", "weeks": "1-16"},
        {"day": "周二", "time": "10:00-11:40", "name": "操作系统", "room": "3-205", "weeks": "1-16"},
        {"day": "周三", "time": "14:00-15:40", "name": "计算机网络", "room": "教2-105", "weeks": "1-16"},
        {"day": "周四", "time": "08:00-09:40", "name": "数据结构", "room": "3-302", "weeks": "1-16"},
        {"day": "周五", "time": "10:00-11:40", "name": "高等数学（下）", "room": "教1-201", "weeks": "1-16"},
    ]
    if uid == "2023010102":
        base.append({"day": "周五", "time": "14:00-15:40", "name": "人工智能导论", "room": "3-401", "weeks": "1-16"})
    return base


SCORES_DB: Dict[str, List[Dict[str, Any]]] = {
    "2023010101": [
        {"course_name": "数据结构",        "credit": 3.0, "score": 92, "grade_point": 4.0, "teacher": "张建国"},
        {"course_name": "高等数学（下）",  "credit": 4.0, "score": 85, "grade_point": 3.7, "teacher": "李慧敏"},
        {"course_name": "软件工程",        "credit": 3.0, "score": 88, "grade_point": 3.7, "teacher": "王立新"},
        {"course_name": "计算机网络",      "credit": 3.0, "score": 90, "grade_point": 3.7, "teacher": "刘洋"},
        {"course_name": "操作系统",        "credit": 4.0, "score": 87, "grade_point": 3.7, "teacher": "陈锋"},
    ],
    "2023010102": [
        {"course_name": "数据结构",        "credit": 3.0, "score": 78, "grade_point": 3.0, "teacher": "张建国"},
        {"course_name": "高等数学（下）",  "credit": 4.0, "score": 81, "grade_point": 3.3, "teacher": "李慧敏"},
        {"course_name": "软件工程",        "credit": 3.0, "score": "未出分", "grade_point": 0, "teacher": "王立新"},
    ],
}

ATTENDANCE_DB: Dict[str, List[Dict[str, Any]]] = {
    "2023010101": [
        {"date": "2026-06-23", "course": "数据结构",     "status": "出勤", "checkin_time": "08:01"},
        {"date": "2026-06-24", "course": "操作系统",     "status": "出勤", "checkin_time": "10:00"},
        {"date": "2026-06-25", "course": "计算机网络",   "status": "迟到", "checkin_time": "14:12"},
        {"date": "2026-06-26", "course": "软件工程",     "status": "请假", "checkin_time": "-"},
    ],
}


# ============== OA / 通知 ==============

OA_TEMPLATES = [
    {"id": "tpl_leave",      "name": "请假申请",   "form_fields": ["开始日期", "结束日期", "请假类型", "事由"]},
    {"id": "tpl_off_campus", "name": "离校申请",   "form_fields": ["目的地", "出发日期", "返回日期", "紧急联系人"]},
    {"id": "tpl_certificate","name": "在读证明开具","form_fields": ["证明类型", "用途", "份数"]},
    {"id": "tpl_reimburse",  "name": "经费报销",   "form_fields": ["项目编号", "金额", "发票张数", "事由"]},
    {"id": "tpl_room_book",  "name": "场地预约",   "form_fields": ["场地", "日期", "时段", "用途"]},
]

OA_RECORDS = [
    {"record_id": "OA202606001", "uid": "2023010101", "title": "2026暑期离校申请", "status": "已通过", "submitted_at": "2026-06-12"},
    {"record_id": "OA202606015", "uid": "2023010102", "title": "请假申请（病假1天）", "status": "审批中", "submitted_at": "2026-06-20"},
]


# ============== 图书馆 / 场地 / 食堂 ==============

LIBRARY_BOOKS = [
    {"id": "B001", "title": "算法导论（第四版）", "author": "Cormen", "available": 3, "location": "三楼 T区"},
    {"id": "B002", "title": "深入理解计算机系统",   "author": "Bryant", "available": 5, "location": "三楼 T区"},
    {"id": "B003", "title": "人工智能：一种现代的方法", "author": "Russell", "available": 2, "location": "四楼 AI区"},
    {"id": "B004", "title": "概率论基础",          "author": "Durrett", "available": 4, "location": "二楼 数学区"},
    {"id": "B005", "title": "设计模式",           "author": "GoF",    "available": 1, "location": "三楼 T区"},
]

ROOMS = [
    {"room_id": "A101", "name": "学术报告厅 A101", "capacity": 200, "available_slots": ["周一 14:00", "周三 19:00"]},
    {"room_id": "B205", "name": "研讨间 B205",     "capacity": 12,  "available_slots": ["周二 19:00", "周四 20:00"]},
    {"room_id": "C301", "name": "舞蹈排练厅 C301", "capacity": 30,  "available_slots": ["周五 18:00"]},
]

CANTEEN_MENU = {
    "紫金港·一楼": {
        "breakfast": ["小笼包", "豆浆", "茶叶蛋", "皮蛋瘦肉粥"],
        "lunch":     ["红烧肉", "清炒时蔬", "番茄鸡蛋", "米饭"],
        "dinner":    ["麻辣香锅", "酸菜鱼", "蒸蛋", "炒饭"],
    },
    "紫金港·二楼": {
        "breakfast": ["肉夹馍", "胡辣汤", "油条"],
        "lunch":     ["黄焖鸡米饭", "兰州拉面", "麻辣烫"],
        "dinner":    ["石锅拌饭", "烤鱼", "韩式炸鸡"],
    },
    "紫金港·清真": {
        "breakfast": ["牛肉包", "豆浆"],
        "lunch":     ["大盘鸡", "手抓饭"],
        "dinner":    ["烤馕", "羊肉汤"],
    },
}


# ============== 知识库初始文档 ==============

def seed_kb_documents() -> List[KBDocument]:
    now = datetime.utcnow()
    docs = [
        KBDocument(
            doc_id="p_001",
            title="本科生选课与退课管理办法（2025修订）",
            content=(
                "本科生选课分三轮进行：预选、正选、补退选。每学期最多选 30 学分，"
                "最少不低于 12 学分。退课需在补退选结束前完成，逾期不再受理。"
                "课程冲突、跨校区选课需提前在教务系统提交特殊申请。"
            ),
            source="教务处",
            kb="kb_policy",
            updated_at=now,
            permission_tag=["student", "teacher", "admin", "staff"],
        ),
        KBDocument(
            doc_id="p_002",
            title="研究生学业奖学金评定办法",
            content=(
                "研究生学业奖学金分三等：一等 12000 元 / 年，二等 8000 元，三等 4000 元。"
                "评定依据包括课程成绩（占 60%）、科研成果（占 30%）、社会服务（占 10%）。"
            ),
            source="研究生院",
            kb="kb_policy",
            updated_at=now,
            permission_tag=["student", "teacher", "admin"],
        ),
        KBDocument(
            doc_id="t_001",
            title="2025级计算机学院培养方案",
            content=(
                "本方案适用于 2025 级计算机学院本科生。应修学分 160，其中通识 40、"
                "学科基础 50、专业核心 45、实践环节 25。"
                "数据结构、操作系统、计算机网络为专业核心必修。"
            ),
            source="计算机学院",
            kb="kb_teaching",
            updated_at=now,
            permission_tag=["student", "teacher", "admin"],
        ),
        KBDocument(
            doc_id="t_002",
            title="选课指南：从零开始不踩坑",
            content=(
                "选课前请先确认培养方案要求；优先选择本专业必修课；"
                "通识课建议在第一学年完成；跨学院选修需提前查看是否有名额。"
            ),
            source="教务处",
            kb="kb_teaching",
            updated_at=now,
            permission_tag=["student", "teacher"],
        ),
        KBDocument(
            doc_id="f_001",
            title="如何申请成绩单？",
            content=(
                "在校生可在自助打印机刷校园卡打印；也可在 OA 提交《在读证明开具》申请，"
                "注明份数与用途，1-3 个工作日内由教务员审核盖章。"
            ),
            source="FAQ 库",
            kb="kb_faq",
            updated_at=now,
            permission_tag=["student", "teacher", "admin", "staff"],
        ),
        KBDocument(
            doc_id="f_002",
            title="校园卡丢失怎么办？",
            content=(
                "1. 立即在「校园卡服务」公众号挂失；2. 持身份证到紫金港校区一楼大厅补办；"
                "3. 工本费 20 元，余额自动转至新卡。"
            ),
            source="FAQ 库",
            kb="kb_faq",
            updated_at=now,
            permission_tag=["student", "teacher", "staff", "admin"],
        ),
        KBDocument(
            doc_id="c_001",
            title="图书馆开放时间与借阅规则",
            content=(
                "紫金港基础图书馆周一至周日 7:00-22:30 开放，借阅上限 10 本 / 30 天。"
                "研究生借阅上限 20 本 / 60 天。研讨间需提前 24 小时在图书馆系统预约。"
            ),
            source="图书馆",
            kb="kb_campus",
            updated_at=now,
            permission_tag=["student", "teacher", "staff", "admin"],
        ),
        KBDocument(
            doc_id="c_002",
            title="紫金港校区食堂分布",
            content=(
                "紫金港共有 4 个食堂：一楼大众餐厅、二楼风味餐厅、清真餐厅、"
                "紫金港·学园。营业时间 06:30-21:00，支持校园卡与移动支付。"
            ),
            source="后勤集团",
            kb="kb_campus",
            updated_at=now,
            permission_tag=["student", "teacher", "staff", "admin"],
        ),
        KBDocument(
            doc_id="r_001",
            title="科研经费报销操作指引",
            content=(
                "登录科研管理系统 → 选择项目 → 上传发票（PDF/图片）→ 填写事由与金额 → "
                "提交至财务审核。3 万元以下由项目负责人审批，3 万元以上需院系负责人复核。"
            ),
            source="科研院",
            kb="kb_research",
            updated_at=now,
            permission_tag=["teacher", "admin"],
        ),
        KBDocument(
            doc_id="r_002",
            title="国家自然科学基金申报时间表",
            content=(
                "每年 3 月发布指南，4-5 月单位内部评审，6 月提交正式申报书，"
                "8 月公布评审结果。申请人需先在科研系统完成伦理审查与预算编制。"
            ),
            source="科研院",
            kb="kb_research",
            updated_at=now,
            permission_tag=["teacher", "admin"],
        ),
        KBDocument(
            doc_id="a_001",
            title="关于暑假期间图书馆开放安排的通知",
            content=(
                "暑假期间（7月10日-8月28日）紫金港基础图书馆开放时间调整为："
                "周一至周五 8:00-18:00，周末闭馆。研讨间暂停预约。"
            ),
            source="图书馆 OA",
            kb="kb_announcements",
            updated_at=now,
            permission_tag=["student", "teacher", "staff", "admin"],
        ),
        KBDocument(
            doc_id="a_002",
            title="2026 秋季学期校历发布",
            content=(
                "2026 秋季学期共 18 周，9 月 7 日正式上课，1 月 16 日开始考试周。"
                "国庆假期 10 月 1-7 日放假调休安排详见校历附件。"
            ),
            source="教务处 OA",
            kb="kb_announcements",
            updated_at=now,
            permission_tag=["student", "teacher", "staff", "admin"],
        ),
    ]
    return docs


KB_LIST_META = [
    {"kb": "kb_policy",       "name": "规章制度",   "count": 800,  "freq": "学期初 + 按需", "icon": "📜"},
    {"kb": "kb_teaching",     "name": "教学资料",   "count": 300,  "freq": "每学年",       "icon": "📚"},
    {"kb": "kb_faq",          "name": "FAQ 问答",   "count": 500,  "freq": "每月",         "icon": "❓"},
    {"kb": "kb_campus",       "name": "校园生活",   "count": 200,  "freq": "季度",         "icon": "🏫"},
    {"kb": "kb_research",     "name": "科研支持",   "count": 150,  "freq": "按需",         "icon": "🔬"},
    {"kb": "kb_announcements","name": "通知公告",   "count": "动态", "freq": "实时",        "icon": "📣"},
]
