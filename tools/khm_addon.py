"""Enable the repo's KHM addon (tools/blender) as `khm_tools` inside Blender.

The addon is normally installed by symlinking tools/blender to <scripts>/addons/khm_tools.
A Blender upgrade starts a fresh config without that scripts directory, so when the addon
can't be enabled by name it is loaded straight from the repo instead.
"""

import importlib.util
import os
import sys

import addon_utils
import bpy

ADDON_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "blender")


def enable():
    if "khm" in dir(bpy.ops.export_scene):
        return
    if addon_utils.enable("khm_tools") is not None:
        return
    spec = importlib.util.spec_from_file_location(
        "khm_tools",
        os.path.join(ADDON_DIR, "__init__.py"),
        submodule_search_locations=[ADDON_DIR],
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["khm_tools"] = module
    spec.loader.exec_module(module)
    module.register()
    print(f"loaded khm_tools from {ADDON_DIR}")
