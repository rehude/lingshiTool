# AGENTS.md

Flask 工具站（utility-tools-hub）。单入口 `app.py`，工具以插件形式动态加载。

## 启动

```bash
pip install -r requirements.txt
python app.py        # debug 模式，http://127.0.0.1:5000
```

连接被拒绝通常是依赖没装（`ModuleNotFoundError: flask`），先 `pip install -r requirements.txt`。

### 后台启动

平台命令不同：

- **Linux**：`nohup python app.py > app.log 2>&1 &`，停止用 `kill <pid>`。
  生产用 requirements 里自带的 gunicorn：`nohup gunicorn -w 4 -b 0.0.0.0:5000 app:app > app.log 2>&1 &`
- **Windows (PowerShell)**：`Start-Process -NoNewWindow python -ArgumentList "app.py" -RedirectStandardOutput app.log -RedirectStandardError err.log`，
  或无窗口 `Start-Process pythonw -ArgumentList "app.py"`，停止用 `Get-Process python | Stop-Process`。
- gunicorn 不支持 Windows，Windows 正式部署需另装 waitress（当前 requirements 未含）。

## 架构（非显而易见）

- `tools.json` 是工具清单的唯一数据源，决定首页卡片和插件加载。
- `load_tool_plugins()` 遍历 `tools.json`，对 `has_python == true` 的工具用 `importlib` 加载 `tools_py/<id>.py` 并调用其 `register(app)`。
- 后端脚本**必须**定义 `register(app)`，在其中注册 Flask 路由；API 路径约定 `/api/run/<tool-id>/<action>`，成功返 `{"ok": true, "data": ...}`，失败返 `{"ok": false, "error": ...}` + 4xx/5xx。
- 插件加载异常被 try/except 捕获并仅打印 `[plugin] failed ...`，单个工具坏了不会导致整站崩溃——排查时看启动日志。
- 工具页模板在 `templates/tools/<id>.html`，必须 `{% extends "base.html" %}`。
- SQLite 数据库 `instance/database.db`，启动时 `db.create_all()` 自动建表。

## 添加/修改工具

- 优先用 `/admin` 页面增删工具（自动改 `tools.json`、写模板与脚本）。
- 手动改 `tools.json`、模板或 `tools_py/` 后**必须重启服务**才生效。
- 完整工具开发规范见 `DEVELOPMENT.md`（模板 block 约定、脚本规范、路由命名）。
