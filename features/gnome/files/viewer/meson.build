# Builds only mutter-devkit from mutter's source tree. mutter's own meson.build would need everything of GNOME Shell.
project('mutter-devkit', 'c', version: '50', default_options: ['c_std=gnu11', 'buildtype=release'])
gnome = import('gnome')
config = configuration_data({'GETTEXT_PACKAGE': '"mutter"', 'VERSION': '"' + meson.project_version() + '"'})
configure_file(output: 'config.h', configuration: config)
dependencies = []
foreach name : ['gio-unix-2.0', 'gmodule-no-export-2.0', 'gtk4', 'libadwaita-1', 'libpipewire-0.3', 'libdrm', 'libei-1.0', 'xkbcommon', 'epoxy']
  dependencies += dependency(name)
endforeach
sources = [gnome.compile_resources('resources', 'mdk/mutter-devkit.gresource.xml', source_dir: 'mdk')]
foreach name, file : {'devkit': 'Devkit', 'remote-desktop': 'RemoteDesktop', 'screen-cast': 'ScreenCast'}
  sources += gnome.gdbus_codegen('mdk-dbus-' + name, 'data/dbus-interfaces/org.gnome.Mutter.' + file + '.xml',
    interface_prefix: 'org.gnome.Mutter.', namespace: 'MdkDBus')
endforeach
executable('mutter-devkit', sources, run_command('sh', '-c', 'ls mdk/*.c', check: true).stdout().split(),
  dependencies: dependencies + [meson.get_compiler('c').find_library('m')], c_args: ['-D_GNU_SOURCE', '-DG_LOG_DOMAIN="mdk"'])
