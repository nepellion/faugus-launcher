project(
  'faugus-launcher',
  version: '2.6.3',
  meson_version: '>=1.2.0',
  license: 'MIT',
  license_files: 'LICENSE',
)

py = import('python').find_installation()
fs = import('fs')

if 'gui' in get_option('build_type')
  gnome = import('gnome')

  subdir('assets')
  subdir('languages')
  subdir('data')
  subdir('faugus')


  install_data(
    'faugus-launcher',
    install_mode: 'rwxr-xr-x',
    install_dir: get_option('bindir'),
  )

  install_data(
    'LICENSE',
    install_dir: get_option('datadir') / 'licenses' / meson.project_name(),
  )

  gnome.post_install(
    gtk_update_icon_cache: true,
  )
endif

if 'cli' in get_option('build_type')
  subdir('faugus_cli')

  install_data(
    'faugus-launcher-cli',
    install_mode: 'rwxr-xr-x',
    install_dir: get_option('bindir'),
  )
endif

if 'core' in get_option('build_type')
  subdir('faugus_core')
endif
