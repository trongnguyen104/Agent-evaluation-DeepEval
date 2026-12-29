"""
agent.py (Tool-calling agent)
------------------------------
Agent nhan cau hoi ngon ngu tu nhien, chon 1 trong 3 tool (weather / calculate /
lookup_order), goi tool, roi dung ket qua de sinh cau tra loi.

Co 2 che do dinh tuyen (routing):
  - "llm": dung Anthropic Claude native tool-use (function calling that) - chinh xac
    hon, phan anh dung agent thuc te, nhung can ANTHROPIC_API_KEY.
  - "rule": fallback bang regex/keyword don gian - KHONG can API key, dam bao
    script script_run_agents.py va test luon chay duoc de demo/CI.

Ket qua tra ve ToolAgentResult co ca actual_output va tools_called (danh sach
ToolCall cua DeepEval) de map truc tiep vao LLMTestCase.tools_called.
"""
from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import ANTHROPIC_API_KEY  # noqa: E402
from agents.tool_agent.tools import TOOL_REGISTRY, calculate, get_weather, lookup_order  # noqa: E402

SYSTEM_PROMPT = (
    "Ban la tro ly co the goi 3 cong cu: get_weather(city), calculate(expression), "
    "lookup_order(order_id). Chon dung MOT cong cu phu hop voi yeu cau cua nguoi dung "
    "roi tra loi ngan gon dua tren ket qua tra ve. Neu khong can cong cu nao, tra loi "
    "truc tiep."
)

ANTHROPIC_TOOL_SCHEMA = [
    {
        "name": "get_weather",
        "description": "Tra thoi tiet hien tai cua mot thanh pho.",
        "input_schema": {
            "type": "object",
            "properties": {"city": {"type": "string", "description": "Ten thanh pho"}},
            "required": ["city"],
        },
    },
    {
        "name": "calculate",
        "description": "Tinh gia tri mot bieu thuc so hoc (vi du: '12 * (3 + 4)').",
        "input_schema": {
            "type": "object",
            "properties": {"expression": {"type": "string"}},
            "required": ["expression"],
        },
    },
    {
        "name": "lookup_order",
        "description": "Tra cuu trang thai don hang theo ma don hang (vi du DH1001).",
        "input_schema": {
            "type": "object",
            "properties": {"order_id": {"type": "string"}},
            "required": ["order_id"],
        },
    },
]


@dataclass
class ToolCallRecord:
    name: str
    input_parameters: Dict[str, Any] = field(default_factory=dict)
    output: Optional[Any] = None


@dataclass
class ToolAgentResult:
    input: str
    actual_output: str
    tools_called: List[ToolCallRecord] = field(default_factory=list)
    routing_mode: str = "rule"


# ----------------------------------------------------------------------
# Che do rule-based (khong can API key)
# ----------------------------------------------------------------------
_ORDER_ID_PATTERN = re.compile(r"\bDH\d{3,6}\b", re.IGNORECASE)
# Bat bieu thuc so hoc: cho phep chu so, dau +-*/(), ngoac, khoang trang.
# Bat dau bang "(" hoac "-" hoac chu so (de khong mat dau "-" dau bieu thuc
# am, vi du "-15 + 7"), ket thuc bang chu so hoac ")".
_CALC_PATTERN = re.compile(r"[\(\-]?\s*\d[\d\.\s\+\-\*\/\(\)%]*[\d\)]|\d")
# Cac cum tu "chia cho X" o dang chu, phai quy doi ve ky hieu "/" TRUOC khi
# ap dung _CALC_PATTERN, neu khong regex so hoc se chi bat duoc so dung le.
_WORD_OP_PATTERNS = [
    (re.compile(r"chia\s+cho\s+0\b", re.IGNORECASE), " / 0 "),
    (re.compile(r"chia\s+cho\b", re.IGNORECASE), " / "),
    (re.compile(r"\bchia\b", re.IGNORECASE), " / "),
    (re.compile(r"nhan\s+voi\b", re.IGNORECASE), " * "),
    (re.compile(r"cong\s+them\b", re.IGNORECASE), " + "),
    (re.compile(r"\btru\s+di\b", re.IGNORECASE), " - "),
]
_WEATHER_KEYWORDS = ["thoi tiet", "nhiet do", "troi", "mua", "nang"]
_CALC_KEYWORDS = ["tinh", "bang bao nhieu", "ket qua", "cong", "tru", "nhan", "chia"]
_ORDER_KEYWORDS = ["don hang", "don hang", "ma don", "trang thai don"]

# Danh sach thanh pho da biet (khong dau, lower) -> uu tien khop truoc khi
# dung regex, vi tieng Viet khong dau rat kho tach "ten rieng" khoi "tu hoi"
# chi bang quy tac ngu phap don gian.
_KNOWN_CITIES_NO_ACCENT = {
    "ha noi": "Ha Noi",
    "hanoi": "Ha Noi",
    "ho chi minh": "Ho Chi Minh",
    "tp hcm": "TP HCM",
    "sai gon": "Ho Chi Minh",
    "da nang": "Da Nang",
}


def _strip_accents(text: str) -> str:
    import unicodedata

    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(c for c in nfkd if not unicodedata.combining(c)).lower()


# Tu hoi/tu dem thuong dung ngay sau ten thanh pho trong cau hoi thoi tiet.
# Dung de cat bo PHAN DUOI cua cum bat duoc boi regex vi tri, de tranh dinh
# tu hoi vao ten thanh pho (vi du "Can Tho hom nay" -> chi lay "Can Tho").
# Day la gioi han that cua cach tiep can rule-based: khong co danh sach
# thanh pho day du thi khong the phan biet 100% "ten rieng" voi "tu hoi"
# chi bang quy tac ngu phap, nen danh sach nay CAN duoc rieng ra va mo rong
# dan khi phat hien them case sai (xem reports/baseline de biet vi du that
# da phat hien: TOOL-004).
_WEATHER_TRAILING_STOPWORDS = {
    "hom", "nay", "bay", "gio", "hien", "tai", "dang", "the", "nao",
    "ra", "sao", "nhu", "la", "gi", "khong", "co", "duoc",
}


def _route_rule_based(query: str) -> ToolAgentResult:
    q_lower = query.lower()

    order_match = _ORDER_ID_PATTERN.search(query)
    if order_match or any(k in q_lower for k in _ORDER_KEYWORDS):
        order_id = order_match.group(0) if order_match else ""
        if not order_id:
            return ToolAgentResult(
                input=query,
                actual_output="Ban vui long cho biet ma don hang (vi du DH1001) de tra cuu.",
                tools_called=[],
            )
        res = lookup_order(order_id)
        call = ToolCallRecord(name="lookup_order", input_parameters={"order_id": order_id}, output=res)
        if res["ok"]:
            d = res["data"]
            answer = f"Don hang {d['order_id']} ({d['item']}): trang thai '{d['status']}'"
            if d["eta_days"]:
                answer += f", du kien con {d['eta_days']} ngay."
        else:
            answer = res["error"]
        return ToolAgentResult(input=query, actual_output=answer, tools_called=[call])

    if any(k in q_lower for k in _WEATHER_KEYWORDS):
        # Uu tien 1: khop voi danh sach thanh pho da biet (dang tin cay nhat).
        q_noaccent = _strip_accents(query)
        matched_city = next(
            (display for key, display in _KNOWN_CITIES_NO_ACCENT.items() if key in q_noaccent),
            None,
        )
        if matched_city:
            city = matched_city
        else:
            # Uu tien 2: cum sau tu khoa vi tri ("o"/"ở"/"tai"/"tại"), bat toi
            # da 3 tu DE TOKEN HOA, roi loc bo tung tu dem/tu hoi o CUOI cum
            # (xem _WEATHER_TRAILING_STOPWORDS) thay vi loc theo cum co dinh -
            # cach nay xu ly dung ca cau khong nam trong danh sach cum da biet
            # truoc (vi du da sua loi that: "Can Tho hom nay" -> "Can Tho").
            city_match = re.search(
                r"(?:\bở\b|\bo\b|\btại\b|\btai\b)\s+([a-zA-ZÀ-ỹ]+(?:\s+[a-zA-ZÀ-ỹ]+){0,2})",
                query.strip(),
                re.IGNORECASE,
            )
            if city_match:
                tokens = city_match.group(1).strip().split()
                # Cat tu CUOI cum neu la stop-word, lap lai toi khi con lai
                # it nhat 1 tu hoac het stop-word o cuoi.
                while len(tokens) > 1 and _strip_accents(tokens[-1]) in _WEATHER_TRAILING_STOPWORDS:
                    tokens.pop()
                city = " ".join(tokens)
            else:
                city = query
        res = get_weather(city)
        call = ToolCallRecord(name="get_weather", input_parameters={"city": city}, output=res)
        if res["ok"]:
            d = res["data"]
            answer = f"Thoi tiet tai {d['city']}: {d['temp_c']}°C, {d['condition']}."
        else:
            answer = res["error"]
        return ToolAgentResult(input=query, actual_output=answer, tools_called=[call])

    if any(k in q_lower for k in _CALC_KEYWORDS) and _CALC_PATTERN.search(query):
        # B1: quy doi cac cum "chia cho", "nhan voi"... (chu) ve ky hieu toan hoc,
        # PHAI lam truoc khi tim _CALC_PATTERN, neu khong bieu thuc dang chu se
        # bi regex bo qua phan "chia cho" va chi con lai so le.
        normalized_query = query
        for pattern, replacement in _WORD_OP_PATTERNS:
            normalized_query = pattern.sub(replacement, normalized_query)

        expr_match = _CALC_PATTERN.search(normalized_query)
        expr = expr_match.group(0).strip() if expr_match else ""
        res = calculate(expr)
        call = ToolCallRecord(name="calculate", input_parameters={"expression": expr}, output=res)
        if res["ok"]:
            answer = f"Ket qua: {expr} = {res['data']['result']}"
        else:
            answer = res["error"]
        return ToolAgentResult(input=query, actual_output=answer, tools_called=[call])

    return ToolAgentResult(
        input=query,
        actual_output="Xin loi, toi chi ho tro tra thoi tiet, tinh toan, hoac tra cuu don hang.",
        tools_called=[],
    )


# ----------------------------------------------------------------------
# Che do LLM native tool-use (can ANTHROPIC_API_KEY)
# ----------------------------------------------------------------------
def _route_with_llm(query: str) -> ToolAgentResult:
    import anthropic

    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    messages = [{"role": "user", "content": query}]
    tools_called: List[ToolCallRecord] = []

    response = client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=600,
        system=SYSTEM_PROMPT,
        tools=ANTHROPIC_TOOL_SCHEMA,
        messages=messages,
    )

    # Vong lap xu ly tool_use (toi da 1 vong vi demo chi can 1 tool/cau hoi)
    if response.stop_reason == "tool_use":
        tool_block = next(b for b in response.content if b.type == "tool_use")
        tool_name = tool_block.name
        tool_input = tool_block.input
        tool_fn = TOOL_REGISTRY[tool_name]
        tool_result = tool_fn(**tool_input)
        tools_called.append(ToolCallRecord(name=tool_name, input_parameters=tool_input, output=tool_result))

        messages.append({"role": "assistant", "content": response.content})
        messages.append(
            {
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": tool_block.id,
                        "content": json.dumps(tool_result, ensure_ascii=False),
                    }
                ],
            }
        )
        final = client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=400,
            system=SYSTEM_PROMPT,
            tools=ANTHROPIC_TOOL_SCHEMA,
            messages=messages,
        )
        answer = "".join(b.text for b in final.content if hasattr(b, "text"))
    else:
        answer = "".join(b.text for b in response.content if hasattr(b, "text"))

    return ToolAgentResult(input=query, actual_output=answer, tools_called=tools_called, routing_mode="llm")


class ToolAgent:
    def __init__(self, mode: str = "auto"):
        """mode: 'auto' (dung llm neu co key, nguoc lai rule), 'llm', hoac 'rule'."""
        if mode == "auto":
            self.mode = "llm" if ANTHROPIC_API_KEY else "rule"
        else:
            self.mode = mode

    def ask(self, query: str) -> ToolAgentResult:
        if self.mode == "llm":
            return _route_with_llm(query)
        result = _route_rule_based(query)
        result.routing_mode = "rule"
        return result


if __name__ == "__main__":
    agent = ToolAgent()
    print("routing mode:", agent.mode)
    for q in [
        "Thoi tiet o Ha Noi hom nay the nao?",
        "Tinh gium (12 + 8) * 3 - 5 / 2 bang bao nhieu",
        "Don hang DH1002 dang o dau roi?",
    ]:
        r = agent.ask(q)
        print(f"\nQ: {q}\nA: {r.actual_output}\ntools_called: {r.tools_called}")
