"""PyInstaller does not know VTE: collect its typelib, its library and what they need."""
from PyInstaller.utils.hooks.gi import GiModuleInfo

module_info = GiModuleInfo("Vte", "2.91")
if module_info.available:
    binaries, datas, hiddenimports = module_info.collect_typelib_data()
