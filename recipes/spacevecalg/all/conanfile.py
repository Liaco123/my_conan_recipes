from conan import ConanFile
from conan.tools.cmake import CMake, CMakeToolchain, CMakeDeps, cmake_layout
from conan.tools.scm import Git
import os

class SpaceVecAlgConan(ConanFile):
    name = "spacevecalg"
    settings = "os", "compiler", "build_type", "arch"
    options = {"shared": [True, False], "fPIC": [True, False]}
    default_options = {"shared": False, "fPIC": True}

    def config_options(self):
        if self.settings.os == "Windows":
            del self.options.fPIC

    def requirements(self):
        self.requires("eigen/3.4.0", transitive_headers=True)

    def layout(self):
        cmake_layout(self)

    def generate(self):
        tc = CMakeToolchain(self)
        tc.variables["PYTHON_BINDING"] = "OFF"
        tc.variables["BUILD_TESTING"] = "OFF"
        tc.cache_variables["CMAKE_POLICY_VERSION_MINIMUM"] = "3.5"
        # Ensure we use Conan's Eigen package name for CMake find_package
        tc.generate()
        deps = CMakeDeps(self)
        deps.generate()

    def source(self):
        git = Git(self)
        git.clone(url="https://github.com/jrl-umi3218/SpaceVecAlg.git", target=".")
        git.checkout(commit=f"v{self.version}")
        self.run("git submodule update --init --recursive")

    def build(self):
        cmake = CMake(self)
        cmake.configure(variables={"PYTHON_BINDING": "OFF", "BUILD_TESTING": "OFF"})
        cmake.build()

    def package(self):
        cmake = CMake(self)
        cmake.install()

    def package_info(self):
        self.cpp_info.libs = []
        self.cpp_info.set_property("cmake_file_name", "SpaceVecAlg")
        self.cpp_info.set_property("cmake_target_name", "SpaceVecAlg::SpaceVecAlg")
