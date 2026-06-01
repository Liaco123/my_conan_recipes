from conan import ConanFile
from conan.tools.cmake import CMake, CMakeToolchain, CMakeDeps, cmake_layout
from conan.tools.scm import Git
import os

class FastDdsConan(ConanFile):
    name = "fast-dds"
    version = "3.5.0"
    settings = "os", "compiler", "build_type", "arch"
    options = {"shared": [True, False], "fPIC": [True, False]}
    default_options = {"shared": False, "fPIC": True}

    def config_options(self):
        if self.settings.os == "Windows":
            del self.options.fPIC

    def requirements(self):
        self.requires("fast-cdr/2.3.5", transitive_headers=True)
        self.requires("tinyxml2/9.0.0")
        self.requires("foonathan-memory/0.7.3")

    def layout(self):
        cmake_layout(self)

    def generate(self):
        tc = CMakeToolchain(self)
        tc.variables["THIRDPARTY_Asio"] = "ON"
        tc.variables["COMPILE_EXAMPLES"] = "OFF"
        tc.variables["SQLITE3_SUPPORT"] = "OFF"
        tc.variables["BUILD_SHARED_LIBS"] = "ON" if self.options.shared else "OFF"
        if self.settings.os == "Windows":
            tc.preprocessor_definitions["BOOST_USE_WINDOWS_H"] = "1"
            tc.preprocessor_definitions["WIN32_LEAN_AND_MEAN"] = "1"
        
        # Inject tinyxml2 paths directly to satisfy eProsima's CMake find macro
        tinyxml2_dep = self.dependencies["tinyxml2"]
        inc_dir = os.path.join(tinyxml2_dep.package_folder, "include").replace("\\", "/")
        tc.variables["TINYXML2_INCLUDE_DIR"] = inc_dir
        tc.variables["TINYXML2_INCLUDE_DIRS"] = inc_dir
        
        lib_name = tinyxml2_dep.cpp_info.libs[0] if tinyxml2_dep.cpp_info.libs else "tinyxml2"
        lib_file = f"{lib_name}.lib" if self.settings.os == "Windows" else f"lib{lib_name}.a"
        lib_path = os.path.join(tinyxml2_dep.package_folder, "lib", lib_file).replace("\\", "/")
        tc.variables["TINYXML2_LIBRARY"] = lib_path
        tc.variables["TINYXML2_LIBRARIES"] = lib_path

        tc.generate()
        deps = CMakeDeps(self)
        deps.generate()

    def source(self):
        git = Git(self)
        git.clone(url="https://github.com/eProsima/Fast-DDS.git", target=".")
        git.checkout(commit=f"v{self.version}")
        self.run("git submodule update --init --recursive")

        # Patch test_UDPv4TransportDescriptor.hpp for clang-cl compatibility
        target_file = os.path.join(self.source_folder, "include", "fastdds", "rtps", "transport", "test_UDPv4TransportDescriptor.hpp")
        self.output.info(f"Patching {target_file} for clang-cl compatibility...")
        with open(target_file, "r", encoding="utf-8") as f:
            content = f.read().replace("\r\n", "\n")
        
        target1 = """    //! Copy constructor
    FASTDDS_EXPORTED_API test_UDPv4TransportDescriptor(
            const test_UDPv4TransportDescriptor& t) = delete;"""
        repl1 = """    //! Copy constructor
    test_UDPv4TransportDescriptor(
            const test_UDPv4TransportDescriptor& t) = delete;"""

        target2 = """    //! Copy assignment
    FASTDDS_EXPORTED_API test_UDPv4TransportDescriptor& operator =(
            const test_UDPv4TransportDescriptor& t) = delete;"""
        repl2 = """    //! Copy assignment
    test_UDPv4TransportDescriptor& operator =(
            const test_UDPv4TransportDescriptor& t) = delete;"""

        target3 = """    //! Move constructor
    FASTDDS_EXPORTED_API test_UDPv4TransportDescriptor(
            test_UDPv4TransportDescriptor&& t) = delete;"""
        repl3 = """    //! Move constructor
    test_UDPv4TransportDescriptor(
            test_UDPv4TransportDescriptor&& t) = delete;"""

        target4 = """    //! Move assignment
    FASTDDS_EXPORTED_API test_UDPv4TransportDescriptor& operator =(
            test_UDPv4TransportDescriptor&& t) = delete;"""
        repl4 = """    //! Move assignment
    test_UDPv4TransportDescriptor& operator =(
            test_UDPv4TransportDescriptor&& t) = delete;"""
        
        content = content.replace(target1, repl1)
        content = content.replace(target2, repl2)
        content = content.replace(target3, repl3)
        content = content.replace(target4, repl4)
        
        with open(target_file, "w", encoding="utf-8") as f:
            f.write(content)

    def build(self):
        cmake = CMake(self)
        cmake.configure()
        cmake.build()

    def package(self):
        cmake = CMake(self)
        cmake.install()

    def package_info(self):
        self.cpp_info.libs = []
        lib_dir = os.path.join(self.package_folder, "lib")
        if os.path.exists(lib_dir):
            for file in os.listdir(lib_dir):
                if file.endswith(".lib") or file.endswith(".a") or file.endswith(".so") or file.endswith(".dylib"):
                    libname = os.path.splitext(file)[0]
                    if libname.startswith("lib") and self.settings.os != "Windows":
                        libname = libname[3:]
                    if libname not in self.cpp_info.libs:
                        self.cpp_info.libs.append(libname)
        
        # Fast-DDS v3 builds fastdds and fastrtps (for backwards compat). Let's make sure fastdds is preferred.
        if "fastdds" in self.cpp_info.libs:
            self.cpp_info.libs.remove("fastdds")
            self.cpp_info.libs.insert(0, "fastdds")
            
        self.cpp_info.set_property("cmake_file_name", "fastdds")
        self.cpp_info.set_property("cmake_target_name", "fastdds")
