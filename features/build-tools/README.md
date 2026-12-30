# Build tools

GCC for C and C++, `make`, CMake and `pkg-config`.

## Use it

Choose **Languages** in the launch form, then **Yes** for **Install Build tools**. A notification says when it is ready.

```sh
cmake -B build
cmake --build build
```

Packages of other languages need them too when they have native code, such as some from npm or PyPI and Go packages that use C.

**Libraries** that a program needs, such as `libssl-dev`, are not included. Install them with `sudo apt-get install` in a session with
[sudo](../sudo/README.md).

They are the versions of Ubuntu or Debian, from the package servers of the distribution, and are installed again each time.
