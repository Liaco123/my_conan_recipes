# My Conan Recipes

本仓库包含用于 Flexiv RDK 及其依赖库的自定义 Conan 2.x 配方（Recipes）。

## 目录结构
* `recipes/flexiv_rdk`：Flexiv RDK 2.0.0 配方。
* `recipes/fast-dds`：Fast DDS 3.5.0 配方（修复了部分 Windows/MSVC 编译警告）。
* `recipes/rbdyn`：RBDyn 1.9.3 配方。
* `recipes/spacevecalg`：SpaceVecAlg 1.2.8 配方。

---

## 使用说明

### 1. 本地导出配方 (Local Export)
在其他电脑或本地环境中，你需要先将本仓库的配方导出到本地 Conan 缓存（`.conan2`）中。

#### 导出 `flexiv_rdk/2.0.0`
打开终端，进入本仓库根目录，执行以下命令：
```powershell
cd recipes/flexiv_rdk
conan export . --name=flexiv_rdk --version=2.0.0
```

#### 导出其他依赖库（可选）
如果你的环境无法从 Conan Center 获取某些特定版本的依赖，或者需要使用自定义编译，可以依次导出它们：
```powershell
# 导出 SpaceVecAlg
cd ../spacevecalg
conan export . --name=spacevecalg --version=1.2.8

# 导出 RBDyn
cd ../rbdyn
conan export . --name=rbdyn --version=1.9.3

# 导出 Fast DDS
cd ../fast-dds
conan export . --name=fast-dds --version=3.5.0
```

---

### 2. 在项目中使用

在你的项目 `conanfile.py` 中直接添加对 `flexiv_rdk` 的依赖：
```python
def requirements(self):
    self.requires("flexiv_rdk/2.0.0")
```

#### Windows (MSVC) 下的安全配置与编译命令
由于 Windows 上编译 `fast-dds` 可能会触发 MSVC 的警告转错误（`-WX`）导致编译中断，推荐使用以下命令来安装依赖：

```powershell
# 设置临时环境变量关掉警告转错误，并强制 Conan 使用 Ninja 生成器编译依赖
$env:_CL_="/WX-"; conan install . --build=missing -c tools.cmake.cmaketoolchain:generator=Ninja
```

#### 运行时 DLL 依赖说明
由于 `flexiv_rdk` 的预编译静态库依赖动态链接的 `spdlog` 和 `fmt`，在 Windows 上编译你的可执行程序后，需要将它们对应的 `.dll` 文件（如 `spdlog.dll`、`fmt.dll`）复制到你的可执行文件同级目录下。

你可以通过在项目的 `CMakeLists.txt` 中添加以下 `POST_BUILD` 自定义命令来实现自动拷贝：
```cmake
if(WIN32)
    add_custom_command(TARGET <你的目标程序名称> POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E copy_if_different
        "${CMAKE_CURRENT_SOURCE_DIR}/fmt.dll"
        "${CMAKE_CURRENT_SOURCE_DIR}/spdlog.dll"
        $<TARGET_FILE_DIR:<你的目标程序名称>>
    )
endif()
```
