# TLaser3D - 应用指南

## 公开下载

从 https://zhenwenwan.github.io/Pages/Downloads/TLaser-Windows-x64-2026.12.22.zip 下载 TLaser-Windows-x64-2026.12.22.zip。应用公开提供，无需账号或申请访问权限。这是 Windows x64 本地网页应用。

## 首次安装 Python

从 https://www.python.org/downloads/windows/ 安装官方 Python 安装管理器，然后在终端运行 py install 3.12，以安装 64 位 CPython 3.12。已有该版本可跳过。Windows 应用安装程序使用此经过验证的 Python 版本。

## 解压与安装

将 ZIP 完整解压到可写文件夹，例如 C:\Apps\TLaser。打开解压后的 TLaser 文件夹，双击 Install.cmd。它会创建本地 .venv 并下载 CPU 依赖；首次安装需要网络、数分钟和约 4 GB 可用空间。看到 Installation complete 后即可启动。出错时请查看控制台提示，解决后重新运行 Install.cmd。

## 启动应用

双击 Start_TLaser3D.cmd，浏览器将打开 http://127.0.0.1:8501。保持终端开启，Ctrl+C 停止服务。正常启动使用已安装的本地文件，不下载更新。端口占用时，可在终端运行 Start_TLaser3D.cmd --port 8511。

## 保存与更新

更换安装目录前，请导出配置、模型和结果。更新时将新应用包解压到新文件夹，运行其中的 Install.cmd，再导入已保存数据。不要跨版本复制旧 .venv。上述本地地址由您的计算机提供服务，并非托管的在线仿真服务。

## 源代码与源码安装

TLaser 源代码已公开：https://github.com/ZhenwenWan/TLaser。可下载 https://github.com/ZhenwenWan/TLaser/archive/refs/heads/main.zip，或运行 git clone https://github.com/ZhenwenWan/TLaser.git。在 TLaser 文件夹创建 Python 3.12 虚拟环境并安装 requirements.txt，然后运行 .\run_tlaser3d.ps1。在 Linux/macOS 中可运行 python -m streamlit run app_tlaser3d.py --server.port 8501。

## 器件工作流

几何：编辑尺寸并保存或加载完整配置。网格：检查参考几何并配置网格。模拟器：配置物理场任务或运行 L-I-V 扫描。PINN：生成数据、训练、查看门限并启用已接受模型。预测：查看功率、效率及剖面。标定：上传兼容测量或使用明确标记的合成演示，审查并应用已接受拟合。配置变化会将旧结果标为过期。

## 模型范围

TLaser3D 耦合纵向一维与横向二维模型，三维装配用于几何参考。外部空间场任务需要兼容的 Lasers/Elmer/Gmsh 环境。合成数据一致性不代表实测器件精度。TLaser1D 使用 Start_TLaser1D.cmd 独立运行于 8502 端口。

## 完整项目说明

https://zhenwenwan.github.io/Pages/TLaser3D_CN.html
