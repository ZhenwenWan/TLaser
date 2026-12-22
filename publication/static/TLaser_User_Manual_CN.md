# TLaser3D - 应用指南

## 公开源码访问

TLaser 源代码已公开：https://github.com/ZhenwenWan/TLaser。可克隆仓库获取源码，无需账号或申请访问权限。

## 安装 Python 与依赖

从 https://www.python.org/downloads/windows/ 安装 64 位 Python 3.12。运行 git clone https://github.com/ZhenwenWan/TLaser.git，再运行 cd TLaser。使用 python3.12 -m venv .venv 创建虚拟环境，然后运行 .\.venv\Scripts\python.exe -m pip install -r requirements.txt。首次安装依赖需要网络，可能需要数分钟。

## 启动应用

运行 .\run_tlaser3d.ps1，浏览器将打开 http://127.0.0.1:8501。保持终端开启，Ctrl+C 停止服务。正常启动使用本地文件，不自动更新。端口占用时，可运行 .\run_tlaser3d.ps1 -Port 8511。在 Linux/macOS 中激活虚拟环境后，运行 python -m streamlit run app_tlaser3d.py --server.port 8501。

## 保存与更新

更新前请导出配置、模型和结果，并按 Ctrl+C 停止服务。在克隆的仓库中运行 git pull --ff-only origin main，再运行 .\.venv\Scripts\python.exe -m pip install -r requirements.txt，最后重新启动相应的启动器。Git 会保留本地修改，并拒绝不安全的合并。本地网址由您的计算机提供服务，并非托管的在线仿真服务。

## 器件工作流

几何：编辑尺寸并保存或加载完整配置。网格：检查参考几何并配置网格。模拟器：配置物理场任务或运行 L-I-V 扫描。PINN：生成数据、训练、查看门限并启用已接受模型。预测：查看功率、效率及剖面。标定：上传兼容测量或使用明确标记的合成演示，审查并应用已接受拟合。配置变化会将旧结果标为过期。

## 模型范围

TLaser3D 耦合纵向一维与横向二维模型，三维装配用于几何参考。外部空间场任务需要兼容的 Lasers/Elmer/Gmsh 环境。合成数据一致性不代表实测器件精度。TLaser1D 使用 run_tlaser1d.ps1 独立运行于 8502 端口。

## 完整项目说明

https://zhenwenwan.github.io/Pages/TLaser3D_CN.html
