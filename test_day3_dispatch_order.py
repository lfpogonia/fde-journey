"""Day3 测试：全部使用临时文件 / 内存数据，不联网、不碰真实业务数据。

覆盖：正常记录、噪声清洗、缺字段、编号格式、车次格式、时间格式、
时间倒置、编号重复、文件缺失、JSON 损坏、顶层非数组、分组结果。
"""
import json

import pytest

from day3_dispatch_order import (
    clean_and_validate,
    load_orders,
    normalize_order,
    validate_order,
)


def _write(tmp_path, records):
    p = tmp_path / "orders.json"
    p.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    return p


def _valid_record(**overrides):
    record = {
        "command_no": "2026-001",
        "train_no": "G1024",
        "issue_time": "08:30",
        "effective_time": "09:00",
        "content": "因施工限速",
        "station": "甲站",
    }
    record.update(overrides)
    return record


def test_normal_record_passes(tmp_path):
    """干净记录应通过。"""
    ok, bad = clean_and_validate(_write(tmp_path, [_valid_record()]))
    assert len(ok) == 1 and len(bad) == 0


def test_ocr_noise_is_normalized():
    """全角空格、连续空白、小写车次应被清洗救回。"""
    raw = _valid_record(train_no="k 5 6", content="临时变更股道　请确认\n")
    order = validate_order(normalize_order(raw))
    assert order.train_no == "K56"
    assert order.content == "临时变更股道 请确认"
    assert order.valid


def test_missing_required_fields_are_reported():
    """缺字段必须逐条列出，不能靠大模型猜。"""
    order = validate_order(normalize_order({"command_no": "2026-005", "content": "缺字段"}))
    assert not order.valid
    assert any("train_no" in p for p in order.problems)
    assert any("issue_time" in p for p in order.problems)


def test_bad_command_no_is_reported():
    order = validate_order(normalize_order(_valid_record(command_no="2026/001")))
    assert any("命令编号格式不合法" in p for p in order.problems)


def test_bad_train_no_is_reported():
    order = validate_order(normalize_order(_valid_record(train_no="X999")))
    assert any("车次格式不合法" in p for p in order.problems)


def test_bad_time_is_reported():
    order = validate_order(normalize_order(_valid_record(issue_time="25:70")))
    assert any("时间格式不合法" in p for p in order.problems)


def test_effective_before_issue_is_reported():
    order = validate_order(normalize_order(_valid_record(issue_time="12:00", effective_time="11:00")))
    assert any("生效时间早于发令时间" in p for p in order.problems)


def test_duplicate_command_no_is_reported(tmp_path):
    records = [_valid_record(), _valid_record(command_no="2026-001")]
    ok, bad = clean_and_validate(_write(tmp_path, records))
    assert len(ok) == 1 and len(bad) == 1
    assert any("重复" in p for p in bad[0].problems)


def test_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_orders(tmp_path / "nope.json")


def test_broken_json_raises(tmp_path):
    p = tmp_path / "broken.json"
    p.write_text("{not json", encoding="utf-8")
    with pytest.raises(json.JSONDecodeError):
        load_orders(p)


def test_top_level_must_be_array(tmp_path):
    p = tmp_path / "object.json"
    p.write_text('{"command_no": "2026-001"}', encoding="utf-8")
    with pytest.raises(ValueError):
        load_orders(p)


def test_sample_file_grouping():
    """仓库自带样例：2 条可用，5 条待人工复核。"""
    from pathlib import Path
    sample = Path(__file__).parent / "data" / "dispatch_orders_sample.json"
    ok, bad = clean_and_validate(sample)
    assert len(ok) == 2
    assert len(bad) == 5
