from conan import ConanFile
from conan.tools.cmake import CMake, CMakeToolchain, CMakeDeps, cmake_layout
from conan.tools.scm import Git
from conan.tools.files import download, replace_in_file
import os

class FlexivRdkConan(ConanFile):
    name = "flexiv_rdk"
    settings = "os", "compiler", "build_type", "arch"
    options = {
        "shared": [False],  # Flexiv RDK precompiled binaries are static
    }
    default_options = {
        "shared": False,
        "spdlog/*:shared": True,
        "fmt/*:shared": True,
    }

    def requirements(self):
        # We declare all dependencies required by flexiv_rdk.
        # transitive_headers=True is essential because flexiv_rdk headers include dependency headers.
        self.requires("eigen/3.4.0", transitive_headers=True)
        self.requires("spdlog/1.9.2", transitive_headers=True)
        if self.version in ["1.9.0", "1.9.1"]:
            self.requires("fast-cdr/1.0.28", transitive_headers=True)
            self.requires("fast-dds/2.6.10", transitive_headers=True, transitive_libs=True)
            self.requires("rbdyn/1.9.0", transitive_headers=True, transitive_libs=True)
        else:
            self.requires("fast-cdr/2.3.5", transitive_headers=True)
            self.requires("fast-dds/3.5.0", transitive_headers=True, transitive_libs=True)
            self.requires("rbdyn/1.9.3", transitive_headers=True, transitive_libs=True)

    def validate(self):
        from conan.tools.build import check_min_cppstd
        check_min_cppstd(self, 17)

    def layout(self):
        cmake_layout(self)

    def generate(self):
        tc = CMakeToolchain(self)
        tc.generate()
        deps = CMakeDeps(self)
        deps.generate()

    def source(self):
        # Check if local repository exists to bypass network cloning issues
        local_path = "C:/Users/ke.li/Documents/flexiv_rdk"
        git = Git(self)
        if os.path.exists(local_path):
            self.output.info(f"Cloning from local repository: {local_path}")
            git.clone(url=local_path, target=".")
        else:
            self.output.info(f"Cloning from remote repository: {self.conan_data['sources'][self.version]['url']}")
            git.clone(url=self.conan_data["sources"][self.version]["url"], target=".")
        git.checkout(commit=self.conan_data["sources"][self.version]["commit"])

    def build(self):
        # 1. Determine target library filename based on target settings
        rdk_lib = ""
        if self.settings.os == "Linux":
            if self.settings.arch == "x86_64":
                rdk_lib = "libflexiv_rdk.x86_64-linux-gnu.a"
            elif self.settings.arch in ["armv8", "armv8.3", "aarch64"]:
                rdk_lib = "libflexiv_rdk.aarch64-linux-gnu.a"
        elif self.settings.os == "Windows":
            if self.settings.arch == "x86_64":
                rdk_lib = "flexiv_rdk.win_amd64.lib"
        elif self.settings.os == "Darwin":
            if self.settings.arch == "armv8" or self.settings.arch == "aarch64":
                rdk_lib = "libflexiv_rdk.arm64-darwin.a"
        elif self.settings.os == "QNX":
            if self.settings.arch == "x86_64":
                rdk_lib = "libflexiv_rdk.x86_64-qnx.a"
            elif self.settings.arch == "aarch64":
                rdk_lib = "libflexiv_rdk.aarch64-qnx.a"

        # 2. Download the precompiled binary directly from GitHub releases bypassing SSL errors
        if rdk_lib:
            tag = self.conan_data["sources"][self.version].get("tag", f"v{self.version}")
            url = f"https://github.com/flexivrobotics/flexiv_rdk/releases/download/{tag}/{rdk_lib}"
            # Download directly to the build folder (equivalent to CMAKE_CURRENT_BINARY_DIR)
            lib_path = os.path.join(self.build_folder, rdk_lib)
            self.output.info(f"Downloading precompiled binary: {url} -> {lib_path}")
            download(self, url, lib_path, verify=False)

        # 3. Patch CMakeLists.txt to skip downloading the file if it already exists in CMAKE_CURRENT_BINARY_DIR
        cmake_file = os.path.join(self.source_folder, "CMakeLists.txt")
        self.output.info(f"Patching CMakeLists.txt to skip download if file exists: {cmake_file}")
        with open(cmake_file, "r", encoding="utf-8") as f:
            content = f.read()
        
        if "if(NOT EXISTS ${CMAKE_CURRENT_BINARY_DIR}/${RDK_LIB})" not in content:
            content = content.replace(
                'file(DOWNLOAD ${RDK_LIB_URL} ${CMAKE_CURRENT_BINARY_DIR}/${RDK_LIB}',
                'if(NOT EXISTS ${CMAKE_CURRENT_BINARY_DIR}/${RDK_LIB})\nfile(DOWNLOAD ${RDK_LIB_URL} ${CMAKE_CURRENT_BINARY_DIR}/${RDK_LIB}'
            )
            # Handle both CRLF and LF line endings
            content = content.replace(
                'message(FATAL_ERROR "Download failed: ${status}")\r\nendif()',
                'message(FATAL_ERROR "Download failed: ${status}")\r\nendif()\nendif()'
            )
            content = content.replace(
                'message(FATAL_ERROR "Download failed: ${status}")\nendif()',
                'message(FATAL_ERROR "Download failed: ${status}")\nendif()\nendif()'
            )
            with open(cmake_file, "w", encoding="utf-8") as f:
                f.write(content)

        # 4. Standard configure and build
        cmake = CMake(self)
        cmake.configure()
        cmake.build()

    def package(self):
        cmake = CMake(self)
        cmake.install()

    def package_info(self):
        self.cpp_info.libs = ["flexiv_rdk"]
        if self.settings.os == "Windows":
            self.cpp_info.system_libs = ["shlwapi"]
        self.cpp_info.set_property("cmake_file_name", "flexiv_rdk")
        self.cpp_info.set_property("cmake_target_name", "flexiv_rdk::flexiv_rdk")
