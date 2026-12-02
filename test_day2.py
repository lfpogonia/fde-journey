"""Day2 测试：用打桩固定成功、HTTP 错误、网络异常、脏数据四条路径。

修复说明（原实现的缺陷）：
    原来写作 `if temp is not None: assert isinstance(temp, (int, float))`。
    当网络失败返回 None 时，一个断言都不会执行，pytest 依然显示 PASSED —— 假绿。
    本文件全部用 unittest.mock 打桩，不依赖公网，且每条路径都有真断言。
"""
from unittest.mock import Mock, patch

import requests

import day2_api_call as api


def _response(payload):
    resp = Mock()
    resp.raise_for_status.return_value = None
    resp.json.return_value = payload
    return resp


def test_returns_number_on_valid_response():
    """正常响应返回数值。"""
    payload = {"current": {"temperature_2m": 12.5}}
    with patch.object(api.requests, "get", return_value=_response(payload)):
        assert api.get_temperature() == 12.5


def test_returns_none_on_network_error():
    """断网必须返回 None，而不是让测试悄悄通过。"""
    err = requests.exceptions.ConnectionError("offline")
    with patch.object(api.requests, "get", side_effect=err):
        assert api.get_temperature() is None


def test_returns_none_on_http_error():
    """5xx 走 raise_for_status 分支。"""
    resp = _response({})
    resp.raise_for_status.side_effect = requests.exceptions.HTTPError("503")
    with patch.object(api.requests, "get", return_value=resp):
        assert api.get_temperature() is None


def test_returns_none_on_dirty_payload():
    """字段缺失、类型错误、布尔值都不得当作温度。"""
    payloads = [
        {},
        {"current": None},
        {"current": {}},
        {"current": {"temperature_2m": "N/A"}},
        {"current": {"temperature_2m": True}},
        ["not", "a", "dict"],
    ]
    for payload in payloads:
        with patch.object(api.requests, "get", return_value=_response(payload)):
            assert api.get_temperature() is None, f"payload={payload}"


def test_timeout_is_passed_through():
    """超时参数必须真的透传，不能只写在注释里。"""
    payload = {"current": {"temperature_2m": 1}}
    with patch.object(api.requests, "get", return_value=_response(payload)) as mocked:
        api.get_temperature(timeout=2.0)
        assert mocked.call_args.kwargs["timeout"] == 2.0
