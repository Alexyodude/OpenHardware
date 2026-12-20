# OpenHardware -- import_3d_model against both spellings of OpenCASCADE's API.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# cadquery-ocp 7 spells a downcast `TopoDS.Face_s`; cadquery-ocp 8 dropped the
# suffix and `Bnd_Box.Get()` stopped converting its return value (OH-315).
# Nothing pinned the version `pip install cadquery-ocp` fetches, so a machine
# with 8 failed three tests instead of passing or skipping. These run with no
# OCP at all, against stand-ins for each spelling, because CI has none.

import types

from tools.import_3d_model import topo_cast


def _namespace(**casts):
    return types.SimpleNamespace(**casts)


def test_a_cast_spelled_with_the_static_suffix_is_used_on_ocp_7():
    seven = _namespace(Face_s=lambda shape: ("face_s", shape))
    assert topo_cast("Face", "x", topods=seven) == ("face_s", "x")


def test_a_cast_spelled_without_it_is_used_on_ocp_8():
    eight = _namespace(Face=lambda shape: ("face", shape),
                       Solid=lambda shape: ("solid", shape))
    assert topo_cast("Face", "x", topods=eight) == ("face", "x")
    assert topo_cast("Solid", "y", topods=eight) == ("solid", "y")


def test_a_build_with_neither_spelling_fails_loudly_not_silently():
    try:
        topo_cast("Solid", "x", topods=_namespace())
    except AttributeError:
        return
    raise AssertionError("a missing cast must raise, not return the shape")


def test_the_box_is_read_from_its_corners_and_not_from_get():
    # OCP 8's Bnd_Box.Get() returns a type pybind cannot convert, so `box_of`
    # must not call it. CornerMin/CornerMax exist on both versions.
    import sys

    from tools import import_3d_model

    class Pnt:
        def __init__(self, x, y, z):
            self.x, self.y, self.z = x, y, z

        def X(self):
            return self.x

        def Y(self):
            return self.y

        def Z(self):
            return self.z

    class Box:
        def Get(self):
            raise TypeError("Unable to convert function return value")

        def CornerMin(self):
            return Pnt(1.0, 2.0, 3.0)

        def CornerMax(self):
            return Pnt(4.0, 6.0, 9.0)

    class Lib:
        @staticmethod
        def Add_s(shape, box):
            pass

    bnd = types.ModuleType("OCP.Bnd")
    bnd.Bnd_Box = Box
    lib = types.ModuleType("OCP.BRepBndLib")
    lib.BRepBndLib = Lib
    saved = {name: sys.modules.get(name) for name in ("OCP", "OCP.Bnd", "OCP.BRepBndLib")}
    sys.modules.setdefault("OCP", types.ModuleType("OCP"))
    sys.modules["OCP.Bnd"], sys.modules["OCP.BRepBndLib"] = bnd, lib
    try:
        extent = import_3d_model.box_of(object())
    finally:
        for name, module in saved.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module
    assert (extent.width, extent.height, extent.thickness) == (3.0, 4.0, 6.0)
