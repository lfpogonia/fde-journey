## 缺陷 2：测试假绿

### 现象
- 函数名 test_get_temperature_returns_float，声称验证【返回数字类型的温度】
- 断网时 temp 为【None】，if 块内 assert 执行【0】条
- 实测：零断言的空函数 test_nothing 也 PASSED（实验 A，已实测）
- 断网实测：【未做，仅逻辑推演】

### 根因
- 断言被 if temp is not None 包住，失败路径【零断言】
- pytest 判定 PASSED 的依据是【不抛异常】，不是【断言成立】
- 边界：只有 RequestException 类失败（断网 ConnectionError / 弱网 Timeout）会假绿；
  ValueError（返回非 JSON）会真 FAILED

### 验证方法
- 已做：pytest tmp_probe.py -v → PASSED
- 待做：关闭 WiFi 后在 temp_head 跑 pytest -v，预期 PASSED

### 差额
- 声称覆盖【正常返回】，实际覆盖【正常返回】；【失败路径】完全没覆盖
