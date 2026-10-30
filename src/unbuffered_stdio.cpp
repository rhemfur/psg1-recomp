// Disable stdio buffering so runtime logs survive when the process is killed mid-run.
#include <cstdio>

namespace
{
    struct UnbufferedStdio
    {
        UnbufferedStdio()
        {
            std::setvbuf(stdout, nullptr, _IONBF, 0);
            std::setvbuf(stderr, nullptr, _IONBF, 0);
        }
    } g_unbufferedStdio;
}
