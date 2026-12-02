"""AnimForge Blender 5.1+ Extension entry point."""

from . import ui_panel


def register():
    ui_panel.register()


def unregister():
    ui_panel.unregister()
