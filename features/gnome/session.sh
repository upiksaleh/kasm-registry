#!/bin/bash
# Tell the user why this is XFCE. desktop-init wrote the reason.
missing=/opt/codeup-kasm/gnome/missing
[[ ! -e $missing ]] || timeout 5 notify-send -i dialog-warning "GNOME is not running" \
    "This workspace does not give GNOME the permissions it needs. Ask your administrator to check its Docker Run Config Override."
