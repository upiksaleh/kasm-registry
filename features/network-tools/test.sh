#!/bin/bash
profile <<'CHECK'
ping -c 1 127.0.0.1
[[ $(nmap -sT -p 9 127.0.0.1) == *"9/tcp closed"* ]]
dig -v
for tool in traceroute mtr whois nc tcpdump ss openssl; do PATH=$PATH:/usr/sbin command -v "$tool"; done
CHECK
