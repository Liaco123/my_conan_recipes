#include <flexiv/rdk/robot.hpp>
#include <iostream>

int main() {
    std::cout << "Flexiv RDK headers successfully included!" << std::endl;
    // We won't call any methods requiring a physical connection, 
    // but compiling and running this demonstrates correct linking.
    return 0;
}
