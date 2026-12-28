#!/bin/bash
profile <<'CHECK'
[[ $(ansible --version 2>&1 | head -1) == "ansible [core "* ]]
ansible-galaxy collection list community.general | grep community.general
cat > play.yml <<'PLAY'
- hosts: localhost
  gather_facts: true
  tasks:
    - copy: {content: "{{ ansible_facts.distribution }}", dest: ~/ansible}
    - community.general.ini_file: {path: ~/ansible.ini, section: a, option: b, value: c, mode: "0600"}
PLAY
ansible-playbook -i localhost, -c local play.yml
grep -E 'Ubuntu|Debian|KasmOS' ~/ansible
grep 'b = c' ~/ansible.ini
CHECK
