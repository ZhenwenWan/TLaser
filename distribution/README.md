# Public Windows applications / Windows 公开应用包

Public downloads provide compiled Windows x64 CPython 3.12 applications and small
generic installation/launch bootstraps. The implementation sources and generated
C/object files remain in the private build folder. Native binaries are not a
guarantee against reverse engineering.

公开下载包包含已编译的 Windows x64 CPython 3.12 应用及通用安装/启动入口。
实现源码与生成的 C/对象文件保留在私有构建目录。原生二进制不保证无法逆向分析。

## Build / 构建

Requires CPython 3.12 x64 with development headers, Cython 3.1.3, setuptools,
MSVC 2022 and the Windows SDK. Pass a clean private source checkout. Always use
a new output directory; an existing build is preserved.

需要带开发头文件的 64 位 CPython 3.12、Cython 3.1.3、setuptools、MSVC 2022
及 Windows SDK。输入干净的私有源码检出，输出必须使用新目录。

```powershell
python distribution/build_windows.py --application TLaser --source . --output tmp/windows-build
python distribution/package_windows.py --bundle tmp/windows-build/application
# Optional separate PDetector package, using its own private checkout:
python distribution/build_windows.py --application PDetector --source <private-PDetector-checkout> --output tmp/pdetector-build
python distribution/package_windows.py --bundle tmp/pdetector-build/application
python publication/build_launch_guides.py
python publication/build_private_pages.py
python publication/build_bundle_guides.py --tlaser tmp/windows-build/application --pdetector tmp/pdetector-build/application --pages <Pages-checkout>
```

Run each public install bootstrap in a clean environment. Verify both language
interfaces, native solves, inference and training against the compiled modules.
Keep verification scripts and generated workspaces outside the public archive.

在干净环境运行公开安装入口。核验两种语言的界面、原生求解、推理与训练使用
已编译模块。验证脚本和生成的工作区应置于公开归档之外。

```powershell
python distribution/package_windows.py --bundle tmp/windows-build/application --archive tmp/downloads/TLaser-Windows-x64-2026.12.21.zip
python distribution/package_windows.py --bundle tmp/pdetector-build/application --archive tmp/downloads/PDetector-Windows-x64-2026.12.21.zip
```

The archive audit rejects unexpected implementation `.py`, C, debug symbols and
Git metadata; generated package markers and declared generic bootstraps are
explicitly allowed. Publish only the audited ZIP and its checksum receipt to
`Pages/Downloads`, then check anonymous download access and installed launch.

归档检查拒绝未声明的实现 `.py`、C、调试符号与 Git 元数据；仅允许包标记及
明确声明的通用启动入口。仅将通过审计的 ZIP 与校验记录发布到
`Pages/Downloads`，随后检查匿名下载与安装后的启动流程。

The original solver fingerprints remain stable for accepted model compatibility.
The runtime checks every compiled module against the bundle manifest once per
process. External Lasers/Elmer/Gmsh spatial jobs are optional and require their
separate compatible installation; the delivered reduced/native applications run
without those external solvers.

原求解器指纹保持稳定，以兼容已接受模型。运行时每个进程检查一次全部编译模块
与应用清单的一致性。外部 Lasers/Elmer/Gmsh 空间场任务为可选功能，需要另行安装
兼容环境；交付的降阶/原生应用不依赖这些外部求解器。
