# Ansible

[Ansible](https://docs.ansible.com/), for configuring servers over SSH.

## Use it

Choose **Infrastructure** in the launch form, then **Yes** for **Install Ansible**. A notification says when it is ready.

```sh
ansible --version
ansible -i "server.example.com," all -u admin -m ping
ansible-playbook -i inventory.ini site.yml
```

It is the full `ansible` package, so collections such as `community.general`, `community.docker` and `kubernetes.core` are included.
`ansible-galaxy collection install` adds others to `~/.ansible`. A persistent profile keeps them, together with your SSH keys in `~/.ssh`. The
tool itself is installed again each time.

The version follows the Python of the desktop: Ansible 14 on Ubuntu 24, 15 on Ubuntu 26 and 12 on KasmOS.

## Python packages for modules

Some modules need a Python package on the machine that they run on. Those for Kubernetes run in the session and need `kubernetes`. Install it
next to Ansible in a session with sudo, and let the tasks use that Python.

```sh
sudo /opt/ansible/bin/python -m pip install kubernetes
ansible localhost -e ansible_python_interpreter=/opt/ansible/bin/python -m kubernetes.core.k8s_info -a "kind=Node"
```

The server downloads Ansible from `pypi.org` and `files.pythonhosted.org`.
