# TLaser1D · 用户指南

## 公开下载

从 https://zhenwenwan.github.io/Pages/Downloads/TLaser-Windows-x64-2026.12.22.zip 下载 TLaser-Windows-x64-2026.12.22.zip。应用公开提供，无需账号或申请访问权限。这是 Windows x64 本地网页应用。

## 首次安装 Python

从 https://www.python.org/downloads/windows/ 安装官方 Python 安装管理器，然后在终端运行 py install 3.12，以安装 64 位 CPython 3.12。已有该版本可跳过。Windows 应用安装程序使用此经过验证的 Python 版本。

## 解压与安装

将 ZIP 完整解压到可写文件夹，例如 C:\Apps\TLaser。打开解压后的 TLaser 文件夹，双击 Install.cmd。它会创建本地 .venv 并下载 CPU 依赖；首次安装需要网络、数分钟和约 4 GB 可用空间。看到 Installation complete 后即可启动。出错时请查看控制台提示，解决后重新运行 Install.cmd。

## 启动应用

双击 Start_TLaser1D.cmd，浏览器将打开 http://127.0.0.1:8502。保持终端开启，Ctrl+C 停止服务。正常启动使用已安装的本地文件，不下载更新。端口占用时，可在终端运行 Start_TLaser1D.cmd --port 8512。

## 保存与更新

更换安装目录前，请导出配置、模型和结果。更新时将新应用包解压到新文件夹，运行其中的 Install.cmd，再导入已保存数据。不要跨版本复制旧 .venv。上述本地地址由您的计算机提供服务，并非托管的在线仿真服务。

## 源代码与源码安装

TLaser 源代码已公开：https://github.com/ZhenwenWan/TLaser。可下载 https://github.com/ZhenwenWan/TLaser/archive/refs/heads/main.zip，或运行 git clone https://github.com/ZhenwenWan/TLaser.git。在 TLaser 文件夹创建 Python 3.12 虚拟环境并安装 requirements.txt，然后运行 .\run_tlaser1d.ps1。在 Linux/macOS 中可运行 python -m streamlit run app_tlaser1d.py --server.port 8502。


### 模拟器

编辑分层、谐振腔、输运、热学及电压扫描输入。查看 LIV、效率及带分层背景的可选偏压深度剖面，并导出结果。

### PINN 代理模型

配置学习范围、器件划分及训练控件。在独立验证视图中，将已学习响应与物理场对照新的原生求解，查看 RMS 与最大误差。

### 参数标定

编辑 LIV 数据、正值不确定度、初始估计与拟合范围。应用已接受估计前，检查初始/拟合响应叠加、原生复核、残差及局部不确定度。

### 逆向设计

编辑目标响应与实验任务控件。通过迭代实验跟踪预测与独立复核得分、已接受模型更新、最佳参数及原生响应。

数值原型，尚无实测器件验证。相对误差分母下限为 1e-9 A 与 1e-8 W。
