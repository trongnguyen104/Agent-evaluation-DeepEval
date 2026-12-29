"""
tools.py
--------
Dinh nghia 3 tool cho tool-calling agent:
  1. get_weather(city)      - tra thoi tiet. Dung OpenWeatherMap neu co key,
                               khong thi dung bang mock co dinh (de test on dinh,
                               khong phu thuoc mang/API ben ngoai khi chay CI).
  2. calculate(expression)   - tinh toan bieu thuc so hoc an toan (khong dung eval() tho).
  3. lookup_order(order_id)  - tra cuu don hang trong CSDL gia lap (dict tinh).

Moi tool tra ve dict {"ok": bool, "data"/"error": ...} de agent de dang format
lai thanh cau tra loi tu nhien, va de ghi lai ToolCall(name=..., input_parameters=...)
cho DeepEval's ToolCorrectnessMetric.
"""
from __future__ import annotations

import ast
import operator
import sys
from pathlib import Path
from typing import Any, Dict

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import OPENWEATHER_API_KEY  # noqa: E402

# ----------------------------------------------------------------------
# Tool 1: Weather
# ----------------------------------------------------------------------
_MOCK_WEATHER_DB = {
    "ha noi": {"temp_c": 22, "condition": "Nhieu, co mua nho"},
    "hanoi": {"temp_c": 22, "condition": "Nhieu, co mua nho"},
    "ho chi minh": {"temp_c": 31, "condition": "Nang, it may"},
    "tp hcm": {"temp_c": 31, "condition": "Nang, it may"},
    "da nang": {"temp_c": 26, "condition": "Quang may"},
}


def get_weather(city: str) -> Dict[str, Any]:
    key = city.strip().lower()

    if OPENWEATHER_API_KEY:
        import requests

        try:
            resp = requests.get(
                "https://api.openweathermap.org/data/2.5/weather",
                params={"q": city, "appid": OPENWEATHER_API_KEY, "units": "metric", "lang": "vi"},
                timeout=5,
            )
            resp.raise_for_status()
            payload = resp.json()
            return {
                "ok": True,
                "data": {
                    "city": city,
                    "temp_c": payload["main"]["temp"],
                    "condition": payload["weather"][0]["description"],
                },
                "source": "openweathermap",
            }
        except Exception as exc:  # noqa: BLE001 - fallback ve mock khi API loi
            pass  # rot xuong mock ben duoi

    if key in _MOCK_WEATHER_DB:
        d = _MOCK_WEATHER_DB[key]
        return {"ok": True, "data": {"city": city, **d}, "source": "mock"}

    return {"ok": False, "error": f"Khong co du lieu thoi tiet (mock) cho '{city}'", "source": "mock"}


# ----------------------------------------------------------------------
# Tool 2: Calculator (an toan - khong dung eval() tho de tranh RCE)
# ----------------------------------------------------------------------
_ALLOWED_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _safe_eval_node(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_OPERATORS:
        return _ALLOWED_OPERATORS[type(node.op)](_safe_eval_node(node.left), _safe_eval_node(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_OPERATORS:
        return _ALLOWED_OPERATORS[type(node.op)](_safe_eval_node(node.operand))
    raise ValueError(f"Bieu thuc chua phan tu khong duoc phep: {ast.dump(node)}")


def calculate(expression: str) -> Dict[str, Any]:
    try:
        tree = ast.parse(expression, mode="eval")
        result = _safe_eval_node(tree.body)
        return {"ok": True, "data": {"expression": expression, "result": result}}
    except ZeroDivisionError:
        return {"ok": False, "error": f"Khong the chia cho 0 (bieu thuc: '{expression}')"}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"Bieu thuc khong hop le: {exc}"}


# ----------------------------------------------------------------------
# Tool 3: Order lookup (CSDL gia lap)
# ----------------------------------------------------------------------
_MOCK_ORDERS_DB = {
    "DH1001": {"status": "Dang giao", "eta_days": 2, "item": "ESP32-WROOM-32 DevKit x2"},
    "DH1002": {"status": "Da giao", "eta_days": 0, "item": "Mach nap ST-Link V2"},
    "DH1003": {"status": "Dang xu ly", "eta_days": 5, "item": "Oscilloscope Rigol DS1054Z"},
    "DH1004": {"status": "Da huy", "eta_days": None, "item": "Cam bien DHT22 x10"},
}


def lookup_order(order_id: str) -> Dict[str, Any]:
    key = order_id.strip().upper()
    if key in _MOCK_ORDERS_DB:
        return {"ok": True, "data": {"order_id": key, **_MOCK_ORDERS_DB[key]}}
    return {"ok": False, "error": f"Khong tim thay don hang '{order_id}'"}


TOOL_REGISTRY = {
    "get_weather": get_weather,
    "calculate": calculate,
    "lookup_order": lookup_order,
}


if __name__ == "__main__":
    print(get_weather("Ha Noi"))
    print(calculate("(12 + 8) * 3 - 5 / 2"))
    print(lookup_order("dh1001"))
    print(lookup_order("DH9999"))
