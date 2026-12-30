# Java

OpenJDK, the free [Java Development Kit](https://dev.java/learn/), with [Maven](https://maven.apache.org/guides/).

## Use it

Choose **Languages** in the launch form, then **Yes** for **Install Java**. A notification says when it is ready.

```sh
java Hello.java
mvn package
```

- **The version** is the long-term support release that the desktop has, which `java --version` shows. For another one, use
  [mise](../mise/README.md), such as `mise use java@21`.
- **Gradle** projects bring their own `./gradlew`.
- **Programs with windows** do not start, because this is the version for the command line.

Maven keeps its downloads in `~/.m2`, which a persistent profile keeps. Java and Maven come from the package servers of Ubuntu or Debian and are
installed again each time.
