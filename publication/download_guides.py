"""Shared English/Chinese instructions for publicly downloadable applications."""
import html

VERSION = '2026.12.22'
BASE = 'https://zhenwenwan.github.io/Pages/'
PYTHON = 'https://www.python.org/downloads/windows/'


def archive_name(app='TLaser'):
    return f'{app}-Windows-x64-{VERSION}.zip'


def sections(cn=False, app='TLaser', workspace='TLaser1D'):
    T = lambda en, zh: zh if cn else en
    port = {'TLaser1D':8502, 'TLaser3D':8501, 'PDetector':8766}[workspace]
    if app=='PDetector':
        return [
            (T('Public source download','公开源码下载'),T('PDetector source code is publicly available at https://github.com/ZhenwenWan/PDetector. Download the source ZIP at https://github.com/ZhenwenWan/PDetector/archive/refs/heads/main.zip or clone the repository. No account or access request is required.','PDetector 源代码已公开：https://github.com/ZhenwenWan/PDetector。可从 https://github.com/ZhenwenWan/PDetector/archive/refs/heads/main.zip 下载源码 ZIP，或克隆仓库。无需账号或申请访问权限。')),
            (T('Install Python and dependencies','安装 Python 与依赖'),T('Use 64-bit Python 3.12. Extract the source ZIP, or run git clone https://github.com/ZhenwenWan/PDetector.git. Open a terminal in the PDetector folder, run py -3.12 -m venv .venv, then .\\.venv\\Scripts\\python.exe -m pip install -r pdetector/requirements.txt. The first dependency installation needs internet and can take several minutes.','使用 64 位 Python 3.12。解压源码 ZIP，或运行 git clone https://github.com/ZhenwenWan/PDetector.git。在 PDetector 文件夹打开终端，先运行 py -3.12 -m venv .venv，再运行 .\\.venv\\Scripts\\python.exe -m pip install -r pdetector/requirements.txt。首次安装依赖需要网络，可能需要数分钟。')),
            (T('Start the application','启动应用'),T('Run .\\.venv\\Scripts\\python.exe -m pdetector serve or .\\run_PDetector.ps1. Open http://127.0.0.1:8766. Keep the terminal open; Ctrl+C stops the server. On Linux/macOS, activate a Python 3.12 virtual environment, install pdetector/requirements.txt and run python -m pdetector serve.','运行 .\\.venv\\Scripts\\python.exe -m pdetector serve 或 .\\run_PDetector.ps1，打开 http://127.0.0.1:8766。保持终端开启，Ctrl+C 停止服务。在 Linux/macOS 中，激活 Python 3.12 虚拟环境、安装 pdetector/requirements.txt 后运行 python -m pdetector serve。')),
            (T('Save and update','保存与更新'),T('Cases, jobs and model/campaign checkpoints persist under pdetector/workspace. Export your work before updating. For a cloned installation, run git pull and install requirements again if they changed.','配置、任务及模型/实验活动检查点保存在 pdetector/workspace。更新前请导出工作。通过克隆安装时可运行 git pull，并在依赖变化后重新安装依赖。'))]
    return [
        (T('Public download', '公开下载'), T(
            f'Download {archive_name(app)} from {BASE}Downloads/{archive_name(app)}. Application access is public; no account or access request is required. This is a Windows x64 local web application.',
            f'从 {BASE}Downloads/{archive_name(app)} 下载 {archive_name(app)}。应用公开提供，无需账号或申请访问权限。这是 Windows x64 本地网页应用。')),
        (T('Install Python once', '首次安装 Python'), T(
            f'Install the official Python install manager from {PYTHON}, then run py install 3.12 in a terminal to obtain 64-bit CPython 3.12. If you already have 64-bit CPython 3.12, skip this step. The Windows application installer uses this tested Python version.',
            f'从 {PYTHON} 安装官方 Python 安装管理器，然后在终端运行 py install 3.12，以安装 64 位 CPython 3.12。已有该版本可跳过。Windows 应用安装程序使用此经过验证的 Python 版本。')),
        (T('Extract and install', '解压与安装'), T(
            f'Extract the ZIP completely into a writable folder such as C:\\Apps\\{app}. Open the extracted {app} folder and double-click Install.cmd. It creates a local .venv and downloads CPU dependencies; the first install requires internet, several minutes and about 4 GB of free disk space. Wait for Installation complete. If an error appears, read it in the console and rerun Install.cmd after fixing it.',
            f'将 ZIP 完整解压到可写文件夹，例如 C:\\Apps\\{app}。打开解压后的 {app} 文件夹，双击 Install.cmd。它会创建本地 .venv 并下载 CPU 依赖；首次安装需要网络、数分钟和约 4 GB 可用空间。看到 Installation complete 后即可启动。出错时请查看控制台提示，解决后重新运行 Install.cmd。')),
        (T('Start the application', '启动应用'), T(
            f'Double-click Start_{workspace}.cmd. The browser opens at http://127.0.0.1:{port}. Keep the terminal open; Ctrl+C stops the server. Normal startup uses installed local files and does not download updates. To choose another port, run Start_{workspace}.cmd --port {port+10} from a terminal.',
            f'双击 Start_{workspace}.cmd，浏览器将打开 http://127.0.0.1:{port}。保持终端开启，Ctrl+C 停止服务。正常启动使用已安装的本地文件，不下载更新。端口占用时，可在终端运行 Start_{workspace}.cmd --port {port+10}。')),
        (T('Save and update', '保存与更新'), T(
            'Export cases, models and results before replacing an installation. For an update, extract the new package into a new folder, run its Install.cmd and import your saved data. Do not copy the old .venv across releases. Local addresses are served on your own computer, not a hosted online simulation service.',
            '更换安装目录前，请导出配置、模型和结果。更新时将新应用包解压到新文件夹，运行其中的 Install.cmd，再导入已保存数据。不要跨版本复制旧 .venv。上述本地地址由您的计算机提供服务，并非托管的在线仿真服务。')),
        (T('Source code and installation from source','源代码与源码安装'),T(
            f'TLaser source code is public at https://github.com/ZhenwenWan/TLaser. Download https://github.com/ZhenwenWan/TLaser/archive/refs/heads/main.zip or run git clone https://github.com/ZhenwenWan/TLaser.git. In the TLaser folder, create a Python 3.12 virtual environment, install requirements.txt, then run .\\run_{workspace.lower()}.ps1. On Linux/macOS, run python -m streamlit run app_{workspace.lower()}.py --server.port {port}.',
            f'TLaser 源代码已公开：https://github.com/ZhenwenWan/TLaser。可下载 https://github.com/ZhenwenWan/TLaser/archive/refs/heads/main.zip，或运行 git clone https://github.com/ZhenwenWan/TLaser.git。在 TLaser 文件夹创建 Python 3.12 虚拟环境并安装 requirements.txt，然后运行 .\\run_{workspace.lower()}.ps1。在 Linux/macOS 中可运行 python -m streamlit run app_{workspace.lower()}.py --server.port {port}。'))]


def access_html(cn=False, prefix='', app='TLaser', workspace='TLaser1D'):
    T = lambda en, zh: zh if cn else en
    steps = sections(cn, app, workspace)
    repo='https://github.com/ZhenwenWan/'+app
    target=prefix+'Downloads/'+archive_name(app) if app=='TLaser' else repo+'/archive/refs/heads/main.zip'
    button = '<p><a class="pd-btn" href="'+target+'" download>'+T('Download Windows x64 application' if app=='TLaser' else 'Download source ZIP', '下载 Windows x64 应用' if app=='TLaser' else '下载源码 ZIP')+'</a> · <a href="'+repo+'">'+T('Source code','源代码')+'</a> · <a href="'+repo+'/archive/refs/heads/main.zip">'+T('Source ZIP','源码 ZIP')+'</a></p>'
    commands=('git clone '+repo+'.git\ncd '+app+'\npy -3.12 -m venv .venv\n.\\.venv\\Scripts\\python.exe -m pip install -r '+('requirements.txt' if app=='TLaser' else 'pdetector/requirements.txt')+'\n'+('.\\.venv\\Scripts\\python.exe -m streamlit run app_'+workspace.lower()+'.py --server.port '+str({'TLaser1D':8502,'TLaser3D':8501}[workspace]) if app=='TLaser' else '.\\.venv\\Scripts\\python.exe -m pdetector serve'))
    return button + '<p>'+T('Public application and source access. No account or permission request is required.', '应用与源代码均公开提供，无需账号或申请访问权限。')+'</p><ol>'+''.join('<li><strong>'+html.escape(h)+'.</strong> '+html.escape(p)+'</li>' for h,p in steps[1:])+'</ol><h3>'+T('Install from source','从源码安装')+'</h3><pre class="pd-code"><code>'+html.escape(commands)+'</code></pre><p><a href="'+PYTHON+'">'+T('Official Python for Windows', 'Python 官方 Windows 下载')+'</a></p>'


def markdown(cn=False, app='TLaser', workspace='TLaser1D'):
    return '# '+workspace+' · '+('用户指南' if cn else 'User guide')+'\n\n'+'\n\n'.join('## '+h+'\n\n'+p for h,p in sections(cn, app, workspace))+'\n'
