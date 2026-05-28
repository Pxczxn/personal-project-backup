# DeepSeek API KV Cache 优化技能

最大化 DeepSeek API 的 KV 缓存命中率，显著降低 API 调用成本和延迟。

---

## 原理

DeepSeek 的 KV 缓存是**磁盘级持久化缓存**，默认对所有用户启用。缓存命中时，输入的 prefix 部分直接从磁盘读取而非重新计算。

### 缓存命中 vs 未命中价格差异（极其显著）

| 模型 | 缓存命中 / 1M tokens | 缓存未命中 / 1M tokens | 价差 |
|---|---|---|---|
| `deepseek-chat` / `deepseek-reasoner` (v4-flash) | **$0.0028** | **$0.14** | **50x** |
| `deepseek-v4-pro` | **$0.003625** | **$0.435** | **120x** |

**结论：让每次请求的 prefix 命中缓存是降成本最有效的手段。**

### 缓存工作机制

缓存以 **Cache Prefix Unit** 为基本单位。一次缓存命中的条件是：请求的输入**完整匹配**某个已持久化的 unit。

三个触发缓存持久化的时机：
1. **请求边界** — 每次请求的用户输入末尾和模型输出末尾各形成一个 unit
2. **公共前缀检测** — 跨多个请求检测到共享前缀时，该前缀被持久化为独立 unit
3. **固定 token 间隔** — 长输入/输出按固定 token 间隔切分 unit，避免长前缀在到达末尾前无法缓存

### 检查缓存命中

API 响应中 `usage` 对象包含两个字段：
- `prompt_cache_hit_tokens` — 命中缓存的输入 token 数
- `prompt_cache_miss_tokens` — 未命中的输入 token 数

### TTL
缓存空闲后自动清除，通常为**数小时到数天**。高频重复访问的 prefix 会持续保留。

---

## 优化策略

### 1. Prompt 结构化：静态前置、动态后置

这是**最关键**的优化手段。DeepSeek 的缓存基于 prefix 匹配，必须把不变的静态内容放在最前面。

```
❌ 错误：动态内容在前
[用户问题] + [系统指令] + [上下文文档]
→ 每次 prefix 都不同，缓存永远不命中

✅ 正确：静态内容在前
[系统指令] + [上下文文档] + [用户问题]
→ 前两部分构成稳定的 prefix，高频请求可命中缓存
```

### 2. 系统指令绝对一致

每次请求的 `system` 消息必须**逐字相同**。哪怕一个标点符号的改变都会破坏 prefix 匹配。

建议将系统指令定义为常量，统一引用：
```python
SYSTEM_PROMPT = "You are a helpful assistant skilled in data analysis."
```

### 3. 多轮对话复用完整历史

多轮对话中，把完整的历史消息（assistant + user）作为 prefix 传入。后续轮次的请求前缀与前面的请求边界形成的 unit 匹配，产生缓存命中。

```python
# 正确：messages 持续累加
messages = [{"role": "system", "content": SYSTEM_PROMPT}]
for turn in conversation_history:
    messages.append({"role": "user", "content": turn["user"]})
    messages.append({"role": "assistant", "content": turn["assistant"]})
messages.append({"role": "user", "content": new_question})
```

### 4. 同一批文档批量处理

对同一份长文档提多个问题时，所有请求共享完全相同的 `system + 文档` prefix：

```python
# 共享 prefix，各自只在末尾变化
for question in questions:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"文档内容：\n{long_doc}"},
        {"role": "assistant", "content": "我已理解文档内容，请提问。"},
        {"role": "user", "content": question},
    ]
```

不要这样（每个请求重新注入文档且无公共前缀）：
```python
for question in questions:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"{question}\n\n参考文档：{long_doc}"},
    ]
```

### 5. 利用公共前缀自检测机制

即使初始请求没有命中，DeepSeek 系统会在检测到跨请求公共前缀后自动持久化该 prefix。后续请求会自动受益——**但前提是共享前缀的长度足以被识别**。

这意味着：批量任务中前几个请求可能是 cache miss，后续的请求会逐渐转为 cache hit。

### 6. 维持请求频率以延长 TTL

缓存在空闲数小时到数天后清除。如果需要长时间高缓存命中率：
- 保持稳定的请求间隔（不要长时间不调用）
- 批量任务尽量集中处理，不要分散到几天

### 7. Streaming 不影响缓存

流式输出（`stream=True`）不影响缓存机制。缓存是对输入 prefix 的判断，与输出方式无关。

---

## Python 代码模板

### 基础缓存优化调用

```python
from openai import OpenAI

client = OpenAI(
    api_key="your-deepseek-api-key",
    base_url="https://api.deepseek.com/v1",
)

SYSTEM_PROMPT = "你是专业的财务报表分析助手。"
DOCUMENT = """
[公司2024年度财务报表全文...]
"""

# 对所有问题复用相同的 system + 文档 prefix
questions = [
    "分析营业收入增长率。",
    "评估资产负债率风险。",
    "计算自由现金流。",
]

for question in questions:
    response = client.chat.completions.create(
        model="deepseek-chat",  # 或 deepseek-reasoner
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"文档内容：\n{DOCUMENT}"},
            {"role": "assistant", "content": "我已理解文档内容。"},
            {"role": "user", "content": question},
        ],
    )
    print(f"Cache hit tokens: {response.usage.prompt_cache_hit_tokens}")
    print(f"Cache miss tokens: {response.usage.prompt_cache_miss_tokens}")
```

### 缓存命中率监控装饰器

```python
import time
from functools import wraps
from openai import OpenAI

def monitor_cache_hit(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        response = func(*args, **kwargs)
        usage = response.usage
        hit = usage.prompt_cache_hit_tokens or 0
        miss = usage.prompt_cache_miss_tokens or 0
        total = hit + miss
        rate = hit / total * 100 if total > 0 else 0
        cost_miss = miss * 0.14 / 1_000_000   # v4-flash cache miss 价格
        cost_hit = hit * 0.0028 / 1_000_000    # v4-flash cache hit 价格
        print(f"[Cache] hit={hit} miss={miss} rate={rate:.1f}% "
              f"cost_hit=${cost_hit:.6f} miss=${cost_miss:.6f} "
              f"saved=${cost_miss - cost_hit:.6f}")
        return response
    return wrapper

client = OpenAI(api_key="sk-xxx", base_url="https://api.deepseek.com/v1")

@monitor_cache_hit
def ask_deepseek(messages):
    return client.chat.completions.create(
        model="deepseek-chat",
        messages=messages,
        temperature=0.0,  # 低 temperature 增加响应一致性
    )
```

---

## 成本对比示例

假设你有 1000 个问题，每个请求 20K 输入 tokens：

| 场景 | 输入 tokens | 缓存命中率 | 成本 |
|---|---|---|---|
| 无优化（每个请求独立） | 20M tokens | 0% | **$2,800** |
| 优化后（共享 prefix 10K） | 20M tokens | ~50% | **≈$1,428** |
| 极致优化（共享 prefix 18K） | 20M tokens | ~90% | **≈$316** |

> 实际命中率取决于共享 prefix 占总输入的比例和请求频率。

---

## 调试与排查

### 缓存未命中的常见原因

| 现象 | 原因 | 解决 |
|---|---|---|
| 缓存命中率始终 0% | 每次 system prompt 不完全一致 | 检查尾部空格、换行、标点 |
| 缓存命中率逐渐下降 | 动态内容被放在 prompt 开头 | 重构 messages 顺序 |
| 缓存命中率忽高忽低 | 请求间隔过长被清除 | 保持稳定请求频率 |
| 多轮对话无缓存命中 | 未传完整历史消息 | 累加所有历史轮次 |

### 验证方法

```python
# 发送两次完全相同的请求，观察第二次的缓存命中率
messages = [
    {"role": "system", "content": "You are a helpful assistant."},
    {"role": "user", "content": "What is the capital of France?"},
]

# 第一次请求 — 可能 cache miss
resp1 = client.chat.completions.create(model="deepseek-chat", messages=messages)
# 第二次请求（完全相同）— 期望 cache hit
resp2 = client.chat.completions.create(model="deepseek-chat", messages=messages)

print("First:", resp1.usage)
print("Second:", resp2.usage)
```

---

## 快速检查清单

每次写 DeepSeek API 调用的 prompt 时，问自己：

- [ ] system prompt 是否定义为常量并复用？
- [ ] 静态内容是否在 messages 数组中的**前面**？
- [ ] 动态变化的部分（用户问题）是否在 messages 的**最后**？
- [ ] 多轮对话是否累加了完整历史？
- [ ] 同文档多问题是否共享了相同的 prefix？
- [ ] temperature 是否设置（低值有助于一致性）？
- [ ] 是否加了缓存命中率日志以便监控？
