"""Day2 实战：带超时与异常分层的外部 API 调用。

FDE 要点：外部依赖默认不可靠。必须设置超时、检查状态码、解析做防御、
失败时返回明确的降级信号，而不是把异常抛给上层或静默卡死。
"""
import requests

FORECAST_URL = (
    "https://api.open-meteo.com/v1/forecast"
    "?latitude=39.9&longitude=116.4&current=temperature_2m"
)


def get_temperature(timeout: float = 5.0):
    """获取北京当前温度（摄氏度）。

    成功返回 int/float；网络错误、HTTP 错误、响应脏数据一律返回 None，
    由调用方决定降级策略（离线兜底 / 重试 / 提示）。
    """
    try:
        response = requests.get(FORECAST_URL, timeout=timeout)
        response.raise_for_status()
        data = response.json()
    except requests.exceptions.RequestException as exc:
        print(f"请求出错：{exc}")
        return None
    except ValueError as exc:
        print(f"响应不是合法 JSON：{exc}")
        return None

    current = data.get("current") if isinstance(data, dict) else None
    value = current.get("temperature_2m") if isinstance(current, dict) else None
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


if __name__ == "__main__":
    temp = get_temperature()
    if temp is not None:
        print(f"Current Temperature in Beijing: {temp}°C")
    else:
        print("获取失败，请检查网络")
