#!/bin/bash
profile <<'CHECK'
javac --version
mvn --version
echo 'class Hello { public static void main(String[] args) { System.out.println(6 * 7); } }' > Hello.java
[[ $(java Hello.java) == 42 ]]
CHECK
