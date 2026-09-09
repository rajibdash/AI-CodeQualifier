#include <thread>
#include <cstring>

class Worker {
public:
    void run() {
        char buffer[8];
        strcpy(buffer, "unsafe");
        std::thread t([] {});
        t.detach();
    }
};
