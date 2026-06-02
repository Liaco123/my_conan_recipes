from conan import ConanFile
from conan.tools.cmake import CMake, CMakeToolchain, CMakeDeps, cmake_layout
from conan.tools.scm import Git
import os

class RBDynConan(ConanFile):
    name = "rbdyn"
    settings = "os", "compiler", "build_type", "arch"
    options = {"shared": [True, False], "fPIC": [True, False]}
    default_options = {"shared": False, "fPIC": True}

    def config_options(self):
        if self.settings.os == "Windows":
            del self.options.fPIC

    def requirements(self):
        self.requires("eigen/3.4.0", transitive_headers=True)
        if self.version == "1.9.0":
            self.requires("spacevecalg/1.2.4", transitive_headers=True, transitive_libs=True)
        else:
            self.requires("spacevecalg/1.2.8", transitive_headers=True, transitive_libs=True)
        if self.version == "1.9.0":
            self.requires("tinyxml2/9.0.0")
        else:
            self.requires("tinyxml2/10.0.0")
        self.requires("yaml-cpp/0.7.0")
        self.requires("boost/1.83.0", transitive_headers=True, transitive_libs=True)

    def layout(self):
        cmake_layout(self)

    def generate(self):
        tc = CMakeToolchain(self)
        tc.variables["PYTHON_BINDING"] = "OFF"
        tc.variables["Boost_USE_STATIC_LIBS"] = "OFF"
        tc.variables["CXX_DISABLE_WERROR"] = "ON"
        tc.variables["BUILD_TESTING"] = "OFF"
        tc.cache_variables["CMAKE_POLICY_VERSION_MINIMUM"] = "3.5"
        tc.generate()
        deps = CMakeDeps(self)
        deps.generate()

    def source(self):
        git = Git(self)
        git.clone(url="https://github.com/jrl-umi3218/RBDyn.git", target=".")
        git.checkout(commit=f"v{self.version}")
        self.run("git submodule update --init --recursive")

    def build(self):
        cmake = CMake(self)
        cmake.configure(variables={
            "PYTHON_BINDING": "OFF",
            "Boost_USE_STATIC_LIBS": "OFF",
            "CXX_DISABLE_WERROR": "ON",
            "BUILD_TESTING": "OFF"
        })
        cmake.build()

    def package(self):
        cmake = CMake(self)
        cmake.install()

    def package_info(self):
        self.cpp_info.set_property("cmake_file_name", "RBDyn")

        # 1. Define the RBDyn component (target RBDyn::RBDyn)
        self.cpp_info.components["rbdyn_lib"].libs = ["RBDyn"]
        self.cpp_info.components["rbdyn_lib"].set_property("cmake_target_name", "RBDyn::RBDyn")
        self.cpp_info.components["rbdyn_lib"].requires = [
            "eigen::eigen", 
            "spacevecalg::spacevecalg", 
            "boost::boost"
        ]

        # 2. Define the Parsers component (target RBDyn::Parsers)
        self.cpp_info.components["parsers_lib"].libs = ["RBDynParsers"]
        self.cpp_info.components["parsers_lib"].set_property("cmake_target_name", "RBDyn::Parsers")
        self.cpp_info.components["parsers_lib"].requires = [
            "rbdyn_lib", 
            "tinyxml2::tinyxml2", 
            "yaml-cpp::yaml-cpp"
        ]
