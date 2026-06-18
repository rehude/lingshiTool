# ToolHub - 工具开发规范

## 目录结构

```
utility-tools-hub/
├── app.py                 # Flask 主程序，加载 tools.json 并注册所有插件路由
├── tools.json             # 工具元数据（id, name, description, icon, has_python）
├── tools_py/              # Python 后端脚本目录
│   └── <tool-id>.py
├── templates/
│   ├── base.html          # 全局基础模板（导航栏、页脚、CSS/JS 引入）
│   └── tools/
│       └── <tool-id>.html # 每个工具的 HTML 模板
└── static/                # CSS, JS, 图标等静态资源
```

---

## 一、HTML 工具模板

每个工具对应一个 `templates/tools/<tool-id>.html`，需继承 `base.html`：

```jinja2
{% extends "base.html" %}

{% block title %}工具名称 - Free Online Tool{% endblock %}

{% block description %}工具的 SEO 描述{% endblock %}

{% block head %}
<!-- 可选的额外 CSS -->
<style>
  .my-tool { ... }
</style>
{% endblock %}

{% block content %}
<div class="container">
  <div class="tool-header text-center">
    <h1><i class="fas fa-icon"></i> 工具名称</h1>
    <p>工具简介</p>
  </div>

  <div class="tool-container">
    <!-- 工具主体 HTML -->
    <input id="input" type="text" placeholder="输入内容">
    <button onclick="run()">执行</button>
    <div id="result"></div>
  </div>
</div>
{% endblock %}

{% block scripts %}
<script>
  /* 工具专属 JavaScript */
  async function run() {
    const input = document.getElementById('input').value;
    const resp = await fetch('/api/run/<tool-id>/endpoint', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ data: input })
    });
    const result = await resp.json();
    document.getElementById('result').textContent = JSON.stringify(result);
  }
</script>
{% endblock %}
```

### 模板约定

| Block | 必须 | 说明 |
|-------|------|------|
| `title` | 是 | 页面标题，格式：`工具名称 - Free Online Tool` |
| `description` | 是 | SEO meta description |
| `head` | 否 | 额外 CSS / meta / CDN 引入 |
| `content` | 是 | 工具主体，建议放在 `.container > .tool-container` 中 |
| `scripts` | 否 | 工具专属 JS，全局 JS 已由 base.html 引入 |

---

## 二、Python 后端脚本

每个需要服务端处理的工具，对应一个 `tools_py/<tool-id>.py`。

### 脚本规范

必须定义 `register(app)` 函数，在函数内注册所需的路由：

```python
from flask import request, jsonify

def register(app):
    """注册该工具的所有 Flask 路由"""

    @app.route('/api/run/<tool-id>/<action>', methods=['POST'])
    def handler1():
        data = request.get_json(silent=True) or {}
        try:
            result = do_something(data)
            return jsonify({"ok": True, "data": result})
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 500

    @app.route('/api/run/<tool-id>/another-action')
    def handler2():
        return jsonify({"status": "ok"})
```

### 路由命名约定

```
/api/run/<tool-id>[/<action>]
```

- 所有工具 API 统一在 `/api/run/<tool-id>` 前缀下
- 多端点用子路径区分，如 `/api/run/java-parser/parse`、`/api/run/java-parser/send`
- 成功响应 `{"ok": true, "data": ...}`
- 失败响应 `{"ok": false, "error": "..."}`，HTTP 状态码 4xx/5xx

### 从已有独立服务迁移

如果你的脚本原本是一个独立 HTTP 服务（如 `http.server`），将各个端点的处理逻辑迁移为 Flask 路由即可：

```python
# 迁移前：独立 HTTPServer 中的 do_POST → /parse
# 迁移后：

def register(app):
    @app.route('/api/run/my-tool/parse', methods=['POST'])
    def parse():
        data = request.get_json()
        file_path = data.get('file_path', '')
        result = extract_java_request(file_path)
        return jsonify({"ok": True, "data": {"results": result}})
```

---

## 三、工具元数据：`tools.json`

```json
[
  {
    "id": "qr-code-generator",
    "name": "QR Code Generator",
    "description": "Generate QR codes instantly for URLs and text.",
    "icon": "fa-qrcode",
    "has_python": false
  },
  {
    "id": "java-parser",
    "name": "Java Request Parser",
    "description": "Parse Java request data from reports.",
    "icon": "fa-code",
    "has_python": true
  }
]
```

| 字段 | 说明 |
|------|------|
| `id` | 唯一标识，小写字母+连字符，对应文件名 |
| `name` | 显示名称 |
| `description` | 简短描述（显示在首页卡片） |
| `icon` | Font Awesome 图标类名（如 `fa-qrcode`） |
| `has_python` | 是否有 Python 后端脚本 |

---

## 四、添加新工具流程

### 方式一：通过管理页面（推荐）

访问 `/admin`，填写工具信息，上传 HTML 模板文件和 Python 脚本（可选），一键添加。

### 方式二：手动添加

1. 在 `tools.json` 中添加工具条目
2. 创建 `templates/tools/<id>.html`（继承 `base.html`）
3. 如需后端，创建 `tools_py/<id>.py`（定义 `register(app)`）
4. 重启服务

---

## 五、app.py 启动流程

```
1. 加载 tools.json → 获取工具列表
2. 遍历 tools.json，对 has_python == true 的工具：
   importlib 加载 tools_py/<id>.py
   调用 register(app) 注册路由
3. 启动 Flask 服务
```

现有内置工具（如 qr-code-generator）已通过 `tools.json` 管理，路由自动注册。
