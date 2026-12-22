# TLaser1D · 用户指南

## 公开源码访问

TLaser 源代码已公开：https://github.com/ZhenwenWan/TLaser。可克隆仓库获取源码，无需账号或申请访问权限。

## 安装 Python 与依赖

从 https://www.python.org/downloads/windows/ 安装 64 位 Python 3.12。运行 git clone https://github.com/ZhenwenWan/TLaser.git，再运行 cd TLaser。使用 python3.12 -m venv .venv 创建虚拟环境，然后运行 .\.venv\Scripts\python.exe -m pip install -r requirements.txt。首次安装依赖需要网络，可能需要数分钟。

## 启动应用

运行 .\run_tlaser1d.ps1，浏览器将打开 http://127.0.0.1:8502。保持终端开启，Ctrl+C 停止服务。正常启动使用本地文件，不自动更新。端口占用时，可运行 .\run_tlaser1d.ps1 -Port 8512。在 Linux/macOS 中激活虚拟环境后，运行 python -m streamlit run app_tlaser1d.py --server.port 8502。

## 保存与更新

更新前请导出配置、模型和结果，并按 Ctrl+C 停止服务。在克隆的仓库中运行 git pull --ff-only origin main，再运行 .\.venv\Scripts\python.exe -m pip install -r requirements.txt，最后重新启动相应的启动器。Git 会保留本地修改，并拒绝不安全的合并。本地网址由您的计算机提供服务，并非托管的在线仿真服务。


### 模拟器

编辑分层、谐振腔、输运、热学及电压扫描输入。查看 LIV、效率及带分层背景的可选偏压深度剖面，并导出结果。

### PINN 代理模型

配置学习范围、器件划分及训练控件。在独立验证视图中，将已学习响应与物理场对照新的原生求解，查看 RMS 与最大误差。

### 参数标定

编辑 LIV 数据、正值不确定度、初始估计与拟合范围。应用已接受估计前，检查初始/拟合响应叠加、原生复核、残差及局部不确定度。

### 逆向设计

编辑目标响应与实验任务控件。通过迭代实验跟踪预测与独立复核得分、已接受模型更新、最佳参数及原生响应。

数值原型，尚无实测器件验证。相对误差分母下限为 1e-9 A 与 1e-8 W。
