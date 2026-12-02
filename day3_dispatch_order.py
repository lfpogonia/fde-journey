"""Day3 实战：铁路调度命令（脱敏样例）清洗与确定性规则校验。

FDE 要点：
1. 客户现场数据一定是脏的 —— 先定数据契约，再做清洗，最后才谈模型。
2. 编号、车次、时间这类精确校验属于确定性规则，交给代码，不交给大模型。
3. 大模型只负责非结构化文字的理解与抽取，边界要在设计里写死。

重要：本文件的字段与校验规则是【示例】，请按你们真实的调度规程替换后再用于业务。
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

COMMAND_NO_RE = re.compile(r"^\d{4}-\d{3}$")
TRAIN_NO_RE = re.compile(r"^[GDKZT]\d{1,4}$")
TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
REQUIRED_FIELDS = ("command_no", "train_no", "issue_time", "effective_time", "content")


@dataclass
class Order:
    command_no: str = ""
    train_no: str = ""
    issue_time: str = ""
    effective_time: str = ""
    content: str = ""
    station: str = ""
    problems: list[str] = field(default_factory=list)

    @property
    def valid(self) -> bool:
        return not self.problems


def load_orders(path: str | Path) -> list:
    """读取 JSON 数组。文件不存在、JSON 损坏、顶层不是数组都要明确报错。"""
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"找不到数据文件：{p}")
    raw = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("数据文件顶层必须是数组")
    return raw


def _clean_text(value) -> str:
    """清洗 OCR/粘贴常见噪声：全角空格、不换行空格、换行、连续空白。"""
    if value is None:
        return ""
    text = str(value).replace("\u3000", " ").replace("\xa0", " ")
    text = text.replace("\r", " ").replace("\n", " ").replace("\t", " ")
    return re.sub(r"\s+", " ", text).strip()


def normalize_order(raw: dict) -> Order:
    """把一条脏记录规范成 Order，只做形态清洗，不做业务判断。"""
    return Order(
        command_no=_clean_text(raw.get("command_no")).upper().replace(" ", ""),
        train_no=_clean_text(raw.get("train_no")).upper().replace(" ", ""),
        issue_time=_clean_text(raw.get("issue_time")),
        effective_time=_clean_text(raw.get("effective_time")),
        content=_clean_text(raw.get("content")),
        station=_clean_text(raw.get("station")),
    )


def validate_order(order: Order, seen_numbers: set[str] | None = None) -> Order:
    """确定性规则校验；问题逐条写入 order.problems，便于人工复核与审计。"""
    problems: list[str] = []
    for name in REQUIRED_FIELDS:
        if not getattr(order, name):
            problems.append(f"缺少必填字段 {name}")

    if order.command_no:
        if not COMMAND_NO_RE.match(order.command_no):
            problems.append(f"命令编号格式不合法：{order.command_no}")
        if seen_numbers is not None:
            if order.command_no in seen_numbers:
                problems.append(f"命令编号重复：{order.command_no}")
            else:
                seen_numbers.add(order.command_no)

    if order.train_no and not TRAIN_NO_RE.match(order.train_no):
        problems.append(f"车次格式不合法：{order.train_no}")

    for name in ("issue_time", "effective_time"):
        value = getattr(order, name)
        if value and not TIME_RE.match(value):
            problems.append(f"{name} 时间格式不合法：{value}")

    if (TIME_RE.match(order.issue_time) and TIME_RE.match(order.effective_time)
            and order.effective_time < order.issue_time):
        problems.append("生效时间早于发令时间")

    order.problems = problems
    return order


def clean_and_validate(path: str | Path) -> tuple[list[Order], list[Order]]:
    """返回 (可用命令, 待人工复核命令)。"""
    seen: set[str] = set()
    valid, invalid = [], []
    for raw in load_orders(path):
        if not isinstance(raw, dict):
            invalid.append(Order(problems=["记录不是对象"]))
            continue
        order = validate_order(normalize_order(raw), seen)
        (valid if order.valid else invalid).append(order)
    return valid, invalid


if __name__ == "__main__":
    sample = Path(__file__).parent / "data" / "dispatch_orders_sample.json"
    ok, bad = clean_and_validate(sample)
    print(f"可用 {len(ok)} 条，待复核 {len(bad)} 条")
    for item in bad:
        print(f"- {item.command_no or '(无编号)'}：{'；'.join(item.problems)}")
