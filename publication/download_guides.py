"""Shared English/Chinese source-install instructions for public project pages."""
import html

# Retained for optional maintainer archive packaging, never linked by public guides.
VERSION = '2026.12.22'
BASE = 'https://zhenwenwan.github.io/Pages/'
PYTHON = 'https://www.python.org/downloads/windows/'


def archive_name(app='TLaser'):
    return f'{app}-Windows-x64-{VERSION}.zip'


def sections(cn=False, app='TLaser', workspace='TLaser1D'):
    T = lambda en, zh: zh if cn else en
    port = {'TLaser1D':8502, 'TLaser3D':8501, 'PDetector':8766}[workspace]
    repo = 'https://github.com/ZhenwenWan/' + app
    requirements = 'pdetector/requirements.txt' if app == 'PDetector' else 'requirements.txt'
    launcher = 'run_PDetector.ps1' if app == 'PDetector' else f'run_{workspace.lower()}.ps1'
    if app == 'PDetector':
        start = T(
            'Run .\\run_PDetector.ps1. Open the versioned localhost URL printed by the launcher. Keep the terminal open; Ctrl+C stops the server. On Linux/macOS, activate the Python 3.12 environment and run python -m pdetector serve.',
            '运行 .\\run_PDetector.ps1，打开启动器输出的带版本参数的本地网址。保持终端开启，Ctrl+C 停止服务。在 Linux/macOS 中激活 Python 3.12 虚拟环境后运行 python -m pdetector serve。')
        update = T(
            'Cases, jobs and model/campaign checkpoints persist under pdetector/workspace. Stop the server with Ctrl+C, then run .\\run_PDetector.ps1 to check for updates and start the app. Use --offline to skip the update check. Local source edits block automatic updates.',
            '配置、任务及模型/实验活动检查点保存在 pdetector/workspace。按 Ctrl+C 停止服务后，再运行 .\\run_PDetector.ps1 检查更新并启动应用。使用 --offline 可跳过更新检查。本地源码修改会阻止自动更新。')
    else:
        start = T(
            f'Run .\\{launcher}. The browser opens at http://127.0.0.1:{port}. Keep the terminal open; Ctrl+C stops the server. Normal startup uses local files without updating them. To choose another port, run .\\{launcher} -Port {port+10}. On Linux/macOS, activate the environment and run python -m streamlit run app_{workspace.lower()}.py --server.port {port}.',
            f'运行 .\\{launcher}，浏览器将打开 http://127.0.0.1:{port}。保持终端开启，Ctrl+C 停止服务。正常启动使用本地文件，不自动更新。端口占用时，可运行 .\\{launcher} -Port {port+10}。在 Linux/macOS 中激活虚拟环境后，运行 python -m streamlit run app_{workspace.lower()}.py --server.port {port}。')
        update = T(
            'Export cases, models and results before updating. Stop the server with Ctrl+C. In the cloned repository run git pull --ff-only origin main, then .\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt and restart the selected launcher. Git preserves local changes and refuses unsafe merges. Local addresses are served on your own computer, not a hosted simulation service.',
            '更新前请导出配置、模型和结果，并按 Ctrl+C 停止服务。在克隆的仓库中运行 git pull --ff-only origin main，再运行 .\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt，最后重新启动相应的启动器。Git 会保留本地修改，并拒绝不安全的合并。本地网址由您的计算机提供服务，并非托管的在线仿真服务。')
    return [
        (T('Public source access', '公开源码访问'), T(
            f'{app} source code is publicly available at {repo}. Clone the repository to get the source. No account or access request is required.',
            f'{app} 源代码已公开：{repo}。可克隆仓库获取源码，无需账号或申请访问权限。')),
        (T('Install Python and dependencies', '安装 Python 与依赖'), T(
            f'Use 64-bit Python 3.12 from {PYTHON}. Run git clone {repo}.git, then cd {app}. Create the environment with python3.12 -m venv .venv, then run .\\.venv\\Scripts\\python.exe -m pip install -r {requirements}. The first dependency installation needs internet and can take several minutes.',
            f'从 {PYTHON} 安装 64 位 Python 3.12。运行 git clone {repo}.git，再运行 cd {app}。使用 python3.12 -m venv .venv 创建虚拟环境，然后运行 .\\.venv\\Scripts\\python.exe -m pip install -r {requirements}。首次安装依赖需要网络，可能需要数分钟。')),
        (T('Start the application', '启动应用'), start),
        (T('Save and update', '保存与更新'), update),
    ]


def access_html(cn=False, prefix='', app='TLaser', workspace='TLaser1D'):
    T = lambda en, zh: zh if cn else en
    steps = sections(cn, app, workspace)
    repo = 'https://github.com/ZhenwenWan/' + app
    button = f'<p><a class="pd-btn" href="{repo}">' + T('Source code', '源代码') + '</a></p>'
    requirements = 'requirements.txt' if app == 'TLaser' else 'pdetector/requirements.txt'
    launcher = 'run_' + workspace.lower() + '.ps1' if app == 'TLaser' else 'run_PDetector.ps1'
    commands = (f'git clone {repo}.git\ncd {app}\npython3.12 -m venv .venv\n'
                f'.\\.venv\\Scripts\\python.exe -m pip install -r {requirements}\n.\\{launcher}')
    return button + '<p>' + T('Public application and source access. No account or permission request is required.', '应用与源代码均公开提供，无需账号或申请访问权限。') + '</p><ol>' + ''.join('<li><strong>' + html.escape(h) + '.</strong> ' + html.escape(p) + '</li>' for h, p in steps[1:]) + '</ol><h3>' + T('Install from source', '从源码安装') + '</h3><pre class="pd-code"><code>' + html.escape(commands) + '</code></pre><p><a href="' + PYTHON + '">' + T('Official Python for Windows', 'Python 官方 Windows 下载') + '</a></p>'


def markdown(cn=False, app='TLaser', workspace='TLaser1D'):
    return '# ' + workspace + ' · ' + ('用户指南' if cn else 'User guide') + '\n\n' + '\n\n'.join('## ' + h + '\n\n' + p for h, p in sections(cn, app, workspace)) + '\n'
