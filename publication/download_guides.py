"""Shared English/Chinese instructions for publicly downloadable applications."""
import html

VERSION = '2026.12.21'
BASE = 'https://zhenwenwan.github.io/Pages/'
PYTHON = 'https://www.python.org/downloads/windows/'


def archive_name(app='TLaser'):
    return f'{app}-Windows-x64-{VERSION}.zip'


def sections(cn=False, app='TLaser', workspace='TLaser1D'):
    T = lambda en, zh: zh if cn else en
    port = {'TLaser1D':8502, 'TLaser3D':8501, 'PDetector':8766}[workspace]
    return [
        (T('Public download', '公开下载'), T(
            f'Download {archive_name(app)} from {BASE}Downloads/{archive_name(app)}. Application access is public; no account or access request is required. This is a Windows x64 local web application.',
            f'从 {BASE}Downloads/{archive_name(app)} 下载 {archive_name(app)}。应用公开提供，无需账号或申请访问权限。这是 Windows x64 本地网页应用。')),
        (T('Install Python once', '首次安装 Python'), T(
            f'Install the official Python install manager from {PYTHON}, then run py install 3.12 in a terminal to obtain 64-bit CPython 3.12. If you already have 64-bit CPython 3.12, skip this step. Python 3.13/3.14 and ARM64 interpreters cannot load this cp312 x64 package.',
            f'从 {PYTHON} 安装官方 Python 安装管理器，然后在终端运行 py install 3.12，以安装 64 位 CPython 3.12。已有该版本可跳过。Python 3.13/3.14 和 ARM64 解释器无法加载此 cp312 x64 应用包。')),
        (T('Extract and install', '解压与安装'), T(
            f'Extract the ZIP completely into a writable folder such as C:\\Apps\\{app}. Open the extracted {app} folder and double-click Install.cmd. It creates a local .venv and downloads CPU dependencies; the first install requires internet, several minutes and about 4 GB of free disk space. Wait for Installation complete. If an error appears, read it in the console and rerun Install.cmd after fixing it.',
            f'将 ZIP 完整解压到可写文件夹，例如 C:\\Apps\\{app}。打开解压后的 {app} 文件夹，双击 Install.cmd。它会创建本地 .venv 并下载 CPU 依赖；首次安装需要网络、数分钟和约 4 GB 可用空间。看到 Installation complete 后即可启动。出错时请查看控制台提示，解决后重新运行 Install.cmd。')),
        (T('Start the application', '启动应用'), T(
            f'Double-click Start_{workspace}.cmd. The browser opens at http://127.0.0.1:{port}. Keep the terminal open; Ctrl+C stops the server. Normal startup uses installed local files and does not download updates. To choose another port, run Start_{workspace}.cmd --port {port+10} from a terminal.',
            f'双击 Start_{workspace}.cmd，浏览器将打开 http://127.0.0.1:{port}。保持终端开启，Ctrl+C 停止服务。正常启动使用已安装的本地文件，不下载更新。端口占用时，可在终端运行 Start_{workspace}.cmd --port {port+10}。')),
        (T('Save and update', '保存与更新'), T(
            'Export cases, models and results before replacing an installation. For an update, extract the new package into a new folder, run its Install.cmd and import your saved data. Do not copy the old .venv across releases. Local addresses are served on your own computer, not a hosted online simulation service.',
            '更换安装目录前，请导出配置、模型和结果。更新时将新应用包解压到新文件夹，运行其中的 Install.cmd，再导入已保存数据。不要跨版本复制旧 .venv。上述本地地址由您的计算机提供服务，并非托管的在线仿真服务。'))]


def access_html(cn=False, prefix='', app='TLaser', workspace='TLaser1D'):
    T = lambda en, zh: zh if cn else en
    steps = sections(cn, app, workspace)
    button = '<p><a class="pd-btn" href="'+prefix+'Downloads/'+archive_name(app)+'" download>'+T('Download Windows x64 application', '下载 Windows x64 应用')+'</a></p>'
    return button + '<p>'+T('Public application access. No account or permission request is required.', '应用公开提供，无需账号或申请访问权限。')+'</p><ol>'+''.join('<li><strong>'+html.escape(h)+'.</strong> '+html.escape(p)+'</li>' for h,p in steps[1:])+'</ol><p><a href="'+PYTHON+'">'+T('Official Python for Windows', 'Python 官方 Windows 下载')+'</a></p>'


def markdown(cn=False, app='TLaser', workspace='TLaser1D'):
    return '# '+workspace+' · '+('用户指南' if cn else 'User guide')+'\n\n'+'\n\n'.join('## '+h+'\n\n'+p for h,p in sections(cn, app, workspace))+'\n'
