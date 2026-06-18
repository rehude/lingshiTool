import importlib.util
import json
import os
import re

from flask import (
    Flask,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    send_from_directory,
    url_for,
)
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

TOOLS_FILE = os.path.join(os.path.dirname(__file__), 'tools.json')
TOOLS_PY_DIR = os.path.join(os.path.dirname(__file__), 'tools_py')


class ContactMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    message = db.Column(db.Text, nullable=False)


with app.app_context():
    db.create_all()


# ─── tools.json helpers ────────────────────────────────────────────────

def load_tools():
    if os.path.exists(TOOLS_FILE):
        with open(TOOLS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return _default_tools()


def save_tools(tools):
    with open(TOOLS_FILE, 'w', encoding='utf-8') as f:
        json.dump(tools, f, ensure_ascii=False, indent=2)


def _default_tools():
    return [
        {"id": "qr-code-generator", "name": "二维码生成器",
         "description": "为网址和文本即时生成二维码。",
         "icon": "fa-qrcode", "has_python": False},
        {"id": "password-generator", "name": "密码生成器",
         "description": "生成安全、随机的密码，支持自定义选项。",
         "icon": "fa-lock", "has_python": False},
    ]


def ensure_tools_json():
    if not os.path.exists(TOOLS_FILE):
        save_tools(_default_tools())


# ─── plugin loader ─────────────────────────────────────────────────────

def load_tool_plugins(app):
    tools = load_tools()
    for tool in tools:
        if not tool.get('has_python'):
            continue
        py_path = os.path.join(TOOLS_PY_DIR, f"{tool['id']}.py")
        if os.path.exists(py_path):
            try:
                spec = importlib.util.spec_from_file_location(
                    f"tool_{tool['id']}", py_path
                )
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                if hasattr(module, 'register'):
                    module.register(app)
                    print(f"[plugin] loaded: {tool['id']}")
            except Exception as e:
                print(f"[plugin] failed to load {tool['id']}: {e}")


# ─── routes ────────────────────────────────────────────────────────────

@app.route('/')
def index():
    tools = load_tools()
    return render_template('index.html', tools=tools)


@app.route('/tool/<tool_id>')
def tool_page(tool_id):
    template_path = os.path.join(
        app.template_folder, 'tools', f'{tool_id}.html'
    )
    if not os.path.exists(template_path):
        return render_template('404.html'), 404
    return render_template(f'tools/{tool_id}.html')


@app.errorhandler(404)
def not_found(e):
    return render_template('404.html'), 404


@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        return "消息发送成功！"
    return render_template('contact.html')


@app.route('/robots.txt')
def robots():
    return send_from_directory('static', 'robots.txt')


@app.route('/sitemap.xml')
def sitemap():
    return send_from_directory('static', 'sitemap.xml')


# ─── admin ─────────────────────────────────────────────────────────────

@app.route('/admin')
def admin():
    tools = load_tools()
    return render_template('admin.html', tools=tools)


@app.route('/admin/tool/add', methods=['POST'])
def admin_add_tool():
    tool_id = request.form.get('id', '').strip().lower()
    tool_id = re.sub(r'[^a-z0-9-]', '-', tool_id).strip('-')
    if not tool_id:
        return "Invalid tool ID", 400

    name = request.form.get('name', '').strip()
    description = request.form.get('description', '').strip()
    icon = request.form.get('icon', 'fa-wrench').strip()
    has_python = request.form.get('has_python') == 'on'

    html_file = request.files.get('html_file')
    if not html_file or html_file.filename == '':
        return "HTML file is required", 400

    os.makedirs(os.path.join(app.template_folder, 'tools'), exist_ok=True)
    template_path = os.path.join(app.template_folder, 'tools', f'{tool_id}.html')
    html_file.save(template_path)

    if has_python:
        python_file = request.files.get('python_file')
        if python_file and python_file.filename:
            os.makedirs(TOOLS_PY_DIR, exist_ok=True)
            py_path = os.path.join(TOOLS_PY_DIR, f'{tool_id}.py')
            python_file.save(py_path)

    tools = load_tools()
    tools = [t for t in tools if t['id'] != tool_id]
    tools.append({
        'id': tool_id,
        'name': name,
        'description': description,
        'icon': icon,
        'has_python': has_python,
    })
    save_tools(tools)

    return redirect(url_for('admin'))


@app.route('/admin/tool/<tool_id>/delete', methods=['POST'])
def admin_delete_tool(tool_id):
    tools = load_tools()
    tools = [t for t in tools if t['id'] != tool_id]
    save_tools(tools)

    template_path = os.path.join(app.template_folder, 'tools', f'{tool_id}.html')
    if os.path.exists(template_path):
        os.remove(template_path)

    py_path = os.path.join(TOOLS_PY_DIR, f'{tool_id}.py')
    if os.path.exists(py_path):
        os.remove(py_path)

    return redirect(url_for('admin'))


# ─── init ──────────────────────────────────────────────────────────────

ensure_tools_json()
load_tool_plugins(app)

if __name__ == '__main__':
    app.run(debug=True)
