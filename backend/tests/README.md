# LangGraph 模块测试

本目录包含 LangGraph 重构的各个模块的测试文件。

## 测试文件结构

```
tests/
├── README.md                           # 本文件
├── langgraph_graph/
│   ├── __init__.py
│   ├── test_state.py                   # State 模块测试
│   ├── test_graph.py                   # Graph 集成测试
│   └── nodes/
│       ├── __init__.py
│       ├── test_attraction_node.py     # 景点节点测试
│       ├── test_guide_node.py          # 攻略节点测试
│       ├── test_hotel_node.py          # 酒店节点测试
│       └── test_weather_node.py        # 天气节点测试
└── services/
    ├── __init__.py
    └── test_llm_service_langchain.py   # LLM 服务测试
```

## 运行测试

### 方法一：直接运行测试文件

```bash
cd backend

# 测试 State 模块
python tests/langgraph_graph/test_state.py

# 测试各个 Node
python tests/langgraph_graph/nodes/test_attraction_node.py
python tests/langgraph_graph/nodes/test_guide_node.py
python tests/langgraph_graph/nodes/test_hotel_node.py
python tests/langgraph_graph/nodes/test_weather_node.py

# 测试 Graph 集成
python tests/langgraph_graph/test_graph.py

# 测试 LLM 服务
python tests/services/test_llm_service_langchain.py
```

### 方法二：使用 pytest（如果已安装）

```bash
cd backend

# 运行所有测试
python -m pytest tests/ -v

# 运行特定测试文件
python -m pytest tests/langgraph_graph/test_state.py -v

# 运行特定测试类
python -m pytest tests/langgraph_graph/test_state.py::TestState -v

# 运行特定测试方法
python -m pytest tests/langgraph_graph/test_state.py::TestState::test_create_initial_state -v
```

### 方法三：批量运行测试脚本

创建 `run_tests.py`：

```python
#!/usr/bin/env python
"""批量运行所有测试"""

import subprocess
import sys

test_files = [
    "tests/langgraph_graph/test_state.py",
    "tests/langgraph_graph/nodes/test_attraction_node.py",
    "tests/langgraph_graph/nodes/test_guide_node.py",
    "tests/langgraph_graph/nodes/test_hotel_node.py",
    "tests/langgraph_graph/nodes/test_weather_node.py",
    "tests/langgraph_graph/test_graph.py",
    "tests/services/test_llm_service_langchain.py",
]

all_passed = True

for test_file in test_files:
    print(f"\n{'='*60}")
    print(f"Running: {test_file}")
    print('='*60)

    result = subprocess.run(
        [sys.executable, test_file],
        capture_output=False
    )

    if result.returncode != 0:
        all_passed = False
        print(f"❌ {test_file} FAILED")
    else:
        print(f"✅ {test_file} PASSED")

print(f"\n{'='*60}")
if all_passed:
    print("✅ 所有测试通过！")
else:
    print("❌ 部分测试失败")
print('='*60)

sys.exit(0 if all_passed else 1)
```

运行：
```bash
cd backend
python run_tests.py
```

## 测试阶段

### 阶段 1：单元测试（State + Nodes）

在实现对应模块后运行：

```bash
# State 测试
python tests/langgraph_graph/test_state.py

# Node 测试（逐个实现后运行）
python tests/langgraph_graph/nodes/test_attraction_node.py
python tests/langgraph_graph/nodes/test_guide_node.py
python tests/langgraph_graph/nodes/test_hotel_node.py
python tests/langgraph_graph/nodes/test_weather_node.py
```

### 阶段 2：服务测试（LLM）

```bash
python tests/services/test_llm_service_langchain.py
```

### 阶段 3：集成测试（Graph）

在所有 Nodes 实现后运行：

```bash
python tests/langgraph_graph/test_graph.py
```

### 阶段 4：端到端测试（API）

启动服务后测试：

```bash
# 启动服务
python run.py

# 健康检查
curl http://localhost:8000/api/trip/health-v2

# 完整规划测试
curl -X POST http://localhost:8000/api/trip/plan-v2 \
  -H "Content-Type: application/json" \
  -d '{"city":"北京","travel_days":3,"start_date":"2024-06-01","end_date":"2024-06-03"}'
```

## 测试编写规范

### 测试函数命名

使用 `test_` 前缀 + 被测试的功能：

```python
def test_create_initial_state():
    """测试创建初始状态"""
    pass

def test_attraction_node_returns_dict():
    """测试 attraction_node 返回字典类型"""
    pass
```

### 测试结构

```python
def test_feature():
    """测试功能描述"""
    # 1. 准备测试数据
    state = create_initial_state(...)

    # 2. 执行被测试的函数
    result = function_under_test(state)

    # 3. 验证结果
    assert result is not None
    assert isinstance(result, dict)
    assert "key" in result

    # 4. 打印成功信息
    print("✅ 测试通过")
```

### 错误处理测试

确保测试错误处理逻辑：

```python
def test_error_handling():
    """测试错误处理"""
    # 使用无效输入
    state = create_initial_state(city="")

    result = node(state)

    # 验证即使出错也返回正确的结构
    assert isinstance(result, dict)
    assert "error_message" in result or result.get("data") == []
```

## 常见问题

### Q: 测试导入错误 `No module named 'app'`

**解决**：确保在 backend 目录运行测试，并添加路径：

```python
import sys
sys.path.insert(0, 'c:/Users/ASUS/Desktop/代码_专利_学习文档/trip-planner/backend')
```

### Q: 测试需要 API Key 吗？

**回答**：部分测试需要：
- State、Nodes（除 planner）、Graph 结构测试：**不需要**
- LLM 服务、Planner Node、端到端测试：**需要**

没有 API Key 的测试会跳过或返回 mock 数据。

### Q: 测试失败怎么办？

1. 检查错误信息
2. 确认被测试的模块已实现
3. 对照模板文件检查实现
4. 使用 `print()` 调试中间结果

### Q: 可以只运行特定测试吗？

可以：

```bash
# 只运行 State 测试
python tests/langgraph_graph/test_state.py

# 使用 pytest 只运行特定测试
python -m pytest tests/langgraph_graph/test_state.py::test_create_initial_state -v
```

## 测试与开发流程

推荐按此顺序开发和测试：

1. **实现 State** → 运行 `test_state.py`
2. **实现 Attraction Node** → 运行 `test_attraction_node.py`
3. **实现 Guide Node** → 运行 `test_guide_node.py`
4. **实现 Hotel Node** → 运行 `test_hotel_node.py`
5. **实现 Weather Node** → 运行 `test_weather_node.py`
6. **实现 LLM 服务** → 运行 `test_llm_service_langchain.py`
7. **实现 Planner Node**（依赖 LLM 服务）
8. **实现 Graph** → 运行 `test_graph.py`
9. **实现 API 路由** → 端到端测试

每个阶段都通过测试后再进行下一阶段！
